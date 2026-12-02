#!/usr/bin/env python3
"""Google Bumble A2DP Sink & RTP/Stutter Performance Analyzer for Intel AX210."""

from __future__ import annotations

import argparse
import asyncio
from collections import deque
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import statistics
import sys
import time
from typing import Any

from bumble import a2dp, avdtp, hci, l2cap
from bumble.device import Device
from bumble.keys import JsonKeyStore
from bumble.pairing import PairingConfig, PairingDelegate
from bumble.transport import open_transport

try:
    from bumble.transport.usb import EventPacketSplitter
except ImportError:
    EventPacketSplitter = None

# Ensure libusb_package is available so Bumble's usb1 transport finds libusb-1.0.dll on Windows.
try:
    import libusb_package
    import usb.core

    _LIBUSB_BACKEND = libusb_package.get_libusb1_backend()
except Exception:
    _LIBUSB_BACKEND = None


# Codec capability descriptors matching src/core/a2dp_source.c
# LDAC: Vendor 0x0000012D, Codec 0x00AA, 44.1/48/96 kHz (0x34), Stereo/Dual/Mono (0x07)
LDAC_CODEC_INFO = bytes([0x2D, 0x01, 0x00, 0x00, 0xAA, 0x00, 0x34, 0x07])
# AAC: MPEG-2/4 AAC-LC (0xC0), 44.1/48 kHz (0x01, 0x84), 2ch, VBR 256 kbps (0x83, 0xE8, 0x00)
AAC_CODEC_INFO = bytes([0xC0, 0x01, 0x84, 0x83, 0xE8, 0x00])
# SBC: 44.1/48 kHz + all modes (0x3F), all blocks/subbands/alloc (0xFF), bitpool 2..53 (0x02, 0x35)
SBC_CODEC_INFO = bytes([0x3F, 0xFF, 0x02, 0x35])


def build_codec_capabilities(name: str, ldac_rate: str = "all") -> avdtp.MediaCodecCapabilities:
    key = name.strip().lower()
    if key == "ldac":
        rate_map = {"all": 0x34, "44100": 0x20, "48000": 0x10, "96000": 0x04}
        if ldac_rate not in rate_map:
            raise ValueError(f"Unsupported ldac_rate: {ldac_rate!r}")
        info = bytearray(LDAC_CODEC_INFO)
        info[6] = rate_map[ldac_rate]
        return avdtp.MediaCodecCapabilities(
            media_type=avdtp.AVDTP_AUDIO_MEDIA_TYPE,
            media_codec_type=a2dp.A2DP_NON_A2DP_CODEC_TYPE,
            media_codec_information=bytes(info),
        )
    if key == "aac":
        return avdtp.MediaCodecCapabilities(
            media_type=avdtp.AVDTP_AUDIO_MEDIA_TYPE,
            media_codec_type=a2dp.A2DP_MPEG_2_4_AAC_CODEC_TYPE,
            media_codec_information=AAC_CODEC_INFO,
        )
    if key == "sbc":
        return avdtp.MediaCodecCapabilities(
            media_type=avdtp.AVDTP_AUDIO_MEDIA_TYPE,
            media_codec_type=a2dp.A2DP_SBC_CODEC_TYPE,
            media_codec_information=SBC_CODEC_INFO,
        )
    raise ValueError(f"Unsupported codec: {name!r} (expected ldac, aac, or sbc)")


def classify_configured_codec(caps_list: list[avdtp.ServiceCapabilities]) -> str:
    for cap in caps_list:
        if isinstance(cap, avdtp.MediaCodecCapabilities):
            ct = cap.media_codec_type
            if ct == a2dp.A2DP_SBC_CODEC_TYPE:
                return "sbc"
            if ct == a2dp.A2DP_MPEG_2_4_AAC_CODEC_TYPE:
                return "aac"
            if ct == a2dp.A2DP_NON_A2DP_CODEC_TYPE:
                raw = bytes(cap.media_codec_information)
                if len(raw) >= 6 and raw[0:4] == b"\x2D\x01\x00\x00" and raw[4:6] == b"\xAA\x00":
                    return "ldac"
                return f"vendor({raw[:6].hex()})"
            return f"codec(0x{int(ct):02x})"
    return "unknown"


