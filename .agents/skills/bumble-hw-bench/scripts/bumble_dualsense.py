#!/usr/bin/env python3
"""Google Bumble DualSense BT HID Controller Emulator & Timing Analyzer for TP-Link UB500."""

from __future__ import annotations

import argparse
import asyncio
from collections import deque
from dataclasses import dataclass, field
import json
import math
import os
from pathlib import Path
import statistics
import struct
import sys
import time
from typing import Any
import zlib

from bumble import core, l2cap, sdp
from bumble.device import Device
from bumble.keys import JsonKeyStore
from bumble.pairing import PairingConfig, PairingDelegate
from bumble.transport import open_transport

try:
    import libusb_package

    _LIBUSB_BACKEND = libusb_package.get_libusb1_backend()
except Exception:
    _LIBUSB_BACKEND = None


def ds_crc32(seed: int, data: bytes) -> int:
    return zlib.crc32(bytes([seed]) + data) & 0xFFFFFFFF


def build_feature_report(report_id: int, bd_addr_bytes: bytes) -> bytes | None:
    sizes = {0x05: 41, 0x08: 48, 0x09: 20, 0x20: 64, 0x81: 64}
    total = sizes.get(report_id)
    if total is None:
        return None
    payload_len = total - 4
    buf = bytearray(total)
    buf[0] = report_id
    if report_id == 0x05:
        # Calibration stub (non-zero divisors)
        for i in range(1, payload_len, 2):
            struct.pack_into("<H", buf, i, 1)
    elif report_id == 0x09:
        # MAC address in little-endian at offset 1..6
        buf[1:7] = bd_addr_bytes[::-1]
    elif report_id == 0x20:
        # Firmware/hardware info stub
        struct.pack_into("<H", buf, 44, 0x0356)
    elif report_id == 0x81:
        # buf[3] == 0x00 indicates pairing/feature transaction complete
        buf[3] = 0x00
    crc = ds_crc32(0xA3, bytes(buf[:payload_len]))
    struct.pack_into("<I", buf, payload_len, crc)
    return bytes(buf)


def build_input_report_31(seq: int, phase: float) -> bytes:
    rep = bytearray(78)
    rep[0] = 0x31
    rep[1] = 0x00  # bit 1 clear => standard 78-byte report
    # Sweep LX/LY smoothly around center (128)
    rep[2] = max(0, min(255, int(128 + 60 * math.sin(phase))))
    rep[3] = max(0, min(255, int(128 + 60 * math.cos(phase))))
    rep[4] = 128  # RX
    rep[5] = 128  # RY
    rep[6] = 0    # L2
    rep[7] = 0    # R2
    rep[8] = seq & 0xFF
    rep[9] = 0x08  # Neutral hat switch
    rep[10] = 0x00
    rep[11] = 0x00
    crc = ds_crc32(0xA1, bytes(rep[:74]))
    struct.pack_into("<I", rep, 74, crc)
    return bytes(rep)


