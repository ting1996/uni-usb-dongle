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

try:
    from bumble import core, hci, l2cap, sdp
    from bumble.device import Device
    from bumble.keys import JsonKeyStore
    from bumble.pairing import PairingConfig, PairingDelegate
    from bumble.transport import open_transport

    _BUMBLE_IMPORT_ERROR: ImportError | None = None
except ImportError as exc:  # pragma: no cover - exercised in CI without bumble
    core = None  # type: ignore[assignment]
    hci = None  # type: ignore[assignment]
    l2cap = None  # type: ignore[assignment]
    sdp = None  # type: ignore[assignment]
    Device = None  # type: ignore[assignment]
    JsonKeyStore = None  # type: ignore[assignment]
    PairingConfig = None  # type: ignore[assignment]
    PairingDelegate = None  # type: ignore[assignment]
    open_transport = None  # type: ignore[assignment]
    _BUMBLE_IMPORT_ERROR = exc

try:
    import libusb_package

    _LIBUSB_BACKEND = libusb_package.get_libusb1_backend()
except Exception:
    _LIBUSB_BACKEND = None


FEATURE_REPORT_SIZES = {
    0x05: 41,
    0x08: 48,
    0x09: 20,
    0x20: 64,
    0x22: 64,
    0x80: 64,
    0x81: 64,
}


def ds_crc32(seed: int, data: bytes) -> int:
    return zlib.crc32(bytes([seed]) + data) & 0xFFFFFFFF


def build_feature_report(
    report_id: int,
    bd_addr_bytes: bytes,
    *,
    feat_80_cmd: int = 0,
    feat_80_subcmd: int = 0,
    feat_81_busy: bool = False,
) -> bytes | None:
    total = FEATURE_REPORT_SIZES.get(report_id)
    if total is None or report_id == 0x80:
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
    elif report_id == 0x22:
        # System info stub
        buf[1] = 0x01
    elif report_id == 0x81:
        # Echo last 0x80 command/subcommand; buf[3] == 0x01 while busy, 0x00 when done
        buf[1] = feat_80_cmd & 0xFF
        buf[2] = feat_80_subcmd & 0xFF
        buf[3] = 0x01 if feat_81_busy else 0x00
    crc = ds_crc32(0xA3, bytes(buf[:payload_len]))
    struct.pack_into("<I", buf, payload_len, crc)
    return bytes(buf)


def build_input_report_01(seq: int, phase: float) -> bytes:
    """Build realistic 10-byte basic DualSense Bluetooth input report (0x01)."""
    del seq
    rep = bytearray(10)
    rep[0] = 0x01
    rep[1] = max(0, min(255, int(128 + 60 * math.sin(phase))))
    rep[2] = max(0, min(255, int(128 + 60 * math.cos(phase))))
    rep[3] = 128  # RX
    rep[4] = 128  # RY
    rep[5] = 0x08  # Neutral hat switch, no face buttons
    rep[6] = 0x00
    rep[7] = 0x00
    rep[8] = 0x00  # L2
    rep[9] = 0x00  # R2
    return bytes(rep)


def build_input_report_31(
    seq: int,
    phase: float,
    *,
    sensor_ts: int = 0,
    headset_plugged: bool = False,
    mic_muted: bool = False,
) -> bytes:
    """Build realistic 78-byte full DualSense Bluetooth input report (0x31)."""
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
    # Monotonic sensor timestamp
    struct.pack_into("<I", rep, 28, sensor_ts & 0xFFFFFFFF)
    # Touchpad fingers unpressed
    rep[33] = 0x80
    rep[37] = 0x80
    # Battery ~80% (status nibble 0x1, level 0xA)
    rep[53] = 0x1A
    # Audio/status flags (bit 0 = 3.5mm headset, bit 2 = mic mute, bit 3 = BT/ready flag)
    rep[54] = (0x01 if headset_plugged else 0x00) | (0x04 if mic_muted else 0x00) | 0x08
    crc = ds_crc32(0xA1, bytes(rep[:74]))
    struct.pack_into("<I", rep, 74, crc)
    return bytes(rep)