@dataclass
class StreamTelemetry:
    codec: str = "unknown"
    start_time: float | None = None
    last_pkt_time: float | None = None
    last_report_time: float | None = None
    packets: int = 0
    total_bytes: int = 0
    window_packets: int = 0
    window_bytes: int = 0
    prev_seq: int | None = None
    prev_ts: int | None = None
    seq_gaps: int = 0
    out_of_order: int = 0
    ts_anomalies: int = 0
    stutters: int = 0
    codec_errors: int = 0
    dt_samples_ms: list[float] = field(default_factory=list)
    window_dt_ms: deque[float] = field(default_factory=lambda: deque(maxlen=2000))
    stutter_events: list[dict[str, Any]] = field(default_factory=list)

    def reset_for_codec(self, codec: str) -> None:
        self.codec = codec
        self.start_time = None
        self.last_pkt_time = None
        self.last_report_time = None
        self.packets = 0
        self.total_bytes = 0
        self.window_packets = 0
        self.window_bytes = 0
        self.prev_seq = None
        self.prev_ts = None
        self.seq_gaps = 0
        self.out_of_order = 0
        self.ts_anomalies = 0
        self.stutters = 0
        self.codec_errors = 0
        self.dt_samples_ms.clear()
        self.window_dt_ms.clear()
        self.stutter_events.clear()

    def _validate_payload(self, payload: bytes) -> None:
        if not payload:
            self.codec_errors += 1
            return
        if self.codec == "ldac":
            frame_count = payload[0] & 0x0F
            if frame_count == 0 or len(payload) < 2 or payload[1] != 0xAA:
                self.codec_errors += 1
        elif self.codec == "aac":
            # LATM AudioMuxElement: bit 0 (MSB of byte 0) is useSameStreamMux == 0
            if len(payload) < 5 or (payload[0] & 0x80) != 0:
                self.codec_errors += 1
        elif self.codec == "sbc":
            frame_count = payload[0] & 0x0F
            if frame_count == 0 or len(payload) < 2 or payload[1] != 0x9C:
                self.codec_errors += 1

    def on_rtp_packet(self, rtp_packet: Any) -> None:
        now = time.perf_counter()
        payload = bytes(rtp_packet.payload)
        seq = int(rtp_packet.sequence_number)
        ts = int(rtp_packet.timestamp)

        if self.start_time is None:
            self.start_time = now
            self.last_report_time = now

        dt_ms = None
        if self.last_pkt_time is not None:
            dt_ms = (now - self.last_pkt_time) * 1000.0
            self.dt_samples_ms.append(dt_ms)
            self.window_dt_ms.append(dt_ms)

            median_dt = statistics.median(self.window_dt_ms) if len(self.window_dt_ms) >= 10 else dt_ms
            if dt_ms > 50.0 or (len(self.window_dt_ms) >= 10 and dt_ms > 2.5 * max(median_dt, 1.0)):
                self.stutters += 1
                if len(self.stutter_events) < 100:
                    self.stutter_events.append(
                        {
                            "t_s": round(now - self.start_time, 3),
                            "seq": seq,
                            "dt_ms": round(dt_ms, 2),
                            "median_dt_ms": round(median_dt, 2),
                        }
                    )
        self.last_pkt_time = now

        if self.prev_seq is not None:
            diff = (seq - self.prev_seq) & 0xFFFF
            if diff == 0 or diff > 0x8000:
                self.out_of_order += 1
            elif diff != 1:
                self.seq_gaps += diff - 1
        self.prev_seq = seq

        if self.prev_ts is not None:
            ts_delta = (ts - self.prev_ts) & 0xFFFFFFFF
            if ts_delta == 0 or ts_delta > 48000:
                self.ts_anomalies += 1
        self.prev_ts = ts

        self._validate_payload(payload)

        self.packets += 1
        self.total_bytes += len(payload)
        self.window_packets += 1
        self.window_bytes += len(payload)

        if self.last_report_time is not None and (now - self.last_report_time) >= 1.0:
            elapsed_win = now - self.last_report_time
            kbps = (self.window_bytes * 8.0) / (elapsed_win * 1000.0)
            dts = list(self.window_dt_ms)
            dt_avg = statistics.mean(dts) if dts else 0.0
            dt_p95 = sorted(dts)[int(0.95 * (len(dts) - 1))] if dts else 0.0
            dt_max = max(dts) if dts else 0.0
            pkt_bytes_avg = (self.window_bytes / self.window_packets) if self.window_packets else 0.0
            print(
                f"[STATS] codec={self.codec} pkts={self.packets} kbps={kbps:.1f} "
                f"pkt_bytes={pkt_bytes_avg:.0f} "
                f"dt_avg={dt_avg:.2f}ms dt_p95={dt_p95:.2f}ms dt_max={dt_max:.2f}ms "
                f"seq_gaps={self.seq_gaps} ooo={self.out_of_order} "
                f"stutters={self.stutters} codec_err={self.codec_errors}",
                flush=True,
            )
            self.last_report_time = now
            self.window_packets = 0
            self.window_bytes = 0

    def summary(self) -> dict[str, Any]:
        elapsed = (self.last_pkt_time - self.start_time) if (self.start_time and self.last_pkt_time) else 0.0
        dts = sorted(self.dt_samples_ms)
        return {
            "codec": self.codec,
            "elapsed_s": round(elapsed, 3),
            "packets": self.packets,
            "total_payload_bytes": self.total_bytes,
            "avg_payload_bytes": round(self.total_bytes / self.packets, 1) if self.packets else 0.0,
            "avg_kbps": round((self.total_bytes * 8.0) / (elapsed * 1000.0), 2) if elapsed > 0 else 0.0,
            "dt_ms": {
                "min": round(dts[0], 3) if dts else 0.0,
                "avg": round(statistics.mean(dts), 3) if dts else 0.0,
                "median": round(statistics.median(dts), 3) if dts else 0.0,
                "p95": round(dts[int(0.95 * (len(dts) - 1))], 3) if dts else 0.0,
                "p99": round(dts[int(0.99 * (len(dts) - 1))], 3) if dts else 0.0,
                "max": round(dts[-1], 3) if dts else 0.0,
            },
            "seq_gaps": self.seq_gaps,
            "out_of_order": self.out_of_order,
            "ts_anomalies": self.ts_anomalies,
            "stutters": self.stutters,
            "codec_errors": self.codec_errors,
            "stutter_events": self.stutter_events,
        }