def make_hid_sdp_records(bd_addr_str: str) -> dict[int, list[sdp.ServiceAttribute]]:
    hid_record = [
        sdp.ServiceAttribute(
            sdp.SDP_SERVICE_RECORD_HANDLE_ATTRIBUTE_ID,
            sdp.DataElement.unsigned_integer_32(0x00010001),
        ),
        sdp.ServiceAttribute(
            sdp.SDP_BROWSE_GROUP_LIST_ATTRIBUTE_ID,
            sdp.DataElement.sequence([sdp.DataElement.uuid(sdp.SDP_PUBLIC_BROWSE_ROOT)]),
        ),
        sdp.ServiceAttribute(
            sdp.SDP_SERVICE_CLASS_ID_LIST_ATTRIBUTE_ID,
            sdp.DataElement.sequence([sdp.DataElement.uuid(core.BT_HUMAN_INTERFACE_DEVICE_SERVICE)]),
        ),
        sdp.ServiceAttribute(
            sdp.SDP_PROTOCOL_DESCRIPTOR_LIST_ATTRIBUTE_ID,
            sdp.DataElement.sequence([
                sdp.DataElement.sequence([
                    sdp.DataElement.uuid(core.BT_L2CAP_PROTOCOL_ID),
                    sdp.DataElement.unsigned_integer_16(0x0011),
                ]),
                sdp.DataElement.sequence([
                    sdp.DataElement.uuid(core.BT_HIDP_PROTOCOL_ID),
                ]),
            ]),
        ),
        sdp.ServiceAttribute(
            sdp.SDP_ADDITIONAL_PROTOCOL_DESCRIPTOR_LIST_ATTRIBUTE_ID,
            sdp.DataElement.sequence([
                sdp.DataElement.sequence([
                    sdp.DataElement.sequence([
                        sdp.DataElement.uuid(core.BT_L2CAP_PROTOCOL_ID),
                        sdp.DataElement.unsigned_integer_16(0x0013),
                    ]),
                    sdp.DataElement.sequence([
                        sdp.DataElement.uuid(core.BT_HIDP_PROTOCOL_ID),
                    ]),
                ])
            ]),
        ),
    ]
    pnp_record = [
        sdp.ServiceAttribute(
            sdp.SDP_SERVICE_RECORD_HANDLE_ATTRIBUTE_ID,
            sdp.DataElement.unsigned_integer_32(0x00010002),
        ),
        sdp.ServiceAttribute(
            sdp.SDP_BROWSE_GROUP_LIST_ATTRIBUTE_ID,
            sdp.DataElement.sequence([sdp.DataElement.uuid(sdp.SDP_PUBLIC_BROWSE_ROOT)]),
        ),
        sdp.ServiceAttribute(
            sdp.SDP_SERVICE_CLASS_ID_LIST_ATTRIBUTE_ID,
            sdp.DataElement.sequence([sdp.DataElement.uuid(core.BT_PNP_INFORMATION_SERVICE)]),
        ),
        sdp.ServiceAttribute(0x0200, sdp.DataElement.unsigned_integer_16(0x0103)),
        sdp.ServiceAttribute(0x0201, sdp.DataElement.unsigned_integer_16(0x054C)),  # Sony VID
        sdp.ServiceAttribute(0x0202, sdp.DataElement.unsigned_integer_16(0x0CE6)),  # DualSense PID
        sdp.ServiceAttribute(0x0203, sdp.DataElement.unsigned_integer_16(0x0100)),
        sdp.ServiceAttribute(0x0204, sdp.DataElement.boolean(True)),
        sdp.ServiceAttribute(0x0205, sdp.DataElement.unsigned_integer_16(0x0002)),  # USB SIG
    ]
    return {0x00010001: hid_record, 0x00010002: pnp_record}


@dataclass
class DualSenseTelemetry:
    target_hz: float
    start_time: float | None = None
    last_tx_time: float | None = None
    last_report_time: float | None = None
    tx_packets: int = 0
    tx_errors: int = 0
    tx_stutters: int = 0
    tx_dt_ms: list[float] = field(default_factory=list)
    tx_win_dt_ms: deque[float] = field(default_factory=lambda: deque(maxlen=1000))
    tx_stutter_events: list[dict[str, Any]] = field(default_factory=list)
    rx_packets: int = 0
    rx_crc_errors: int = 0
    feat_gets: int = 0
    feat_sets: int = 0

    def record_tx(self, ok: bool) -> None:
        now = time.perf_counter()
        if self.start_time is None:
            self.start_time = now
            self.last_report_time = now
        if not ok:
            self.tx_errors += 1
        else:
            self.tx_packets += 1
        if self.last_tx_time is not None:
            dt_ms = (now - self.last_tx_time) * 1000.0
            self.tx_dt_ms.append(dt_ms)
            self.tx_win_dt_ms.append(dt_ms)
            if dt_ms > 20.0:
                self.tx_stutters += 1
                if len(self.tx_stutter_events) < 100:
                    self.tx_stutter_events.append({"t_s": round(now - self.start_time, 3), "dt_ms": round(dt_ms, 2)})
        self.last_tx_time = now
        if self.last_report_time is not None and (now - self.last_report_time) >= 1.0:
            dts = list(self.tx_win_dt_ms)
            dt_avg = statistics.mean(dts) if dts else 0.0
            dt_p95 = sorted(dts)[int(0.95 * (len(dts) - 1))] if dts else 0.0
            dt_max = max(dts) if dts else 0.0
            hz = len(dts) / max(sum(dts) / 1000.0, 1e-6) if dts else 0.0
            print(
                f"[DS-STATS] tx={self.tx_packets} hz={hz:.1f} dt_avg={dt_avg:.2f}ms "
                f"dt_p95={dt_p95:.2f}ms dt_max={dt_max:.2f}ms stutters={self.tx_stutters} "
                f"tx_err={self.tx_errors} rx_out={self.rx_packets}",
                flush=True,
            )
            self.last_report_time = now

    def summary(self) -> dict[str, Any]:
        elapsed = (self.last_tx_time - self.start_time) if (self.start_time and self.last_tx_time) else 0.0
        dts = sorted(self.tx_dt_ms)
        return {
            "target_hz": self.target_hz,
            "elapsed_s": round(elapsed, 3),
            "tx_packets": self.tx_packets,
            "actual_hz": round(self.tx_packets / elapsed, 2) if elapsed > 0 else 0.0,
            "tx_errors": self.tx_errors,
            "tx_stutters_gt20ms": self.tx_stutters,
            "tx_dt_ms": {
                "min": round(dts[0], 3) if dts else 0.0,
                "avg": round(statistics.mean(dts), 3) if dts else 0.0,
                "median": round(statistics.median(dts), 3) if dts else 0.0,
                "p95": round(dts[int(0.95 * (len(dts) - 1))], 3) if dts else 0.0,
                "p99": round(dts[int(0.99 * (len(dts) - 1))], 3) if dts else 0.0,
                "max": round(dts[-1], 3) if dts else 0.0,
            },
            "rx_output_reports": self.rx_packets,
            "rx_crc_errors": self.rx_crc_errors,
            "feat_gets": self.feat_gets,
            "feat_sets": self.feat_sets,
            "tx_stutter_events": self.tx_stutter_events,
        }