def make_hid_sdp_records(bd_addr_str: str) -> dict[int, list[sdp.ServiceAttribute]]:
    del bd_addr_str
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
    tx_01_packets: int = 0
    tx_31_packets: int = 0
    tx_errors: int = 0
    tx_stutters: int = 0
    tx_dt_ms: list[float] = field(default_factory=list)
    tx_win_dt_ms: deque[float] = field(default_factory=lambda: deque(maxlen=1000))
    tx_stutter_events: list[dict[str, Any]] = field(default_factory=list)
    rx_packets: int = 0
    rx_crc_errors: int = 0
    rx_39_packets: int = 0
    rx_39_crc_errors: int = 0
    rx_rumble_packets: int = 0
    rx_led_packets: int = 0
    rx_feat_crc_errors: int = 0
    feat_gets: int = 0
    feat_sets: int = 0
    feat_08_disconnects: int = 0
    peer_bd_addr: str = ""
    reconnected_outgoing: bool = False
    full_report_mode: bool = False

    def record_tx(self, ok: bool, report_id: int = 0x31) -> None:
        now = time.perf_counter()
        if self.start_time is None:
            self.start_time = now
            self.last_report_time = now
        if not ok:
            self.tx_errors += 1
        else:
            self.tx_packets += 1
            if report_id == 0x01:
                self.tx_01_packets += 1
            elif report_id == 0x31:
                self.tx_31_packets += 1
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
                f"[DS-STATS] tx={self.tx_packets} (0x01={self.tx_01_packets} 0x31={self.tx_31_packets}) "
                f"hz={hz:.1f} dt_avg={dt_avg:.2f}ms dt_p95={dt_p95:.2f}ms dt_max={dt_max:.2f}ms "
                f"stutters={self.tx_stutters} tx_err={self.tx_errors} rx_out={self.rx_packets} "
                f"rx_39={self.rx_39_packets}",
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
            "tx_01_packets": self.tx_01_packets,
            "tx_31_packets": self.tx_31_packets,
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
            "rx_39_packets": self.rx_39_packets,
            "rx_39_crc_errors": self.rx_39_crc_errors,
            "rx_rumble_packets": self.rx_rumble_packets,
            "rx_led_packets": self.rx_led_packets,
            "rx_feat_crc_errors": self.rx_feat_crc_errors,
            "feat_gets": self.feat_gets,
            "feat_sets": self.feat_sets,
            "feat_08_disconnects": self.feat_08_disconnects,
            "peer_bd_addr": self.peer_bd_addr,
            "reconnected_outgoing": self.reconnected_outgoing,
            "full_report_mode": self.full_report_mode,
            "tx_stutter_events": self.tx_stutter_events,
        }