async def run_sink(args: argparse.Namespace) -> int:
    codec_names = [c.strip().lower() for c in args.codecs.split(",") if c.strip()]
    codec_caps = [build_codec_capabilities(c, ldac_rate=args.ldac_rate) for c in codec_names]

    telemetry = StreamTelemetry()
    sessions: list[dict[str, Any]] = []
    stop_event = asyncio.Event()
    sink_events: dict[str, int] = {
        "delay_reports_sent": 0,
        "suspends_sent": 0,
        "starts_sent": 0,
        "aborts_sent": 0,
        "abrupt_disconnects": 0,
        "rx_jitter_events": 0,
    }
    negotiated_mtu: dict[str, int] = {"requested": args.media_mtu, "actual": 0}

    print(f"[BUMBLE] Opening transport: {args.transport}", flush=True)
    async with await open_transport(args.transport) as (hci_source, hci_sink):
        device = Device.with_hci(
            args.name,
            "00:00:00:00:00:00",
            hci_source,
            hci_sink,
        )
        device.classic_enabled = True
        device.le_enabled = False
        device.classic_sc_enabled = True
        device.classic_ssp_enabled = True
        device.classic_accept_any = True
        state_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "uni-usb-dongle"
        state_dir.mkdir(parents=True, exist_ok=True)
        device.keystore = JsonKeyStore(
            namespace="bumble_ax210",
            filename=str(state_dir / "bumble_keys.json"),
        )
        # Major: Audio/Video (0x04), Minor: Headphones (0x06 -> 0x18), Services: Rendering + Audio (0x240000)
        device.class_of_device = 0x240418
        device.pairing_config_factory = lambda _conn: PairingConfig(
            sc=True,
            mitm=False,
            bonding=True,
            delegate=PairingDelegate(io_capability=PairingDelegate.NO_OUTPUT_NO_INPUT),
        )
        device.sdp_service_records = {
            0x00010001: a2dp.make_audio_sink_service_sdp_records(0x00010001)
        }

        orig_acl_splitter = None
        if EventPacketSplitter is not None and hasattr(hci_source, "splitters") and hci.HCI_ACL_DATA_PACKET in hci_source.splitters:
            orig_acl_splitter = hci_source.splitters[hci.HCI_ACL_DATA_PACKET]
            hci_source.splitters[hci.HCI_ACL_DATA_PACKET] = EventPacketSplitter(
                lambda packet: hci_source.queue_packet(hci.HCI_ACL_DATA_PACKET, packet)
            )
        try:
            await device.power_on()
        finally:
            if orig_acl_splitter is not None:
                hci_source.splitters[hci.HCI_ACL_DATA_PACKET] = orig_acl_splitter
        bd_addr = str(device.public_address)
        print(f"[BUMBLE] Powered on! AX210 BD_ADDR = {bd_addr}", flush=True)
        print(f"[BUMBLE] Name = {args.name!r}, Codecs = {codec_names}", flush=True)

        if args.media_mtu > 0:
            listener = avdtp.Listener(registrar=None, version=(1, 3))
            l2cap_server = device.create_l2cap_server(
                spec=l2cap.ClassicChannelSpec(psm=avdtp.AVDTP_PSM, mtu=args.media_mtu)
            )
            l2cap_server.on(l2cap_server.EVENT_CONNECTION, listener.on_l2cap_connection)
        else:
            listener = avdtp.Listener.for_device(device)
        active_conn = None
        action_tasks: list[asyncio.Task[Any]] = []

        async def _disable_scan() -> None:
            try:
                await device.set_discoverable(False)
                await device.set_connectable(False)
            except Exception:
                pass

        def on_avdtp_connection(server: avdtp.Protocol) -> None:
            print("[AVDTP] Signaling connected", flush=True)
            for cap in codec_caps:
                sink = server.add_sink(cap)

                def make_handlers(local_sink: avdtp.LocalSink):
                    stream_started_once = False

                    def _remote_seid() -> int:
                        if local_sink.stream is not None and local_sink.stream.remote_endpoint is not None:
                            return int(local_sink.stream.remote_endpoint.seid)
                        return int(local_sink.seid)

                    async def _send_delay_report(delay_tenths: int = 1500) -> None:
                        try:
                            seid = _remote_seid()
                            await server.send_command(avdtp.DelayReport_Command(acp_seid=seid, delay=delay_tenths))
                            sink_events["delay_reports_sent"] += 1
                            print(f"[AVDTP] Sent DelayReport SEID={seid} delay={delay_tenths}", flush=True)
                        except Exception as exc:
                            print(f"[AVDTP] DelayReport failed: {exc}", flush=True)

                    async def _sink_suspend_resume_loop(interval_s: float) -> None:
                        try:
                            while not stop_event.is_set() and active_conn is not None:
                                await asyncio.sleep(interval_s)
                                if stop_event.is_set() or active_conn is None:
                                    break
                                seid = _remote_seid()
                                print(f"[AVDTP] Sink-initiated SUSPEND SEID={seid}", flush=True)
                                await server.suspend([seid])
                                sink_events["suspends_sent"] += 1
                                await asyncio.sleep(1.0)
                                if stop_event.is_set() or active_conn is None:
                                    break
                                print(f"[AVDTP] Sink-initiated START SEID={seid}", flush=True)
                                await server.start([seid])
                                sink_events["starts_sent"] += 1
                        except Exception as exc:
                            print(f"[AVDTP] Sink suspend/resume stopped: {exc}", flush=True)

                    async def _sink_abort_after(delay_s: float) -> None:
                        try:
                            await asyncio.sleep(delay_s)
                            if stop_event.is_set() or active_conn is None:
                                return
                            seid = _remote_seid()
                            print(f"[AVDTP] Sink-initiated ABORT SEID={seid}", flush=True)
                            await server.abort(seid)
                            sink_events["aborts_sent"] += 1
                        except Exception as exc:
                            print(f"[AVDTP] Sink abort failed: {exc}", flush=True)

                    async def _abrupt_disconnect_after(delay_s: float) -> None:
                        try:
                            await asyncio.sleep(delay_s)
                            conn = active_conn
                            if conn is None or stop_event.is_set():
                                return
                            print(f"[BT] Abruptly disconnecting ACL handle=0x{conn.handle:04x}", flush=True)
                            sink_events["abrupt_disconnects"] += 1
                            await conn.disconnect(hci.HCI_CONNECTION_TIMEOUT_ERROR)
                            stop_event.set()
                        except Exception as exc:
                            print(f"[BT] Abrupt disconnect failed: {exc}", flush=True)

                    async def _rx_jitter_loop(jitter_ms: float, every_s: float) -> None:
                        try:
                            while not stop_event.is_set() and active_conn is not None:
                                await asyncio.sleep(every_s)
                                if stop_event.is_set() or active_conn is None:
                                    break
                                sink_events["rx_jitter_events"] += 1
                                print(f"[AVDTP] Injected RX jitter {jitter_ms:.0f}ms", flush=True)
                                time.sleep(jitter_ms / 1000.0)
                        except Exception:
                            pass

                    def on_config() -> None:
                        codec_name = classify_configured_codec(list(local_sink.configuration))
                        if telemetry.packets > 0:
                            sessions.append(telemetry.summary())
                        telemetry.reset_for_codec(codec_name)
                        print(f"[AVDTP] Configured SEID={local_sink.seid} codec={codec_name}", flush=True)

                    def on_rtp_open() -> None:
                        if local_sink.stream is not None and local_sink.stream.rtp_channel is not None:
                            ch = local_sink.stream.rtp_channel
                            negotiated_mtu["actual"] = int(getattr(ch, "mtu", 0) or 0)
                            print(f"[AVDTP] RTP channel open rx_mtu={negotiated_mtu['actual']}", flush=True)
                        if args.send_delay_report:
                            action_tasks.append(asyncio.create_task(_send_delay_report(1500)))

                    def on_start() -> None:
                        nonlocal stream_started_once
                        print(f"[AVDTP] Stream START SEID={local_sink.seid} codec={telemetry.codec}", flush=True)
                        asyncio.create_task(_disable_scan())
                        if not stream_started_once:
                            stream_started_once = True
                            if args.send_delay_report:
                                action_tasks.append(asyncio.create_task(_send_delay_report(1600)))
                            if args.sink_suspend_resume > 0:
                                action_tasks.append(asyncio.create_task(_sink_suspend_resume_loop(args.sink_suspend_resume)))
                            if args.sink_abort_after > 0:
                                action_tasks.append(asyncio.create_task(_sink_abort_after(args.sink_abort_after)))
                            if args.abrupt_disconnect_after > 0:
                                action_tasks.append(asyncio.create_task(_abrupt_disconnect_after(args.abrupt_disconnect_after)))
                            if args.rx_jitter_ms > 0:
                                action_tasks.append(asyncio.create_task(_rx_jitter_loop(args.rx_jitter_ms, args.rx_jitter_every)))

                    duration_scheduled = False

                    def on_rtp(rtp_packet: Any) -> None:
                        nonlocal duration_scheduled
                        if not duration_scheduled and args.duration > 0:
                            duration_scheduled = True
                            loop = asyncio.get_running_loop()
                            loop.call_later(args.duration, stop_event.set)
                        telemetry.on_rtp_packet(rtp_packet)

                    def on_suspend() -> None:
                        print(f"[AVDTP] Stream SUSPEND SEID={local_sink.seid}", flush=True)

                    def on_close() -> None:
                        print(f"[AVDTP] Stream CLOSE SEID={local_sink.seid}", flush=True)

                    local_sink.on(local_sink.EVENT_CONFIGURATION, on_config)
                    local_sink.on(local_sink.EVENT_RTP_CHANNEL_OPEN, on_rtp_open)
                    local_sink.on(local_sink.EVENT_START, on_start)
                    local_sink.on(local_sink.EVENT_SUSPEND, on_suspend)
                    local_sink.on(local_sink.EVENT_CLOSE, on_close)
                    local_sink.on(local_sink.EVENT_RTP_PACKET, on_rtp)

                make_handlers(sink)

        listener.on(listener.EVENT_CONNECTION, on_avdtp_connection)

        def on_connection(connection) -> None:
            nonlocal active_conn
            active_conn = connection
            print(f"[BT] Connected: {connection.peer_address} (handle=0x{connection.handle:04x})", flush=True)

            def on_disconn(reason) -> None:
                nonlocal active_conn
                if active_conn is connection:
                    active_conn = None
                print(f"[BT] Disconnected: reason={reason}", flush=True)

            connection.on("disconnection", on_disconn)
            connection.on("classic_pairing", lambda: print("[BT] Classic pairing succeeded", flush=True))
            connection.on("classic_pairing_failure", lambda err: print(f"[BT] Classic pairing failed: {err}", flush=True))

        device.on("connection", on_connection)
        device.on("connection_failure", lambda err: print(f"[BT] Connection failed: {err}", flush=True))

        await device.set_discoverable(True)
        await device.set_connectable(True)
        print(f"[BUMBLE] Ready and discoverable/connectable at {bd_addr}", flush=True)

        if args.timeout > 0:
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=args.timeout)
            except asyncio.TimeoutError:
                print(f"[BUMBLE] Timeout ({args.timeout}s) reached", flush=True)
        else:
            await stop_event.wait()

        for task in action_tasks:
            if not task.done():
                task.cancel()

        if active_conn is not None:
            try:
                await active_conn.disconnect()
                await asyncio.sleep(0.3)
            except Exception:
                pass

        if telemetry.packets > 0:
            sessions.append(telemetry.summary())

        summary_payload = {
            "bd_addr": bd_addr,
            "codecs_advertised": codec_names,
            "media_mtu": negotiated_mtu,
            "sink_events": sink_events,
            "sessions": sessions,
        }
        print("[SUMMARY]", json.dumps(summary_payload, indent=2), flush=True)
        if args.report:
            Path(args.report).write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")
            print(f"[BUMBLE] Saved report to {args.report}", flush=True)

    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transport", default="usb:8087:0032", help="Bumble HCI transport (default: usb:8087:0032)")
    parser.add_argument("--name", default="Bumble AX210 Headphone", help="Bluetooth device name")
    parser.add_argument("--codecs", default="ldac,aac,sbc", help="Comma-separated codecs to advertise (ldac,aac,sbc)")
    parser.add_argument("--ldac-rate", choices=("all", "44100", "48000", "96000"), default="all", help="LDAC sample rate capability to advertise")
    parser.add_argument("--media-mtu", type=int, default=0, help="Override AVDTP L2CAP MTU (0 = Bumble default)")
    parser.add_argument("--send-delay-report", action="store_true", help="Send AVDTP DelayReport from sink after open/start")
    parser.add_argument("--sink-suspend-resume", type=float, default=0.0, help="Interval in seconds for sink-initiated AVDTP SUSPEND/START")
    parser.add_argument("--sink-abort-after", type=float, default=0.0, help="Seconds after START to send sink-initiated AVDTP ABORT")
    parser.add_argument("--abrupt-disconnect-after", type=float, default=0.0, help="Seconds after START to abruptly drop ACL link")
    parser.add_argument("--rx-jitter-ms", type=float, default=0.0, help="Periodic RX backpressure jitter in ms (0 = disabled)")
    parser.add_argument("--rx-jitter-every", type=float, default=3.0, help="Seconds between RX jitter injections (default: 3.0)")
    parser.add_argument("--duration", type=float, default=0.0, help="Seconds to capture after stream START (0 = wait forever)")
    parser.add_argument("--timeout", type=float, default=0.0, help="Overall timeout in seconds (0 = no timeout)")
    parser.add_argument("--report", default="", help="Optional path to write JSON summary report")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        return asyncio.run(run_sink(args))
    except KeyboardInterrupt:
        print("\n[BUMBLE] Interrupted by user", flush=True)
        return 0
    except Exception as exc:
        print(f"[BUMBLE] Error: {exc}", file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