async def run_dualsense(args: argparse.Namespace) -> int:
    telemetry = DualSenseTelemetry(target_hz=args.rate)
    stop_event = asyncio.Event()
    tx_task: asyncio.Task[None] | None = None
    active_conn = None

    print(f"[UB500] Opening transport: {args.transport}", flush=True)
    async with await open_transport(args.transport) as (hci_source, hci_sink):
        device = Device.with_hci(args.name, "00:00:00:00:00:00", hci_source, hci_sink)
        device.classic_enabled = True
        device.le_enabled = False
        device.classic_sc_enabled = True
        device.classic_ssp_enabled = True
        device.classic_accept_any = True
        device.class_of_device = 0x002508  # Gamepad
        state_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "uni-usb-dongle"
        state_dir.mkdir(parents=True, exist_ok=True)
        device.keystore = JsonKeyStore(
            namespace="bumble_ub500",
            filename=str(state_dir / "ub500_keys.json"),
        )
        device.pairing_config_factory = lambda _conn: PairingConfig(
            sc=True,
            mitm=False,
            bonding=True,
            delegate=PairingDelegate(io_capability=PairingDelegate.NO_OUTPUT_NO_INPUT),
        )

        await device.power_on()
        bd_addr = str(device.public_address)
        bd_bytes = bytes(device.public_address)
        device.sdp_service_records = make_hid_sdp_records(bd_addr)

        async def _disable_scan() -> None:
            try:
                await device.set_discoverable(False)
                await device.set_connectable(False)
            except Exception:
                pass

        def on_ctrl_channel(chan: l2cap.ClassicChannel) -> None:
            def on_open() -> None:
                print("[HID-CTRL] L2CAP 0x0011 open", flush=True)

            def on_sdu(sdu: bytes) -> None:
                if not sdu:
                    return
                hdr = sdu[0]
                if hdr == 0x43 and len(sdu) >= 2:
                    rep_id = sdu[1]
                    telemetry.feat_gets += 1
                    rep = build_feature_report(rep_id, bd_bytes)
                    if rep is not None:
                        chan.send_pdu(b"\xA3" + rep)
                    else:
                        chan.send_pdu(b"\x04")
                elif (hdr & 0xF0) in (0x50, 0x70):
                    if (hdr & 0xF0) == 0x50:
                        telemetry.feat_sets += 1
                    chan.send_pdu(b"\x00")

            chan.on(chan.EVENT_OPEN, on_open)
            chan.sink = on_sdu

        def on_int_channel(chan: l2cap.ClassicChannel) -> None:
            nonlocal tx_task

            def on_sdu(sdu: bytes) -> None:
                if len(sdu) >= 78 and sdu[0] == 0xA2 and sdu[1] == 0x31:
                    telemetry.rx_packets += 1
                    expected = ds_crc32(0xA2, sdu[1:75])
                    got = struct.unpack_from("<I", sdu, 75)[0]
                    if expected != got:
                        telemetry.rx_crc_errors += 1

            async def tx_loop() -> None:
                period = 1.0 / max(args.rate, 1.0)
                seq = 0
                phase = 0.0
                next_t = time.perf_counter()
                try:
                    while not stop_event.is_set() and chan.state == l2cap.ClassicChannel.State.OPEN:
                        now = time.perf_counter()
                        if now < next_t:
                            await asyncio.sleep(next_t - now)
                        next_t += period
                        if time.perf_counter() - next_t > 0.05:
                            next_t = time.perf_counter()
                        pdu = b"\xA1" + build_input_report_31(seq, phase)
                        try:
                            chan.send_pdu(pdu)
                            telemetry.record_tx(True)
                        except Exception:
                            telemetry.record_tx(False)
                        seq = (seq + 1) & 0xFF
                        phase += 0.05
                except asyncio.CancelledError:
                    pass

            def on_open() -> None:
                nonlocal tx_task
                print(f"[HID-INT] L2CAP 0x0013 open -> streaming 0x31 at {args.rate} Hz", flush=True)
                asyncio.create_task(_disable_scan())
                if args.duration > 0:
                    asyncio.get_running_loop().call_later(args.duration, stop_event.set)
                tx_task = asyncio.create_task(tx_loop())

            def on_close() -> None:
                print("[HID-INT] L2CAP 0x0013 closed", flush=True)
                if tx_task is not None and not tx_task.done():
                    tx_task.cancel()

            chan.on(chan.EVENT_OPEN, on_open)
            chan.on(chan.EVENT_CLOSE, on_close)
            chan.sink = on_sdu

        ctrl_srv = device.create_l2cap_server(spec=l2cap.ClassicChannelSpec(psm=0x0011))
        ctrl_srv.on(ctrl_srv.EVENT_CONNECTION, on_ctrl_channel)
        int_srv = device.create_l2cap_server(spec=l2cap.ClassicChannelSpec(psm=0x0013))
        int_srv.on(int_srv.EVENT_CONNECTION, on_int_channel)

        def on_connection(connection) -> None:
            nonlocal active_conn
            active_conn = connection
            print(f"[UB500-BT] Connected: {connection.peer_address} (handle=0x{connection.handle:04x})", flush=True)

            def on_disconn(reason) -> None:
                nonlocal active_conn
                if active_conn is connection:
                    active_conn = None
                print(f"[UB500-BT] Disconnected: reason={reason}", flush=True)

            connection.on("disconnection", on_disconn)
            connection.on("classic_pairing", lambda: print("[UB500-BT] Classic pairing succeeded", flush=True))
            connection.on("classic_pairing_failure", lambda err: print(f"[UB500-BT] Classic pairing failed: {err}", flush=True))

        device.on("connection", on_connection)

        await device.set_discoverable(True)
        await device.set_connectable(True)
        print(f"[UB500] Ready and discoverable/connectable at {bd_addr}", flush=True)

        if args.timeout > 0:
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=args.timeout)
            except asyncio.TimeoutError:
                print(f"[UB500] Timeout ({args.timeout}s) reached", flush=True)
        else:
            await stop_event.wait()

        if tx_task is not None and not tx_task.done():
            tx_task.cancel()
        if active_conn is not None:
            try:
                await active_conn.disconnect()
                await asyncio.sleep(0.3)
            except Exception:
                pass

        summary_payload = {
            "bd_addr": bd_addr,
            "name": args.name,
            **telemetry.summary(),
        }
        print("[UB500-SUMMARY]", json.dumps(summary_payload, indent=2), flush=True)
        if args.report:
            Path(args.report).write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")
            print(f"[UB500] Saved report to {args.report}", flush=True)

    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transport", default="usb:2357:0604", help="Bumble HCI transport (default: usb:2357:0604)")
    parser.add_argument("--name", default="DualSense Wireless Controller", help="Bluetooth device name")
    parser.add_argument("--rate", type=float, default=250.0, help="Input report rate in Hz (default: 250)")
    parser.add_argument("--duration", type=float, default=0.0, help="Seconds to stream after HID INT opens")
    parser.add_argument("--timeout", type=float, default=0.0, help="Overall timeout in seconds")
    parser.add_argument("--report", default="", help="Optional path to write JSON summary report")
    return parser.parse_args()


def main() -> int:
    default_fw_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "uni-usb-dongle" / "rtk_fw"
    os.environ.setdefault("BUMBLE_RTK_FIRMWARE_DIR", str(default_fw_dir))
    args = parse_args()
    winmm = None
    if os.name == "nt":
        try:
            import ctypes
            winmm = ctypes.WinDLL("winmm")
            winmm.timeBeginPeriod(1)
        except Exception:
            winmm = None
    try:
        return asyncio.run(run_dualsense(args))
    except KeyboardInterrupt:
        return 0
    except Exception as exc:
        print(f"[UB500] Error: {exc}", file=sys.stderr, flush=True)
        return 1
    finally:
        if winmm is not None:
            try:
                winmm.timeEndPeriod(1)
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