class DualSenseProtocolState:
    """Pure-Python DualSense (CFI-ZCT1W) BT HID protocol state machine."""

    def __init__(self, *, start_in_31: bool = False, strict_feat_08: bool = True) -> None:
        self.full_report_mode: bool = start_in_31
        self.strict_feat_08: bool = strict_feat_08
        self.feat_80_cmd: int = 0
        self.feat_80_subcmd: int = 0
        self.feat_81_busy_polls: int = 0

    def handle_ctrl_sdu(
        self,
        sdu: bytes,
        bd_addr_bytes: bytes,
        telemetry: DualSenseTelemetry,
    ) -> tuple[bytes | None, bool]:
        """Handle a HID Control (PSM 0x0011) SDU.

        Returns (response_pdu_or_none, should_disconnect_reason_13).
        """
        if not sdu:
            return None, False
        hdr = sdu[0]
        if hdr == 0x43 and len(sdu) >= 2:
            rep_id = sdu[1]
            telemetry.feat_gets += 1
            if rep_id == 0x05:
                self.full_report_mode = True
                telemetry.full_report_mode = True
                rep = build_feature_report(rep_id, bd_addr_bytes)
            elif rep_id == 0x81:
                busy = self.feat_81_busy_polls > 0
                if self.feat_81_busy_polls > 0:
                    self.feat_81_busy_polls -= 1
                rep = build_feature_report(
                    rep_id,
                    bd_addr_bytes,
                    feat_80_cmd=self.feat_80_cmd,
                    feat_80_subcmd=self.feat_80_subcmd,
                    feat_81_busy=busy,
                )
            else:
                rep = build_feature_report(rep_id, bd_addr_bytes)
            if rep is not None:
                return b"\xA3" + rep, False
            return b"\x04", False

        if hdr == 0x53 and len(sdu) >= 2:
            rep_id = sdu[1]
            if rep_id == 0x08 and self.strict_feat_08:
                telemetry.feat_08_disconnects += 1
                return None, True
            expected_len = FEATURE_REPORT_SIZES.get(rep_id)
            if expected_len is not None and len(sdu) >= 1 + expected_len:
                payload_end = expected_len - 4
                expected_crc = ds_crc32(0x53, sdu[1 : 1 + payload_end])
                got_crc = struct.unpack_from("<I", sdu, 1 + payload_end)[0]
                if expected_crc != got_crc:
                    telemetry.rx_feat_crc_errors += 1
            if rep_id == 0x80:
                if len(sdu) >= 4:
                    self.feat_80_cmd = sdu[2]
                    self.feat_80_subcmd = sdu[3]
                self.feat_81_busy_polls = 1
            telemetry.feat_sets += 1
            return b"\x00", False

        if (hdr & 0xF0) == 0x70:
            return b"\x00", False

        return None, False

    def handle_int_sdu(self, sdu: bytes, telemetry: DualSenseTelemetry) -> None:
        """Handle a HID Interrupt (PSM 0x0013) OUTPUT SDU."""
        if len(sdu) >= 79 and sdu[0] == 0xA2 and sdu[1] == 0x31:
            telemetry.rx_packets += 1
            expected = ds_crc32(0xA2, sdu[1:75])
            got = struct.unpack_from("<I", sdu, 75)[0]
            if expected != got:
                telemetry.rx_crc_errors += 1
            if (sdu[3] & 0x03) != 0 or sdu[5] != 0 or sdu[6] != 0:
                telemetry.rx_rumble_packets += 1
            if (sdu[4] & 0x05) != 0 or (sdu[41] & 0x03) != 0:
                telemetry.rx_led_packets += 1
        elif len(sdu) >= 548 and sdu[0] == 0xA2 and sdu[1] == 0x39:
            telemetry.rx_39_packets += 1
            expected = ds_crc32(0xA2, sdu[1:544])
            got = struct.unpack_from("<I", sdu, 544)[0]
            if expected != got:
                telemetry.rx_39_crc_errors += 1

    def next_input_pdu(
        self,
        seq: int,
        phase: float,
        *,
        sensor_ts: int = 0,
        headset_plugged: bool = False,
        mic_muted: bool = False,
    ) -> tuple[bytes, int]:
        if self.full_report_mode:
            return (
                b"\xA1"
                + build_input_report_31(
                    seq,
                    phase,
                    sensor_ts=sensor_ts,
                    headset_plugged=headset_plugged,
                    mic_muted=mic_muted,
                ),
                0x31,
            )
        return b"\xA1" + build_input_report_01(seq, phase), 0x01


async def run_dualsense(args: argparse.Namespace) -> int:
    if _BUMBLE_IMPORT_ERROR is not None:
        raise RuntimeError(
            f"Google Bumble is required to run bumble_dualsense.py: {_BUMBLE_IMPORT_ERROR}"
        )

    telemetry = DualSenseTelemetry(
        target_hz=args.rate,
        full_report_mode=bool(args.start_in_31),
    )
    proto_state = DualSenseProtocolState(
        start_in_31=bool(args.start_in_31),
        strict_feat_08=not bool(args.no_strict_feat_08),
    )
    stop_event = asyncio.Event()
    tx_task: asyncio.Task[None] | None = None
    action_tasks: list[asyncio.Task[Any]] = []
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
        try:
            await device.send_command(
                hci.HCI_Write_Default_Link_Policy_Settings_Command(default_link_policy_settings=0x0001)
            )
        except Exception as exc:
            print(f"[UB500-BT] Write_Default_Link_Policy warning: {exc}", flush=True)
        bd_addr = str(device.public_address)
        bd_bytes = bytes(device.public_address)
        device.sdp_service_records = make_hid_sdp_records(bd_addr)

        async def _disable_scan() -> None:
            try:
                await device.set_discoverable(False)
                await device.set_connectable(False)
            except Exception:
                pass

        async def _disconnect_with_reason(reason: int, label: str) -> None:
            conn = active_conn
            if conn is None:
                return
            try:
                print(f"[UB500-BT] {label}: disconnecting handle=0x{conn.handle:04x} reason=0x{reason:02x}", flush=True)
                await conn.disconnect(reason)
            except Exception as exc:
                print(f"[UB500-BT] Disconnect failed: {exc}", flush=True)

        ctrl_opened = False
        int_opened = False

        def on_ctrl_channel(chan: l2cap.ClassicChannel, already_open: bool = False) -> None:
            nonlocal ctrl_opened

            def on_open() -> None:
                nonlocal ctrl_opened
                ctrl_opened = True
                print("[HID-CTRL] L2CAP 0x0011 open", flush=True)

            def on_sdu(sdu: bytes) -> None:
                resp, should_drop = proto_state.handle_ctrl_sdu(sdu, bd_bytes, telemetry)
                if should_drop:
                    print("[HID-CTRL] Forbidden SET_REPORT Feature 0x08 received -> dropping ACL (reason=0x13)", flush=True)
                    action_tasks.append(
                        asyncio.create_task(
                            _disconnect_with_reason(
                                hci.HCI_REMOTE_USER_TERMINATED_CONNECTION_ERROR,
                                "Feature 0x08 disconnect trap",
                            )
                        )
                    )
                    return
                if resp is not None:
                    chan.send_pdu(resp)

            chan.on(chan.EVENT_OPEN, on_open)
            chan.sink = on_sdu
            if already_open:
                on_open()

        def on_int_channel(chan: l2cap.ClassicChannel, already_open: bool = False) -> None:
            nonlocal tx_task

            def on_sdu(sdu: bytes) -> None:
                proto_state.handle_int_sdu(sdu, telemetry)

            async def tx_loop() -> None:
                period = 1.0 / max(args.rate, 1.0)
                seq = 0
                phase = 0.0
                sensor_ts = 0
                stream_start = time.perf_counter()
                next_t = stream_start
                try:
                    while not stop_event.is_set() and chan.state == l2cap.ClassicChannel.State.OPEN:
                        now = time.perf_counter()
                        if now < next_t:
                            await asyncio.sleep(next_t - now)
                        next_t += period
                        if time.perf_counter() - next_t > 0.05:
                            next_t = time.perf_counter()
                        mic_muted = (
                            args.toggle_mute_after > 0
                            and (time.perf_counter() - stream_start) >= args.toggle_mute_after
                        )
                        pdu, report_id = proto_state.next_input_pdu(
                            seq,
                            phase,
                            sensor_ts=sensor_ts,
                            headset_plugged=bool(args.headset_plugged),
                            mic_muted=mic_muted,
                        )
                        try:
                            chan.send_pdu(pdu)
                            telemetry.record_tx(True, report_id=report_id)
                        except Exception:
                            telemetry.record_tx(False, report_id=report_id)
                        seq = (seq + 1) & 0xFF
                        phase += 0.05
                        sensor_ts = (sensor_ts + int(round(period * 1_000_000.0))) & 0xFFFFFFFF
                except asyncio.CancelledError:
                    pass

            async def _abrupt_disconnect_after(delay_s: float) -> None:
                try:
                    await asyncio.sleep(delay_s)
                    if stop_event.is_set() or active_conn is None:
                        return
                    await _disconnect_with_reason(
                        hci.HCI_CONNECTION_TIMEOUT_ERROR,
                        "Abrupt ACL drop",
                    )
                    stop_event.set()
                except Exception:
                    pass

            def on_open() -> None:
                nonlocal tx_task, int_opened
                int_opened = True
                mode = "0x31" if proto_state.full_report_mode else "0x01 (waiting for GET 0x05)"
                print(
                    f"[HID-INT] L2CAP 0x0013 open -> streaming {mode} at {args.rate} Hz",
                    flush=True,
                )
                asyncio.create_task(_disable_scan())
                if args.duration > 0:
                    asyncio.get_running_loop().call_later(args.duration, stop_event.set)
                if args.abrupt_disconnect_after > 0:
                    action_tasks.append(
                        asyncio.create_task(_abrupt_disconnect_after(args.abrupt_disconnect_after))
                    )
                if tx_task is None or tx_task.done():
                    tx_task = asyncio.create_task(tx_loop())

            def on_close() -> None:
                print("[HID-INT] L2CAP 0x0013 closed", flush=True)
                if tx_task is not None and not tx_task.done():
                    tx_task.cancel()

            chan.on(chan.EVENT_OPEN, on_open)
            chan.on(chan.EVENT_CLOSE, on_close)
            chan.sink = on_sdu
            if already_open:
                on_open()

        ctrl_srv = device.create_l2cap_server(spec=l2cap.ClassicChannelSpec(psm=0x0011))
        ctrl_srv.on(ctrl_srv.EVENT_CONNECTION, on_ctrl_channel)
        int_srv = device.create_l2cap_server(spec=l2cap.ClassicChannelSpec(psm=0x0013))
        int_srv.on(int_srv.EVENT_CONNECTION, on_int_channel)

        def on_connection(connection) -> None:
            nonlocal active_conn
            active_conn = connection
            telemetry.peer_bd_addr = str(connection.peer_address).split("/")[0].upper()
            print(f"[UB500-BT] Connected: {connection.peer_address} (handle=0x{connection.handle:04x})", flush=True)

            def on_disconn(reason) -> None:
                nonlocal active_conn, ctrl_opened, int_opened
                if active_conn is connection:
                    active_conn = None
                    ctrl_opened = False
                    int_opened = False
                print(f"[UB500-BT] Disconnected: reason={reason}", flush=True)
                if args.exit_on_disconnect:
                    stop_event.set()

            connection.on("disconnection", on_disconn)
            connection.on("classic_pairing", lambda: print("[UB500-BT] Classic pairing succeeded", flush=True))
            connection.on("classic_pairing_failure", lambda err: print(f"[UB500-BT] Classic pairing failed: {err}", flush=True))

        device.on("connection", on_connection)

        async def _outgoing_reconnect(target_addr: str, delay_s: float) -> None:
            nonlocal active_conn
            try:
                if delay_s > 0:
                    await asyncio.sleep(delay_s)
                conn = None
                for attempt in range(1, 16):
                    if stop_event.is_set():
                        return
                    if active_conn is not None:
                        conn = active_conn
                        break
                    print(
                        f"[UB500-BT] Initiating outgoing reconnect to {target_addr} (attempt {attempt}/15)...",
                        flush=True,
                    )
                    try:
                        conn = await device.connect(target_addr, transport=core.PhysicalTransport.BR_EDR)
                        active_conn = conn
                        telemetry.peer_bd_addr = str(conn.peer_address).split("/")[0].upper()
                        telemetry.reconnected_outgoing = True
                        break
                    except Exception as exc:
                        print(f"[UB500-BT] Outgoing connect attempt {attempt} failed: {exc}", flush=True)
                        await asyncio.sleep(0.8)
                if conn is None or stop_event.is_set():
                    return

                # Wait for host-initiated role switch + encryption before opening L2CAP
                # so we do not collide with M62 manage_role() (LMP error 0x24) or trigger a
                # spurious mid-stream re-pairing (wrong event name previously fired at t=4s).
                enc_event = asyncio.Event()
                if getattr(conn, "encryption", 0) or ctrl_opened or int_opened:
                    enc_event.set()
                else:
                    def _on_enc(*_args: Any) -> None:
                        if getattr(conn, "encryption", 0) or ctrl_opened or int_opened:
                            enc_event.set()
                    conn.on(conn.EVENT_CONNECTION_ENCRYPTION_CHANGE, _on_enc)
                    try:
                        await asyncio.wait_for(enc_event.wait(), timeout=4.0)
                    except asyncio.TimeoutError:
                        if not getattr(conn, "encryption", 0) and not ctrl_opened and not int_opened:
                            print("[UB500-BT] Encryption not initiated by host within 4s; trying auth/encrypt", flush=True)
                            try:
                                await conn.authenticate()
                            except Exception as exc:
                                print(f"[UB500-BT] authenticate warning: {exc}", flush=True)
                            if not getattr(conn, "encryption", 0) and not ctrl_opened and not int_opened:
                                try:
                                    await conn.encrypt()
                                except Exception as exc:
                                    print(f"[UB500-BT] encrypt warning: {exc}", flush=True)

                await asyncio.sleep(0.15)
                if stop_event.is_set() or active_conn is not conn:
                    return
                if not ctrl_opened:
                    ctrl_ch = await conn.create_l2cap_channel(spec=l2cap.ClassicChannelSpec(psm=0x0011))
                    on_ctrl_channel(ctrl_ch, already_open=True)
                if not int_opened:
                    int_ch = await conn.create_l2cap_channel(spec=l2cap.ClassicChannelSpec(psm=0x0013))
                    on_int_channel(int_ch, already_open=True)
            except Exception as exc:
                print(f"[UB500-BT] Outgoing reconnect error: {exc}", flush=True)

        await device.set_discoverable(True)
        await device.set_connectable(True)
        print(f"[UB500] Ready and discoverable/connectable at {bd_addr}", flush=True)

        if args.reconnect_to:
            action_tasks.append(
                asyncio.create_task(_outgoing_reconnect(args.reconnect_to, args.reconnect_delay))
            )

        if args.timeout > 0:
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=args.timeout)
            except asyncio.TimeoutError:
                print(f"[UB500] Timeout ({args.timeout}s) reached", flush=True)
        else:
            await stop_event.wait()

        for task in action_tasks:
            if not task.done():
                task.cancel()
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


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transport", default="usb:2357:0604", help="Bumble HCI transport (default: usb:2357:0604)")
    parser.add_argument("--name", default="DualSense Wireless Controller", help="Bluetooth device name")
    parser.add_argument("--rate", type=float, default=250.0, help="Input report rate in Hz (default: 250)")
    parser.add_argument("--duration", type=float, default=0.0, help="Seconds to stream after HID INT opens")
    parser.add_argument("--timeout", type=float, default=0.0, help="Overall timeout in seconds")
    parser.add_argument("--report", default="", help="Optional path to write JSON summary report")
    parser.add_argument("--reconnect-to", default="", help="Initiate outgoing BR/EDR reconnect to target BD_ADDR")
    parser.add_argument("--reconnect-delay", type=float, default=0.5, help="Delay in seconds before outgoing reconnect")
    parser.add_argument("--start-in-31", action="store_true", help="Legacy mode: start immediately in 0x31 without waiting for GET_REPORT 0x05")
    parser.add_argument("--no-strict-feat-08", action="store_true", help="Do not drop ACL when forbidden SET_REPORT Feature 0x08 arrives")
    parser.add_argument("--headset-plugged", action="store_true", help="Set 3.5mm headset plugged bit in 0x31 input reports")
    parser.add_argument("--toggle-mute-after", type=float, default=0.0, help="Set mic mute bit in 0x31 input reports after N seconds")
    parser.add_argument("--abrupt-disconnect-after", type=float, default=0.0, help="Abruptly drop ACL N seconds after HID INT opens")
    parser.add_argument("--exit-on-disconnect", action="store_true", help="Exit and flush JSON report immediately when peer disconnects")
    return parser.parse_args(argv)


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
