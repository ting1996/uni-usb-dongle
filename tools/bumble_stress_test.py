#!/usr/bin/env python3
"""Automated stress and reliability test suite for M62 USB dongle with AX210 and UB500.

Orchestrates real-hardware Bluetooth Classic A2DP audio (Intel AX210 via Google Bumble),
DualSense BT HID controller emulation (TP-Link UB500 via Google Bumble), M62 USB HID
management/audio verification, and optional CH340 UART anomaly monitoring.
"""

from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
from dataclasses import asdict, dataclass, field
import json
import math
import os
from pathlib import Path
import queue
import re
import struct
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Callable

if __package__:
    from .bluetooth_check import address as parse_bt_address, format_address, radio_state
    from .uart_monitor import open_uart
    from .usb_audio_check import (
        _winmm_wave_types,
        find_windows_wavein_device,
        find_windows_waveout_device,
        play_pcm_windows,
        read_audio_metrics,
        record_pcm_windows,
    )
    from .usb_device_check import _request
    from .usb_hid_check import (
        CODEC_IDS,
        DS_POLL_IDS,
        HidPort,
        MIC_SOURCE_IDS,
        PROFILE_IDS,
        read_dualsense_metrics,
        read_mic_state,
        read_profile_state,
        remove_audio,
        set_mic_source,
        set_profile,
    )
else:
    from bluetooth_check import address as parse_bt_address, format_address, radio_state
    from uart_monitor import open_uart
    from usb_audio_check import (
        _winmm_wave_types,
        find_windows_wavein_device,
        find_windows_waveout_device,
        play_pcm_windows,
        read_audio_metrics,
        record_pcm_windows,
    )
    from usb_device_check import _request
    from usb_hid_check import (
        CODEC_IDS,
        DS_POLL_IDS,
        HidPort,
        MIC_SOURCE_IDS,
        PROFILE_IDS,
        read_dualsense_metrics,
        read_mic_state,
        read_profile_state,
        remove_audio,
        set_mic_source,
        set_profile,
    )


REPO_ROOT = Path(__file__).resolve().parents[1]
BUMBLE_SCRIPTS_DIR = REPO_ROOT / ".agents" / "skills" / "bumble-hw-bench" / "scripts"
A2DP_SINK_SCRIPT = BUMBLE_SCRIPTS_DIR / "bumble_a2dp_sink.py"
DUALSENSE_SCRIPT = BUMBLE_SCRIPTS_DIR / "bumble_dualsense.py"

CMD_PAIR_CONTROLLER = 0x14
CMD_PAIR_AUDIO = 0x19
CMD_DISCONNECT = 0x1A

READY_RE = re.compile(r"Ready and discoverable/connectable at ([0-9A-Fa-f:]{17})")
UART_FATAL_PATTERNS = (
    re.compile(r"\[FATAL\]", re.IGNORECASE),
    re.compile(r"Guru Meditation", re.IGNORECASE),
    re.compile(r"\bHardFault\b", re.IGNORECASE),
    re.compile(r"\bassert(?:ion)?\s+failed\b", re.IGNORECASE),
    re.compile(r"\bpanic\b", re.IGNORECASE),
    re.compile(r"\bWDT\s+reset\b", re.IGNORECASE),
)
UART_HEAP_RE = re.compile(r"\[STATS\]\s+heap\s+free=(\d+)\s+min_ever=(\d+)(?:\s+up_s=(\d+))?")

RELIABILITY_SCENARIOS = (
    "rel_audio_cycle",
    "rel_controller_cycle",
    "rel_codec_switch",
    "rel_coex_drop_recover",
)
EDGE_SCENARIOS = (
    "edge_ldac_48k_96k",
    "edge_small_mtu_672",
    "edge_live_codec_reconfig",
    "edge_usb_burst_pause_resume",
    "edge_sink_suspend_delay_report",
    "edge_abrupt_drop_mid_stream",
    "edge_coex_48k_midstream_ctrl_toggle",
    "edge_ytmusic_long_ldac_soak",
    "edge_ytmusic_track_skip_cycles",
    "edge_ytmusic_rf_jitter_backpressure",
    "edge_tx_queue_stall_drop",
    "edge_idle_reconnect_leak",
    "edge_ds_device_initiated_reconnect",
    "edge_theatre_u_device_initiated_reconnect",
    "edge_real_devices_coex_reconnect_race",
    "edge_theatre_u_overrun_underrun_ldac_48k",
    "edge_theatre_u_overrun_underrun_aac_mtu679",
    "edge_theatre_u_ldac_96k_rf_burst",
    "edge_theatre_u_hfp_sco_a2dp_resume",
)
STRESS_SCENARIOS = (
    "stress_coex_soak",
    "stress_poll_sweep",
    "stress_coex_750hz_burst",
    "stress_rapid_reconnect_heap_leak",
    "stress_overnight_soak",
)
ALL_SCENARIOS = RELIABILITY_SCENARIOS + EDGE_SCENARIOS + STRESS_SCENARIOS


@dataclass
class ScenarioThresholds:
    max_overflows: int = 0
    max_underflows: int = 0
    max_audio_errors: int = 0
    max_seq_gaps: int = 0
    max_codec_errors: int = 0
    max_sink_underruns: int = 0
    max_sink_overruns: int = 0
    max_tx_err: int = 0
    min_usb_audio_ratio: float = 0.95
    min_bt_audio_ratio: float = 0.90
    min_ds_rate_ratio: float = 0.85


@dataclass
class ScenarioResult:
    name: str
    category: str
    passed: bool
    duration_s: float
    failures: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)


def compute_radio_deltas(before: dict[str, Any], after: dict[str, Any]) -> dict[str, int]:
    """Compute unsigned 32-bit wrapped counter deltas between two radio_state snapshots."""
    return {
        "usb_bytes": (int(after["usb_bytes"]) - int(before["usb_bytes"])) & 0xFFFFFFFF,
        "bluetooth_bytes": (int(after["bluetooth_bytes"]) - int(before["bluetooth_bytes"])) & 0xFFFFFFFF,
        "underflows": (int(after["underflows"]) - int(before["underflows"])) & 0xFFFFFFFF,
        "overflows": (int(after["overflows"]) - int(before["overflows"])) & 0xFFFFFFFF,
        "audio_errors": (int(after["audio_errors"]) - int(before["audio_errors"])) & 0xFFFFFFFF,
    }


def evaluate_audio_metrics(
    deltas: dict[str, int],
    expected_pcm_bytes: int,
    ax210_summary: dict[str, Any] | None,
    thresholds: ScenarioThresholds = ScenarioThresholds(),
) -> list[str]:
    """Return a list of failure reasons for M62 + AX210 audio metrics."""
    failures: list[str] = []
    if deltas["overflows"] > thresholds.max_overflows:
        failures.append(f"M62 overflows={deltas['overflows']} > {thresholds.max_overflows}")
    if deltas["underflows"] > thresholds.max_underflows:
        failures.append(f"M62 underflows={deltas['underflows']} > {thresholds.max_underflows}")
    if deltas["audio_errors"] > thresholds.max_audio_errors:
        failures.append(f"M62 audio_errors={deltas['audio_errors']} > {thresholds.max_audio_errors}")
    if expected_pcm_bytes > 0:
        min_usb = int(expected_pcm_bytes * thresholds.min_usb_audio_ratio)
        min_bt = int(expected_pcm_bytes * thresholds.min_bt_audio_ratio)
        if deltas["usb_bytes"] < min_usb:
            failures.append(f"M62 usb_bytes={deltas['usb_bytes']} < {min_usb}")
        if deltas["bluetooth_bytes"] < min_bt:
            failures.append(f"M62 bluetooth_bytes={deltas['bluetooth_bytes']} < {min_bt}")

    if ax210_summary is not None:
        sessions = ax210_summary.get("sessions", [])
        if not sessions:
            failures.append("AX210 recorded 0 A2DP sessions")
        else:
            total_seq_gaps = sum(int(s.get("seq_gaps", 0)) for s in sessions)
            total_codec_err = sum(int(s.get("codec_errors", 0)) for s in sessions)
            total_packets = sum(int(s.get("packets", 0)) for s in sessions)
            total_sink_underruns = sum(int(s.get("sink_underruns", 0)) for s in sessions)
            total_sink_overruns = sum(int(s.get("sink_overruns", 0)) for s in sessions)
            if total_packets == 0:
                failures.append("AX210 received 0 RTP packets")
            if total_seq_gaps > thresholds.max_seq_gaps:
                failures.append(f"AX210 seq_gaps={total_seq_gaps} > {thresholds.max_seq_gaps}")
            if total_codec_err > thresholds.max_codec_errors:
                failures.append(f"AX210 codec_errors={total_codec_err} > {thresholds.max_codec_errors}")
            if total_sink_underruns > thresholds.max_sink_underruns:
                failures.append(f"AX210 sink_underruns={total_sink_underruns} > {thresholds.max_sink_underruns}")
            if total_sink_overruns > thresholds.max_sink_overruns:
                failures.append(f"AX210 sink_overruns={total_sink_overruns} > {thresholds.max_sink_overruns}")
    return failures


def evaluate_controller_metrics(
    ub500_summary: dict[str, Any] | None,
    target_hz: float,
    thresholds: ScenarioThresholds = ScenarioThresholds(),
    *,
    require_full_report_mode: bool = False,
) -> list[str]:
    """Return a list of failure reasons for UB500 DualSense controller metrics."""
    failures: list[str] = []
    if ub500_summary is None:
        failures.append("UB500 summary missing")
        return failures
    tx_err = int(ub500_summary.get("tx_errors", ub500_summary.get("tx_err", 0)))
    reports_sent = int(ub500_summary.get("tx_packets", ub500_summary.get("reports_sent", 0)))
    achieved_hz = float(ub500_summary.get("actual_hz", ub500_summary.get("hz", 0.0)))
    if reports_sent == 0:
        failures.append("UB500 sent 0 DualSense input reports")
    if tx_err > thresholds.max_tx_err:
        failures.append(f"UB500 tx_errors={tx_err} > {thresholds.max_tx_err}")
    min_hz = target_hz * thresholds.min_ds_rate_ratio
    if achieved_hz < min_hz:
        failures.append(f"UB500 achieved rate {achieved_hz:.1f} Hz < {min_hz:.1f} Hz (target {target_hz:.0f} Hz)")
    feat_08_disc = int(ub500_summary.get("feat_08_disconnects", 0))
    if feat_08_disc > 0:
        failures.append(f"UB500 dropped by forbidden Feature 0x08 (count={feat_08_disc})")
    rx_crc_err = int(ub500_summary.get("rx_crc_errors", 0))
    if rx_crc_err > 0:
        failures.append(f"UB500 rx_crc_errors={rx_crc_err}")
    rx_39_crc_err = int(ub500_summary.get("rx_39_crc_errors", 0))
    if rx_39_crc_err > 0:
        failures.append(f"UB500 rx_39_crc_errors={rx_39_crc_err}")
    rx_feat_crc_err = int(ub500_summary.get("rx_feat_crc_errors", 0))
    if rx_feat_crc_err > 0:
        failures.append(f"UB500 rx_feat_crc_errors={rx_feat_crc_err}")
    if require_full_report_mode:
        tx_31 = int(ub500_summary.get("tx_31_packets", 0))
        feat_gets = int(ub500_summary.get("feat_gets", 0))
        if tx_31 == 0:
            failures.append("UB500 never upgraded to full 0x31 input reports")
        if feat_gets == 0:
            failures.append("UB500 received 0 GET_REPORT feature requests")
    return failures


def scan_uart_anomalies(uart_text: str) -> list[str]:
    """Scan captured UART log text for fatal firmware errors or panics."""
    hits: list[str] = []
    for line in uart_text.splitlines():
        for pat in UART_FATAL_PATTERNS:
            if pat.search(line):
                hits.append(line.strip())
                break
    return hits


UART_LDAC_ABR_RE = re.compile(
    r"\[AUDIO\] ldac abr eqmid=(\d+)->(\d+) ceil=(\d+) probe=(\d+) txq=(\d+) ret=(\d+)"
)


def parse_uart_ldac_abr_events(uart_text: str) -> list[dict[str, int]]:
    """Extract [AUDIO] ldac abr transition events from captured UART logs."""
    events: list[dict[str, int]] = []
    for line in uart_text.splitlines():
        m = UART_LDAC_ABR_RE.search(line)
        if m:
            events.append(
                {
                    "prev": int(m.group(1)),
                    "next": int(m.group(2)),
                    "ceil": int(m.group(3)),
                    "probe": int(m.group(4)),
                    "txq": int(m.group(5)),
                    "ret": int(m.group(6)),
                }
            )
    return events


def evaluate_ldac_abr_stability(
    events: list[dict[str, int]],
    duration_s: float,
    max_transitions_per_min: float = 12.0,
) -> list[str]:
    """Check LDAC ABR transitions for illegal HQ/Q2 latches or thrashing."""
    failures: list[str] = []
    for ev in events:
        if ev["next"] == 0:
            failures.append(f"LDAC ABR entered illegal HQ (0): {ev}")
        if ev["ceil"] in (5, 6):
            failures.append(f"LDAC ABR latched illegal ceiling below MQ (ceil={ev['ceil']}): {ev}")
    if duration_s >= 10.0 and len(events) > 6:
        rate_per_min = (len(events) * 60.0) / duration_s
        if rate_per_min > max_transitions_per_min:
            failures.append(
                f"LDAC ABR thrashing: {len(events)} transitions in {duration_s:.1f}s "
                f"({rate_per_min:.1f}/min > {max_transitions_per_min:.1f}/min)"
            )
    return failures


def parse_uart_heap_stats(uart_text: str) -> list[dict[str, int]]:
    """Extract [STATS] heap free/min_ever/up_s samples from captured UART logs."""
    samples: list[dict[str, int]] = []
    for line in uart_text.splitlines():
        m = UART_HEAP_RE.search(line)
        if m:
            entry = {"free": int(m.group(1)), "min_ever": int(m.group(2))}
            if m.group(3) is not None:
                entry["up_s"] = int(m.group(3))
            samples.append(entry)
    return samples


def evaluate_heap_stability(
    samples: list[dict[str, int]],
    max_drop_bytes: int = 256,
) -> list[str]:
    """Verify FreeRTOS heap free bytes do not leak monotonically across samples."""
    if len(samples) < 2:
        return []
    first_free = samples[0]["free"]
    last_free = samples[-1]["free"]
    drop = first_free - last_free
    if drop > max_drop_bytes:
        return [
            f"heap leak suspected: free dropped by {drop} bytes "
            f"(first={first_free}, last={last_free}, min_ever={samples[-1]['min_ever']})"
        ]
    return []


def resolve_scenarios(suite: str, selected: list[str] | None) -> list[str]:
    """Resolve the ordered list of scenario names to execute."""
    if selected:
        unknown = [name for name in selected if name not in ALL_SCENARIOS]
        if unknown:
            raise ValueError(f"Unknown scenario(s): {', '.join(unknown)}")
        return list(dict.fromkeys(selected))
    if suite == "reliability":
        return list(RELIABILITY_SCENARIOS)
    if suite == "edge":
        return list(EDGE_SCENARIOS)
    if suite == "stress":
        return list(STRESS_SCENARIOS)
    if suite == "all":
        return list(ALL_SCENARIOS)
    raise ValueError(f"Unknown suite: {suite!r}")


def build_sine_tone_pcm(seconds: float, rate: int = 44100, freq: float = 440.0, amplitude: int = 8000) -> bytes:
    """Generate 16-bit signed stereo PCM sine wave bytes."""
    total_frames = int(round(seconds * rate))
    buf = bytearray(total_frames * 4)
    step = 2.0 * math.pi * freq / rate
    for i in range(total_frames):
        val = round(amplitude * math.sin(step * i))
        struct.pack_into("<hh", buf, i * 4, val, val)
    return bytes(buf)


def build_music_like_pcm(seconds: float, rate: int = 44100, amplitude: int = 12000) -> bytes:
    """Generate broadband stereo music-like PCM with harmonics, stereo width, and transients."""
    total_frames = int(round(seconds * rate))
    buf = bytearray(total_frames * 4)
    two_pi = 2.0 * math.pi
    l_freqs = (110.0, 220.0, 329.63, 440.0, 659.25, 1318.5, 3520.0)
    r_freqs = (110.0, 221.5, 331.0, 440.0, 662.0, 1325.0, 3535.0)
    weights = (0.28, 0.22, 0.16, 0.14, 0.10, 0.06, 0.04)
    beat_samples = max(1, rate // 2)
    for i in range(total_frames):
        t = i / rate
        beat_pos = (i % beat_samples) / rate
        env = 0.65 + 0.35 * math.exp(-beat_pos * 12.0)
        l_sum = 0.0
        r_sum = 0.0
        for lf, rf, w in zip(l_freqs, r_freqs, weights):
            l_sum += w * math.sin(two_pi * lf * t)
            r_sum += w * math.sin(two_pi * rf * t + 0.4)
        l_val = max(-32767, min(32767, round(amplitude * env * l_sum)))
        r_val = max(-32767, min(32767, round(amplitude * env * r_sum)))
        struct.pack_into("<hh", buf, i * 4, l_val, r_val)
    return bytes(buf)


class UartCapture:
    """Background CH340 UART reader that stays open across scenarios to avoid open-pulse resets."""

    def __init__(self, port_name: str, baud: int = 115200, log_path: Path | None = None) -> None:
        self.port_name = port_name
        self.baud = baud
        self.log_path = log_path
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._chunks: list[str] = []
        self._cursor = 0

    def start(self) -> None:
        import serial

        self._serial_mod = serial
        self._port = open_uart(serial, self.port_name, self.baud)
        self._log_file = open(self.log_path, "ab") if self.log_path else None
        self._thread = threading.Thread(target=self._run, name="uart-capture", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                data = self._port.read(4096)
            except Exception:
                break
            if data:
                if self._log_file is not None:
                    self._log_file.write(data)
                    self._log_file.flush()
                text = data.decode("utf-8", errors="replace")
                with self._lock:
                    self._chunks.append(text)

    def mark(self) -> int:
        with self._lock:
            return len(self._chunks)

    def read_since(self, marker: int) -> str:
        with self._lock:
            return "".join(self._chunks[marker:])

    def close(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        try:
            self._port.close()
        except Exception:
            pass
        if self._log_file is not None:
            try:
                self._log_file.close()
            except Exception:
                pass


class BumbleProcess:
    """Managed Bumble emulator subprocess with ready detection and JSON report loading."""

    def __init__(self, cmd: list[str], report_path: Path, label: str) -> None:
        self.cmd = cmd
        self.report_path = report_path
        self.label = label
        self.proc: subprocess.Popen[str] | None = None
        self.bd_addr: str | None = None
        self.lines: list[str] = []
        self._ready_event = threading.Event()
        self._reader_thread: threading.Thread | None = None

    def tail_logs(self, n: int = 10) -> str:
        return "\n".join(self.lines[-n:])

    def start(self, ready_timeout: float = 45.0) -> str:
        self.proc = subprocess.Popen(
            self.cmd,
            cwd=str(REPO_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        self._reader_thread = threading.Thread(target=self._read_stdout, daemon=True)
        self._reader_thread.start()
        deadline = time.monotonic() + ready_timeout
        while time.monotonic() < deadline:
            if self._ready_event.wait(timeout=0.2):
                assert self.bd_addr is not None
                return self.bd_addr
            rc = self.proc.poll()
            if rc is not None:
                if self._reader_thread is not None:
                    self._reader_thread.join(timeout=1.0)
                if self._ready_event.is_set():
                    assert self.bd_addr is not None
                    return self.bd_addr
                tail = self.tail_logs(15)
                raise RuntimeError(f"{self.label} exited early (code={rc}) before becoming ready.\n{tail}")
        tail = self.tail_logs(15)
        self.stop()
        raise TimeoutError(f"{self.label} did not become ready within {ready_timeout}s.\n{tail}")

    def _read_stdout(self) -> None:
        assert self.proc is not None and self.proc.stdout is not None
        for raw in self.proc.stdout:
            line = raw.rstrip("\r\n")
            self.lines.append(line)
            m = READY_RE.search(line)
            if m and self.bd_addr is None:
                self.bd_addr = m.group(1).upper()
                self._ready_event.set()

    def wait_and_read_report(self, timeout: float = 30.0) -> dict[str, Any] | None:
        if self.proc is not None:
            try:
                self.proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                self.stop()
        if self._reader_thread is not None:
            self._reader_thread.join(timeout=2.0)
        if self.report_path.exists():
            try:
                return json.loads(self.report_path.read_text(encoding="utf-8"))
            except Exception:
                return None
        return None

    def stop(self) -> None:
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if self._reader_thread is not None:
            self._reader_thread.join(timeout=2.0)


def resolve_python_exe(explicit: str) -> str:
    if explicit:
        return explicit
    venv_py = REPO_ROOT / ".venv-bumble" / "Scripts" / "python.exe"
    if venv_py.exists():
        return str(venv_py)
    return sys.executable


def rts_reset_dongle(port_name: str, baud: int = 115200) -> None:
    import serial

    s = serial.Serial(port_name, baud)
    try:
        s.rts = True
        time.sleep(0.1)
        s.rts = False
    finally:
        s.close()


def send_bt_command(
    device: str,
    cmd: int,
    addr_str: str,
    seq: int = 120,
    timeout: float = 15.0,
) -> None:
    addr_bytes = parse_bt_address(addr_str)
    deadline = time.monotonic() + timeout
    last_exc: Exception | None = None
    while time.monotonic() < deadline:
        try:
            with HidPort(device) as port:
                resp = _request(port, cmd, seq, addr_bytes, 3)
            if resp != b"\0":
                raise RuntimeError(f"BT command 0x{cmd:02x} for {addr_str} rejected: {resp.hex()}")
            return
        except (OSError, ValueError) as exc:
            last_exc = exc
            time.sleep(0.5)
    raise RuntimeError(f"BT command 0x{cmd:02x} for {addr_str} failed opening HID: {last_exc}")


def read_radio_state_retry(
    device: str,
    timeout: float = 15.0,
    poll_interval: float = 0.5,
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    last_exc: Exception | None = None
    while time.monotonic() < deadline:
        try:
            with HidPort(device) as port:
                return radio_state(port)
        except (OSError, ValueError) as exc:
            last_exc = exc
            time.sleep(poll_interval)
    raise TimeoutError(f"Timed out reading radio_state from {device}: {last_exc}")


def wait_for_waveout_device(
    timeout: float = 25.0,
    poll_interval: float = 0.5,
) -> tuple[int, str]:
    deadline = time.monotonic() + timeout
    last_exc: Exception | None = None
    while time.monotonic() < deadline:
        try:
            return find_windows_waveout_device()
        except (ValueError, OSError) as exc:
            last_exc = exc
            time.sleep(poll_interval)
    raise ValueError(f"Timed out waiting for Windows waveOut device: {last_exc}")


def wait_for_radio_condition(
    device: str,
    predicate: Callable[[dict[str, Any]], bool],
    timeout: float,
    desc: str,
    poll_interval: float = 0.5,
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    last_state: dict[str, Any] = {}
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            with HidPort(device) as port:
                last_state = radio_state(port)
            last_error = None
            if predicate(last_state):
                return last_state
        except (OSError, ValueError) as exc:
            last_error = exc
        time.sleep(poll_interval)
    detail = f"last error={last_error}" if last_error is not None and not last_state else f"last state={json.dumps(last_state)}"
    raise TimeoutError(f"Timed out waiting for {desc}; {detail}")


def disconnect_targets(device: str, addrs: list[str], wait_s: float = 5.0) -> None:
    for idx, addr in enumerate(addrs):
        if not addr or addr == "00:00:00:00:00:00":
            continue
        try:
            send_bt_command(device, CMD_DISCONNECT, addr, seq=150 + idx)
        except Exception:
            pass
    deadline = time.monotonic() + wait_s
    while time.monotonic() < deadline:
        try:
            with HidPort(device) as port:
                st = radio_state(port)
            if not st.get("audio_connected") and st.get("controllers", 0) == 0:
                return
        except (OSError, ValueError):
            pass
        time.sleep(0.4)


def play_tone_stream_windows(
    device_id: int,
    seconds: float,
    amplitude: int = 8000,
    on_progress: Callable[[float, int], None] | None = None,
    progress_interval: float = 60.0,
    rate: int = 44100,
    music: bool = False,
) -> int:
    """Stream gapless stereo PCM via ping-pong waveOut buffers."""
    winmm = ctypes.WinDLL("winmm", use_last_error=True)
    WHDR_DONE = 0x00000001
    WAVE_FORMAT_PCM = 1
    WAVEFORMATEX, WAVEHDR = _winmm_wave_types()

    winmm.waveOutOpen.argtypes = [
        ctypes.POINTER(ctypes.c_void_p), wintypes.UINT, ctypes.POINTER(WAVEFORMATEX),
        ctypes.c_size_t, ctypes.c_size_t, wintypes.DWORD,
    ]
    winmm.waveOutOpen.restype = wintypes.UINT
    winmm.waveOutPrepareHeader.argtypes = [ctypes.c_void_p, ctypes.POINTER(WAVEHDR), wintypes.UINT]
    winmm.waveOutPrepareHeader.restype = wintypes.UINT
    winmm.waveOutWrite.argtypes = [ctypes.c_void_p, ctypes.POINTER(WAVEHDR), wintypes.UINT]
    winmm.waveOutWrite.restype = wintypes.UINT
    winmm.waveOutUnprepareHeader.argtypes = [ctypes.c_void_p, ctypes.POINTER(WAVEHDR), wintypes.UINT]
    winmm.waveOutUnprepareHeader.restype = wintypes.UINT
    winmm.waveOutReset.argtypes = [ctypes.c_void_p]
    winmm.waveOutReset.restype = wintypes.UINT
    winmm.waveOutClose.argtypes = [ctypes.c_void_p]
    winmm.waveOutClose.restype = wintypes.UINT

    chunk = (
        build_music_like_pcm(seconds=1.0, rate=rate, amplitude=amplitude)
        if music
        else build_sine_tone_pcm(seconds=1.0, rate=rate, freq=440.0, amplitude=amplitude)
    )
    chunk_len = len(chunk)
    total_chunks = max(1, int(round(seconds)))

    wfx = WAVEFORMATEX(
        wFormatTag=WAVE_FORMAT_PCM,
        nChannels=2,
        nSamplesPerSec=rate,
        nAvgBytesPerSec=rate * 4,
        nBlockAlign=4,
        wBitsPerSample=16,
        cbSize=0,
    )
    h_wave = ctypes.c_void_p()
    rc = winmm.waveOutOpen(ctypes.byref(h_wave), device_id, ctypes.byref(wfx), 0, 0, 0)
    if rc != 0:
        raise OSError(f"waveOutOpen failed: mmresult={rc}")

    bufs = [ctypes.create_string_buffer(chunk, chunk_len) for _ in range(2)]
    hdrs = [WAVEHDR(lpData=ctypes.cast(b, ctypes.c_void_p).value, dwBufferLength=chunk_len) for b in bufs]
    prepared = [False, False]
    in_flight = [False, False]

    try:
        for i in range(2):
            rc = winmm.waveOutPrepareHeader(h_wave, ctypes.byref(hdrs[i]), ctypes.sizeof(WAVEHDR))
            if rc != 0:
                raise OSError(f"waveOutPrepareHeader[{i}] failed: mmresult={rc}")
            prepared[i] = True

        submitted = 0
        completed = 0
        t_start = time.monotonic()
        next_report = t_start + progress_interval
        deadline = t_start + total_chunks + 30.0

        for i in range(min(2, total_chunks)):
            rc = winmm.waveOutWrite(h_wave, ctypes.byref(hdrs[i]), ctypes.sizeof(WAVEHDR))
            if rc != 0:
                raise OSError(f"waveOutWrite[{i}] failed: mmresult={rc}")
            in_flight[i] = True
            submitted += 1

        while completed < total_chunks:
            if time.monotonic() > deadline:
                raise TimeoutError(f"waveOut stream timed out after {total_chunks}s ({completed}/{total_chunks})")
            progressed = False
            for i in range(2):
                if in_flight[i] and (hdrs[i].dwFlags & WHDR_DONE):
                    in_flight[i] = False
                    completed += 1
                    progressed = True
                    if submitted < total_chunks:
                        rc = winmm.waveOutWrite(h_wave, ctypes.byref(hdrs[i]), ctypes.sizeof(WAVEHDR))
                        if rc != 0:
                            raise OSError(f"waveOutWrite[{i}] failed: mmresult={rc}")
                        in_flight[i] = True
                        submitted += 1
            now = time.monotonic()
            if on_progress is not None and now >= next_report:
                on_progress(now - t_start, completed * chunk_len)
                next_report = now + progress_interval
            if not progressed:
                time.sleep(0.01)

        return total_chunks * chunk_len
    finally:
        winmm.waveOutReset(h_wave)
        for i in range(2):
            if prepared[i]:
                winmm.waveOutUnprepareHeader(h_wave, ctypes.byref(hdrs[i]), ctypes.sizeof(WAVEHDR))
        winmm.waveOutClose(h_wave)


def play_tone_on_dongle(
    seconds: float,
    amplitude: int = 8000,
    on_progress: Callable[[float, int], None] | None = None,
    progress_interval: float = 60.0,
    rate: int = 44100,
    music: bool = False,
) -> int:
    last_exc: Exception | None = None
    for _ in range(5):
        dev_id, _ = wait_for_waveout_device()
        try:
            if seconds > 10.0:
                return play_tone_stream_windows(
                    dev_id,
                    seconds=seconds,
                    amplitude=amplitude,
                    on_progress=on_progress,
                    progress_interval=progress_interval,
                    rate=rate,
                    music=music,
                )
            pcm = (
                build_music_like_pcm(seconds=seconds, rate=rate, amplitude=amplitude)
                if music
                else build_sine_tone_pcm(seconds=seconds, rate=rate, amplitude=amplitude)
            )
            play_pcm_windows(dev_id, pcm, sample_rate=rate, timeout=seconds + 15.0)
            return len(pcm)
        except (OSError, RuntimeError) as exc:
            last_exc = exc
            time.sleep(0.5)
    assert last_exc is not None
    raise last_exc


def play_music_on_dongle(
    seconds: float,
    amplitude: int = 12000,
    on_progress: Callable[[float, int], None] | None = None,
    progress_interval: float = 60.0,
    rate: int = 44100,
) -> int:
    return play_tone_on_dongle(
        seconds=seconds,
        amplitude=amplitude,
        on_progress=on_progress,
        progress_interval=progress_interval,
        rate=rate,
        music=True,
    )


def set_live_codec(device: str, codec_name: str, seq: int = 110) -> None:
    """Switch preferred A2DP codec on M62 without changing USB profile or poll rate."""
    with HidPort(device) as port:
        prof = read_profile_state(port, sequence=seq)
        set_profile(
            port,
            int(prof["active"]),
            CODEC_IDS[codec_name],
            persist=False,
            ds_poll_rate=0xFF,
            sequence=seq + 1,
        )


class HardwareTestRunner:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.python_exe = resolve_python_exe(args.python_exe)
        self.thresholds = ScenarioThresholds(
            min_ds_rate_ratio=args.min_ds_rate_ratio,
        )
        self.uart: UartCapture | None = None
        self.tmp_dir = tempfile.TemporaryDirectory(prefix="bumble_stress_")

    def _report_file(self, tag: str) -> Path:
        return Path(self.tmp_dir.name) / f"{tag}_{int(time.time() * 1000)}.json"

    def _start_ax210(
        self,
        codecs: str,
        ldac_rate: str,
        duration: float,
        timeout: float,
        tag: str,
        media_mtu: int = 0,
        send_delay_report: bool = False,
        sink_suspend_resume: float = 0.0,
        sink_abort_after: float = 0.0,
        abrupt_disconnect_after: float = 0.0,
        rx_jitter_ms: float = 0.0,
        rx_jitter_every: float = 3.0,
        profile: str = "theatre-u",
        reconnect_to: str = "",
        reconnect_delay: float = 0.5,
        initiate_avdtp: bool = False,
        enable_avrcp: bool | None = None,
        enable_hfp: bool | None = None,
        exit_on_disconnect: bool = False,
        jitter_buf_ms: float = 180.0,
        jitter_target_ms: float = 90.0,
        clock_drift_ppm: float = 0.0,
        periodic_delay_report_every: float = 0.0,
        avrcp_activity_every: float = 0.0,
    ) -> BumbleProcess:
        report_path = self._report_file(f"ax210_{tag}")
        cmd = [
            self.python_exe,
            str(A2DP_SINK_SCRIPT),
            "--transport",
            self.args.ax210_transport,
            "--profile",
            profile,
            "--codecs",
            codecs,
            "--ldac-rate",
            ldac_rate,
            "--duration",
            str(duration),
            "--timeout",
            str(timeout),
            "--report",
            str(report_path),
        ]
        if media_mtu > 0:
            cmd.extend(["--media-mtu", str(media_mtu)])
        if send_delay_report:
            cmd.append("--send-delay-report")
        if sink_suspend_resume > 0:
            cmd.extend(["--sink-suspend-resume", str(sink_suspend_resume)])
        if sink_abort_after > 0:
            cmd.extend(["--sink-abort-after", str(sink_abort_after)])
        if abrupt_disconnect_after > 0:
            cmd.extend(["--abrupt-disconnect-after", str(abrupt_disconnect_after)])
        if rx_jitter_ms > 0:
            cmd.extend(["--rx-jitter-ms", str(rx_jitter_ms), "--rx-jitter-every", str(rx_jitter_every)])
        if reconnect_to:
            cmd.extend(["--reconnect-to", reconnect_to, "--reconnect-delay", str(reconnect_delay)])
        if initiate_avdtp:
            cmd.append("--initiate-avdtp")
        if enable_avrcp is True:
            cmd.append("--enable-avrcp")
        elif enable_avrcp is False:
            cmd.append("--no-avrcp")
        if enable_hfp is True:
            cmd.append("--enable-hfp")
        elif enable_hfp is False:
            cmd.append("--no-hfp")
        if exit_on_disconnect:
            cmd.append("--exit-on-disconnect")
        if jitter_buf_ms != 180.0:
            cmd.extend(["--jitter-buf-ms", str(jitter_buf_ms)])
        if jitter_target_ms != 90.0:
            cmd.extend(["--jitter-target-ms", str(jitter_target_ms)])
        if clock_drift_ppm != 0.0:
            cmd.extend(["--clock-drift-ppm", str(clock_drift_ppm)])
        if periodic_delay_report_every > 0:
            cmd.extend(["--periodic-delay-report-every", str(periodic_delay_report_every)])
        if avrcp_activity_every > 0:
            cmd.extend(["--avrcp-activity-every", str(avrcp_activity_every)])
        proc = BumbleProcess(cmd, report_path, f"AX210({codecs})")
        proc.start(ready_timeout=self.args.ready_timeout)
        return proc

    def _start_ub500(
        self,
        rate: float,
        duration: float,
        timeout: float,
        tag: str,
        reconnect_to: str = "",
        reconnect_delay: float = 0.5,
        start_in_31: bool = False,
        abrupt_disconnect_after: float = 0.0,
        toggle_mute_after: float = 0.0,
        exit_on_disconnect: bool = False,
    ) -> BumbleProcess:
        report_path = self._report_file(f"ub500_{tag}")
        cmd = [
            self.python_exe,
            str(DUALSENSE_SCRIPT),
            "--transport",
            self.args.ub500_transport,
            "--rate",
            str(rate),
            "--duration",
            str(duration),
            "--timeout",
            str(timeout),
            "--report",
            str(report_path),
        ]
        if reconnect_to:
            cmd.extend(["--reconnect-to", reconnect_to, "--reconnect-delay", str(reconnect_delay)])
        if start_in_31:
            cmd.append("--start-in-31")
        if abrupt_disconnect_after > 0:
            cmd.extend(["--abrupt-disconnect-after", str(abrupt_disconnect_after)])
        if toggle_mute_after > 0:
            cmd.extend(["--toggle-mute-after", str(toggle_mute_after)])
        if exit_on_disconnect:
            cmd.append("--exit-on-disconnect")
        proc = BumbleProcess(cmd, report_path, f"UB500({rate}Hz)")
        proc.start(ready_timeout=self.args.ready_timeout)
        return proc

    def _ensure_clean_idle(self, addrs: list[str] | None = None) -> None:
        if addrs:
            disconnect_targets(self.args.device, addrs, wait_s=5.0)
        else:
            try:
                with HidPort(self.args.device) as port:
                    st = radio_state(port)
            except Exception:
                return
            targets = []
            if st.get("audio_target") and st["audio_target"] != "00:00:00:00:00:00":
                targets.append(st["audio_target"])
            if targets:
                disconnect_targets(self.args.device, targets, wait_s=5.0)

    def _set_dualsense_poll_rate(self, rate_name: str) -> None:
        wait_for_radio_condition(
            self.args.device,
            lambda s: bool(s.get("ready")),
            timeout=15.0,
            desc="M62 ready before poll rate check",
        )
        with HidPort(self.args.device) as port:
            prof = read_profile_state(port, sequence=90)
            if prof["active_name"] == "dualsense" and prof.get("ds_poll_rate_name") == rate_name:
                return
            set_profile(
                port,
                PROFILE_IDS["dualsense"],
                CODEC_IDS["auto"],
                persist=False,
                ds_poll_rate=DS_POLL_IDS[rate_name],
                sequence=91,
            )
        time.sleep(5.0)
        wait_for_radio_condition(
            self.args.device,
            lambda s: bool(s.get("ready")),
            timeout=20.0,
            desc=f"M62 ready after poll rate {rate_name}",
        )

    def _wait_with_proc_logs(
        self,
        predicate: Callable[[dict[str, Any]], bool],
        timeout: float,
        desc: str,
        procs: list[BumbleProcess],
    ) -> dict[str, Any]:
        try:
            return wait_for_radio_condition(self.args.device, predicate, timeout=timeout, desc=desc)
        except TimeoutError as exc:
            tails = "\n".join(f"[{p.label} tail]\n{p.tail_logs(10)}" for p in procs)
            raise TimeoutError(f"{exc}\n{tails}") from exc

    def _pair_audio_and_wait(self, ax210: BumbleProcess) -> None:
        addr = ax210.bd_addr or ""
        send_bt_command(self.args.device, CMD_PAIR_AUDIO, addr, seq=120)
        deadline = time.monotonic() + self.args.connect_timeout
        last_retry = time.monotonic()
        while time.monotonic() < deadline:
            try:
                with HidPort(self.args.device) as port:
                    st = radio_state(port)
                if st.get("audio_authenticated") and st.get("audio_connected"):
                    return
                if st.get("audio_state") == 6 and (time.monotonic() - last_retry) >= 1.5:
                    send_bt_command(self.args.device, CMD_PAIR_AUDIO, addr, seq=125)
                    last_retry = time.monotonic()
            except (OSError, ValueError):
                pass
            time.sleep(0.5)
        raise TimeoutError(
            f"Timed out waiting for AX210 audio_authenticated\n[AX210 tail]\n{ax210.tail_logs(10)}"
        )

    def _run_audio_once(self, codecs: str, ldac_rate: str, audio_secs: float, tag: str) -> tuple[list[str], dict[str, Any]]:
        ax210 = self._start_ax210(codecs=codecs, ldac_rate=ldac_rate, duration=audio_secs + 3.0, timeout=audio_secs + 40.0, tag=tag)
        failures: list[str] = []
        metrics: dict[str, Any] = {"bd_addr": ax210.bd_addr, "codecs": codecs, "ldac_rate": ldac_rate}
        try:
            self._pair_audio_and_wait(ax210)
            before = read_radio_state_retry(self.args.device)
            expected_bytes = play_tone_on_dongle(audio_secs)
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, expected_bytes, ax_report, self.thresholds))
            metrics.update({"deltas": deltas, "expected_pcm_bytes": expected_bytes, "ax210": ax_report})
        finally:
            ax210.stop()
        return failures, metrics

    def scenario_rel_audio_cycle(self) -> tuple[list[str], dict[str, Any]]:
        cycles = self.args.cycles
        failures: list[str] = []
        cycle_details: list[dict[str, Any]] = []
        for idx in range(1, cycles + 1):
            print(f"[STRESS] rel_audio_cycle {idx}/{cycles} (LDAC 44.1k)...", flush=True)
            f, m = self._run_audio_once("ldac", "44100", audio_secs=3.0, tag=f"cyc{idx}")
            cycle_details.append({"cycle": idx, "passed": not f, "failures": f, **m})
            if f:
                failures.extend([f"cycle {idx}: {item}" for item in f])
            time.sleep(1.0)
        return failures, {"cycles": cycle_details}

    def scenario_rel_controller_cycle(self) -> tuple[list[str], dict[str, Any]]:
        cycles = self.args.cycles
        self._set_dualsense_poll_rate("250hz")
        failures: list[str] = []
        cycle_details: list[dict[str, Any]] = []
        for idx in range(1, cycles + 1):
            print(f"[STRESS] rel_controller_cycle {idx}/{cycles} (250 Hz)...", flush=True)
            ub500 = self._start_ub500(rate=250.0, duration=4.0, timeout=35.0, tag=f"cyc{idx}")
            try:
                send_bt_command(self.args.device, CMD_PAIR_CONTROLLER, ub500.bd_addr or "")
                self._wait_with_proc_logs(
                    lambda s: int(s.get("controllers", 0)) >= 1,
                    timeout=self.args.connect_timeout,
                    desc="UB500 controller connected",
                    procs=[ub500],
                )
                ub_report = ub500.wait_and_read_report(timeout=20.0)
                disconnect_targets(self.args.device, [ub500.bd_addr or ""])
                f = evaluate_controller_metrics(ub_report, target_hz=250.0, thresholds=self.thresholds)
                cycle_details.append({"cycle": idx, "passed": not f, "failures": f, "ub500": ub_report})
                if f:
                    failures.extend([f"cycle {idx}: {item}" for item in f])
            finally:
                ub500.stop()
            time.sleep(1.0)
        return failures, {"cycles": cycle_details}

    def scenario_rel_codec_switch(self) -> tuple[list[str], dict[str, Any]]:
        failures: list[str] = []
        runs: list[dict[str, Any]] = []
        for codec, ldac_rate in (("aac", "all"), ("ldac", "44100")):
            print(f"[STRESS] rel_codec_switch testing {codec} (ldac_rate={ldac_rate})...", flush=True)
            f, m = self._run_audio_once(codec, ldac_rate, audio_secs=5.0, tag=f"codec_{codec}")
            runs.append({"codec": codec, "passed": not f, "failures": f, **m})
            if f:
                failures.extend([f"{codec}: {item}" for item in f])
            time.sleep(1.0)
        return failures, {"runs": runs}

    def scenario_rel_coex_drop_recover(self) -> tuple[list[str], dict[str, Any]]:
        self._set_dualsense_poll_rate("250hz")
        failures: list[str] = []
        ax210 = self._start_ax210("ldac", "44100", duration=12.0, timeout=60.0, tag="drop_rec")
        ub500 = self._start_ub500(rate=250.0, duration=4.0, timeout=45.0, tag="drop_rec")
        try:
            self._pair_audio_and_wait(ax210)
            send_bt_command(self.args.device, CMD_PAIR_CONTROLLER, ub500.bd_addr or "", seq=122)
            self._wait_with_proc_logs(
                lambda s: int(s.get("controllers", 0)) >= 1,
                timeout=self.args.connect_timeout,
                desc="both AX210 and UB500 connected",
                procs=[ax210, ub500],
            )
            time.sleep(2.0)  # Let Windows USB audio re-enumeration settle
            before = read_radio_state_retry(self.args.device)
            expected_1 = play_tone_on_dongle(4.0)
            # Drop controller mid-session while audio stays connected
            print("[STRESS] Dropping UB500 controller while audio stays active...", flush=True)
            ub_report = ub500.wait_and_read_report(timeout=15.0)
            send_bt_command(self.args.device, CMD_DISCONNECT, ub500.bd_addr or "", seq=123)
            wait_for_radio_condition(
                self.args.device,
                lambda s: int(s.get("controllers", 0)) == 0 and bool(s.get("audio_connected")),
                timeout=10.0,
                desc="controller disconnected while audio remains connected",
            )
            time.sleep(2.0)  # Let Windows USB audio re-enumeration settle
            expected_2 = play_tone_on_dongle(3.0)
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or "", ub500.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, expected_1 + expected_2, ax_report, self.thresholds))
            failures.extend(evaluate_controller_metrics(ub_report, 250.0, self.thresholds))
            return failures, {"deltas": deltas, "ax210": ax_report, "ub500": ub_report}
        finally:
            ax210.stop()
            ub500.stop()

    def _run_coex_window(self, poll_name: str, rate_hz: float, duration_s: float, tag: str) -> tuple[list[str], dict[str, Any]]:
        self._set_dualsense_poll_rate(poll_name)
        ax210 = self._start_ax210("ldac", "44100", duration=duration_s + 10.0, timeout=duration_s + 90.0, tag=tag)
        ub500 = self._start_ub500(rate=rate_hz, duration=duration_s + 10.0, timeout=duration_s + 90.0, tag=tag)
        failures: list[str] = []
        soak_samples: list[dict[str, Any]] = []
        try:
            self._pair_audio_and_wait(ax210)
            send_bt_command(self.args.device, CMD_PAIR_CONTROLLER, ub500.bd_addr or "", seq=131)
            self._wait_with_proc_logs(
                lambda s: bool(s.get("audio_authenticated")) and int(s.get("controllers", 0)) >= 1,
                timeout=self.args.connect_timeout,
                desc=f"coex connected ({poll_name})",
                procs=[ax210, ub500],
            )
            time.sleep(2.0)  # Let Windows USB audio re-enumeration settle
            before = read_radio_state_retry(self.args.device)
            with HidPort(self.args.device) as port:
                ds_before = read_dualsense_metrics(port, slot=0, sequence=132)

            def _on_soak_progress(elapsed_s: float, _pcm_bytes: int) -> None:
                try:
                    with HidPort(self.args.device) as port:
                        st = radio_state(port)
                    d = compute_radio_deltas(before, st)
                    snap = {
                        "elapsed_s": round(elapsed_s, 1),
                        **d,
                        "controllers": st.get("controllers", 0),
                        "streaming": bool(st.get("streaming")),
                    }
                    soak_samples.append(snap)
                    print(
                        f"[SOAK] t={elapsed_s:.0f}/{duration_s:.0f}s "
                        f"usb={d['usb_bytes']} bt={d['bluetooth_bytes']} "
                        f"ovf={d['overflows']} udf={d['underflows']} err={d['audio_errors']} "
                        f"ctrl={snap['controllers']} stream={snap['streaming']}",
                        flush=True,
                    )
                except Exception as exc:
                    print(f"[SOAK] t={elapsed_s:.0f}s telemetry poll warning: {exc}", flush=True)

            progress_cb = _on_soak_progress if duration_s >= 60.0 else None
            expected_bytes = play_tone_on_dongle(duration_s, on_progress=progress_cb, progress_interval=60.0)
            after = read_radio_state_retry(self.args.device)
            with HidPort(self.args.device) as port:
                ds_after = read_dualsense_metrics(port, slot=0, sequence=133)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or "", ub500.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            ub_report = ub500.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, expected_bytes, ax_report, self.thresholds))
            failures.extend(evaluate_controller_metrics(ub_report, rate_hz, self.thresholds))
            metrics: dict[str, Any] = {
                "poll_rate": poll_name,
                "deltas": deltas,
                "expected_pcm_bytes": expected_bytes,
                "ax210": ax_report,
                "ub500": ub_report,
                "ds_metrics_before": ds_before,
                "ds_metrics_after": ds_after,
            }
            if soak_samples:
                metrics["soak_samples"] = soak_samples
            return failures, metrics
        finally:
            ax210.stop()
            ub500.stop()

    def scenario_stress_coex_soak(self) -> tuple[list[str], dict[str, Any]]:
        rate_map = {"250hz": 250.0, "500hz": 500.0, "750hz": 750.0}
        poll_name = self.args.soak_poll_rate
        rate_hz = rate_map[poll_name]
        print(f"[STRESS] stress_coex_soak ({self.args.soak_duration}s @ {rate_hz:.0f} Hz + LDAC 44.1k)...", flush=True)
        return self._run_coex_window(poll_name, rate_hz, float(self.args.soak_duration), tag="soak")

    def scenario_stress_poll_sweep(self) -> tuple[list[str], dict[str, Any]]:
        failures: list[str] = []
        steps: list[dict[str, Any]] = []
        for poll_name, rate_hz in (("250hz", 250.0), ("500hz", 500.0), ("750hz", 750.0)):
            print(f"[STRESS] stress_poll_sweep step {poll_name} ({self.args.step_duration}s)...", flush=True)
            f, m = self._run_coex_window(poll_name, rate_hz, float(self.args.step_duration), tag=f"sweep_{poll_name}")
            steps.append({"poll_rate": poll_name, "passed": not f, "failures": f, **m})
            if f:
                failures.extend([f"{poll_name}: {item}" for item in f])
            time.sleep(1.5)
        return failures, {"steps": steps}

    def scenario_stress_coex_750hz_burst(self) -> tuple[list[str], dict[str, Any]]:
        print(f"[STRESS] stress_coex_750hz_burst ({self.args.step_duration}s @ 750 Hz + LDAC 44.1k)...", flush=True)
        return self._run_coex_window("750hz", 750.0, float(self.args.step_duration), tag="burst750")

    def scenario_edge_ldac_48k_96k(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_ldac_48k_96k (48k -> 96k -> 44.1k -> 48k on Theatre U-like sink)...", flush=True)
        set_live_codec(self.args.device, "auto", seq=140)
        ax210 = self._start_ax210("ldac,aac,sbc", "all", duration=20.0, timeout=75.0, tag="edge_48_96")
        failures: list[str] = []
        steps: list[dict[str, Any]] = []
        try:
            self._pair_audio_and_wait(ax210)
            before = read_radio_state_retry(self.args.device)
            expected_total = 0
            for rate in (48000, 96000, 44100, 48000):
                b0 = read_radio_state_retry(self.args.device)
                _ = play_tone_on_dongle(4.0, rate=rate)
                exp = int(round(4.0 * 44100)) * 4
                b1 = read_radio_state_retry(self.args.device)
                d = compute_radio_deltas(b0, b1)
                expected_total += exp
                steps.append({"rate": rate, "expected_pcm_bytes": exp, "deltas": d})
                if d["overflows"] > 0:
                    failures.append(f"rate={rate}: overflows={d['overflows']}")
                if d["underflows"] > 0:
                    failures.append(f"rate={rate}: underflows={d['underflows']}")
                if d["audio_errors"] > 0:
                    failures.append(f"rate={rate}: audio_errors={d['audio_errors']}")
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, expected_total, ax_report, self.thresholds))
            return failures, {"deltas": deltas, "steps": steps, "ax210": ax_report}
        finally:
            ax210.stop()

    def scenario_edge_small_mtu_672(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_small_mtu_672 (media_mtu=672, 48kHz)...", flush=True)
        set_live_codec(self.args.device, "auto", seq=142)
        ax210 = self._start_ax210(
            "ldac,aac,sbc", "all", duration=8.0, timeout=45.0, tag="edge_mtu672", media_mtu=672
        )
        failures: list[str] = []
        try:
            self._pair_audio_and_wait(ax210)
            before = read_radio_state_retry(self.args.device)
            _ = play_tone_on_dongle(5.0, rate=48000)
            expected_bytes = int(round(5.0 * 44100)) * 4
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, expected_bytes, ax_report, self.thresholds))
            return failures, {"deltas": deltas, "expected_pcm_bytes": expected_bytes, "ax210": ax_report}
        finally:
            ax210.stop()

    def scenario_edge_live_codec_reconfig(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_live_codec_reconfig (ldac -> aac -> sbc -> ldac mid-session)...", flush=True)
        set_live_codec(self.args.device, "ldac", seq=144)
        ax210 = self._start_ax210("ldac,aac,sbc", "all", duration=20.0, timeout=75.0, tag="edge_reconf")
        failures: list[str] = []
        steps: list[dict[str, Any]] = []
        try:
            self._pair_audio_and_wait(ax210)
            before = read_radio_state_retry(self.args.device)
            expected_total = 0
            for idx, codec_name in enumerate(("ldac", "aac", "sbc", "ldac")):
                if idx > 0:
                    set_live_codec(self.args.device, codec_name, seq=146 + idx * 2)
                    time.sleep(1.5)
                    self._wait_with_proc_logs(
                        lambda s: bool(s.get("audio_connected")) and bool(s.get("audio_authenticated")),
                        timeout=15.0,
                        desc=f"audio ready after live switch to {codec_name}",
                        procs=[ax210],
                    )
                b0 = read_radio_state_retry(self.args.device)
                _ = play_tone_on_dongle(3.0, rate=48000)
                exp = int(round(3.0 * 44100)) * 4
                b1 = read_radio_state_retry(self.args.device)
                d = compute_radio_deltas(b0, b1)
                expected_total += exp
                steps.append({"codec": codec_name, "expected_pcm_bytes": exp, "deltas": d})
                if d["overflows"] > 0:
                    failures.append(f"codec={codec_name}: overflows={d['overflows']}")
                if d["underflows"] > 0:
                    failures.append(f"codec={codec_name}: underflows={d['underflows']}")
                if d["audio_errors"] > 0:
                    failures.append(f"codec={codec_name}: audio_errors={d['audio_errors']}")
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, expected_total, ax_report, self.thresholds))
            return failures, {"deltas": deltas, "steps": steps, "ax210": ax_report}
        finally:
            set_live_codec(self.args.device, "auto", seq=158)
            ax210.stop()

    def scenario_edge_usb_burst_pause_resume(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_usb_burst_pause_resume (rapid short bursts + 44.1k/48k transitions)...", flush=True)
        set_live_codec(self.args.device, "auto", seq=160)
        ax210 = self._start_ax210("ldac,aac,sbc", "all", duration=16.0, timeout=65.0, tag="edge_burst")
        failures: list[str] = []
        bursts: list[dict[str, Any]] = []
        try:
            self._pair_audio_and_wait(ax210)
            before = read_radio_state_retry(self.args.device)
            expected_total = 0
            plan = ((0.5, 48000, 0.2), (1.0, 48000, 0.5), (0.6, 44100, 0.2), (2.0, 48000, 0.3), (1.5, 48000, 0.0))
            for secs, rate, pause_s in plan:
                _ = play_tone_on_dongle(secs, rate=rate)
                exp = int(round(secs * 44100)) * 4
                expected_total += exp
                bursts.append({"seconds": secs, "rate": rate, "bytes": exp})
                if pause_s > 0:
                    time.sleep(pause_s)
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            failures.extend(
                evaluate_audio_metrics(
                    deltas,
                    expected_total,
                    ax_report,
                    ScenarioThresholds(min_usb_audio_ratio=0.90, min_bt_audio_ratio=0.80, max_sink_underruns=10),
                )
            )
            return failures, {"deltas": deltas, "bursts": bursts, "ax210": ax_report}
        finally:
            ax210.stop()

    def scenario_edge_sink_suspend_delay_report(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_sink_suspend_delay_report (DelayReport + sink SUSPEND/START)...", flush=True)
        set_live_codec(self.args.device, "auto", seq=162)
        ax210 = self._start_ax210(
            "ldac,aac,sbc",
            "all",
            duration=11.0,
            timeout=55.0,
            tag="edge_susp_dr",
            send_delay_report=True,
            sink_suspend_resume=2.5,
        )
        failures: list[str] = []
        try:
            self._pair_audio_and_wait(ax210)
            before = read_radio_state_retry(self.args.device)
            _ = play_tone_on_dongle(8.0, rate=48000)
            expected_bytes = int(round(8.0 * 44100)) * 4
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            # During a 1s sink-initiated SUSPEND, USB still streams ~1s of PCM that cannot go over BT.
            failures.extend(
                evaluate_audio_metrics(
                    deltas,
                    expected_bytes,
                    ax_report,
                    ScenarioThresholds(min_usb_audio_ratio=0.90, min_bt_audio_ratio=0.60),
                )
            )
            return failures, {"deltas": deltas, "expected_pcm_bytes": expected_bytes, "ax210": ax_report}
        finally:
            ax210.stop()

    def scenario_edge_abrupt_drop_mid_stream(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_abrupt_drop_mid_stream (abrupt ACL drop under 500Hz coex + reconnect)...", flush=True)
        self._set_dualsense_poll_rate("500hz")
        set_live_codec(self.args.device, "auto", seq=164)
        ax210 = self._start_ax210(
            "ldac,aac,sbc",
            "all",
            duration=10.0,
            timeout=45.0,
            tag="edge_drop1",
            abrupt_disconnect_after=3.0,
        )
        ub500 = self._start_ub500(rate=500.0, duration=14.0, timeout=60.0, tag="edge_drop")
        failures: list[str] = []
        ax210_rec: BumbleProcess | None = None
        try:
            self._pair_audio_and_wait(ax210)
            send_bt_command(self.args.device, CMD_PAIR_CONTROLLER, ub500.bd_addr or "", seq=166)
            self._wait_with_proc_logs(
                lambda s: bool(s.get("audio_authenticated")) and int(s.get("controllers", 0)) >= 1,
                timeout=self.args.connect_timeout,
                desc="coex connected before abrupt drop",
                procs=[ax210, ub500],
            )
            before_drop = read_radio_state_retry(self.args.device)
            _ = play_tone_on_dongle(5.0, rate=48000)
            ax_report_1 = ax210.wait_and_read_report(timeout=15.0)
            after_drop = read_radio_state_retry(self.args.device)
            drop_deltas = compute_radio_deltas(before_drop, after_drop)
            if drop_deltas["overflows"] > 0:
                failures.append(f"during drop: overflows={drop_deltas['overflows']}")
            if drop_deltas["underflows"] > 0:
                failures.append(f"during drop: underflows={drop_deltas['underflows']}")

            # Verify dongle is alive and can reconnect cleanly to AX210
            ax210_rec = self._start_ax210("ldac,aac,sbc", "all", duration=8.0, timeout=45.0, tag="edge_drop2")
            self._pair_audio_and_wait(ax210_rec)
            before_rec = read_radio_state_retry(self.args.device)
            _ = play_tone_on_dongle(4.0, rate=48000)
            exp_rec = int(round(4.0 * 44100)) * 4
            after_rec = read_radio_state_retry(self.args.device)
            rec_deltas = compute_radio_deltas(before_rec, after_rec)
            disconnect_targets(self.args.device, [ax210_rec.bd_addr or "", ub500.bd_addr or ""])
            ax_report_2 = ax210_rec.wait_and_read_report(timeout=20.0)
            ub_report = ub500.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(rec_deltas, exp_rec, ax_report_2, self.thresholds))
            failures.extend(evaluate_controller_metrics(ub_report, 500.0, self.thresholds))
            return failures, {
                "drop_deltas": drop_deltas,
                "rec_deltas": rec_deltas,
                "ax210_drop": ax_report_1,
                "ax210_recover": ax_report_2,
                "ub500": ub_report,
            }
        finally:
            ax210.stop()
            if ax210_rec is not None:
                ax210_rec.stop()
            ub500.stop()

    def scenario_edge_coex_48k_midstream_ctrl_toggle(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_coex_48k_midstream_ctrl_toggle (connect/disconnect 500Hz controller mid-stream)...", flush=True)
        self._set_dualsense_poll_rate("500hz")
        set_live_codec(self.args.device, "auto", seq=170)
        ax210 = self._start_ax210("ldac,aac,sbc", "all", duration=22.0, timeout=90.0, tag="edge_toggle")
        ub500 = self._start_ub500(rate=500.0, duration=10.0, timeout=75.0, tag="edge_toggle")
        failures: list[str] = []
        try:
            self._pair_audio_and_wait(ax210)
            before = read_radio_state_retry(self.args.device)
            _ = play_tone_on_dongle(3.0, rate=48000)
            exp1 = int(round(3.0 * 44100)) * 4

            # Connect controller mid-session (triggers USB re-enum + coex)
            send_bt_command(self.args.device, CMD_PAIR_CONTROLLER, ub500.bd_addr or "", seq=172)
            self._wait_with_proc_logs(
                lambda s: int(s.get("controllers", 0)) >= 1,
                timeout=self.args.connect_timeout,
                desc="UB500 connected mid-stream",
                procs=[ax210, ub500],
            )
            time.sleep(2.0)  # Let USB re-enumeration settle on Windows
            _ = play_tone_on_dongle(4.0, rate=48000)
            exp2 = int(round(4.0 * 44100)) * 4

            # Disconnect controller mid-session (triggers USB re-enum back)
            ub_report = ub500.wait_and_read_report(timeout=20.0)
            send_bt_command(self.args.device, CMD_DISCONNECT, ub500.bd_addr or "", seq=174)
            wait_for_radio_condition(
                self.args.device,
                lambda s: int(s.get("controllers", 0)) == 0 and bool(s.get("audio_connected")),
                timeout=10.0,
                desc="controller disconnected mid-stream",
            )
            time.sleep(2.0)  # Let USB re-enumeration settle on Windows
            _ = play_tone_on_dongle(3.0, rate=48000)
            exp3 = int(round(3.0 * 44100)) * 4

            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or "", ub500.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            failures.extend(
                evaluate_audio_metrics(
                    deltas,
                    exp1 + exp2 + exp3,
                    ax_report,
                    ScenarioThresholds(min_usb_audio_ratio=0.90, min_bt_audio_ratio=0.80),
                )
            )
            failures.extend(evaluate_controller_metrics(ub_report, 500.0, self.thresholds))
            return failures, {"deltas": deltas, "ax210": ax_report, "ub500": ub_report}
        finally:
            ax210.stop()
            ub500.stop()

    def scenario_edge_ytmusic_long_ldac_soak(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_ytmusic_long_ldac_soak (20s broadband music + DelayReport + WebHID poll)...", flush=True)
        set_live_codec(self.args.device, "auto", seq=180)
        ax210 = self._start_ax210(
            "ldac,aac,sbc", "all", duration=24.0, timeout=75.0, tag="yt_soak", send_delay_report=True
        )
        failures: list[str] = []
        samples: list[dict[str, Any]] = []
        try:
            self._pair_audio_and_wait(ax210)
            before = read_radio_state_retry(self.args.device)

            def _on_poll(elapsed_s: float, _pcm_bytes: int) -> None:
                try:
                    with HidPort(self.args.device) as port:
                        st = radio_state(port)
                        metrics = read_audio_metrics(port)
                    d = compute_radio_deltas(before, st)
                    samples.append({"elapsed_s": round(elapsed_s, 1), **d, "peak_l": metrics.get("peak_l", metrics.get("peak_left", 0))})
                except Exception as exc:
                    failures.append(f"WebHID poll error at t={elapsed_s:.1f}s: {exc}")

            _ = play_music_on_dongle(20.0, on_progress=_on_poll, progress_interval=1.0, rate=48000)
            expected_bytes = int(round(20.0 * 44100)) * 4
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, expected_bytes, ax_report, self.thresholds))
            return failures, {"deltas": deltas, "expected_pcm_bytes": expected_bytes, "samples": samples, "ax210": ax_report}
        finally:
            ax210.stop()

    def scenario_edge_ytmusic_track_skip_cycles(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_ytmusic_track_skip_cycles (3 x 7s broadband tracks w/ 0.5s pauses)...", flush=True)
        set_live_codec(self.args.device, "auto", seq=182)
        ax210 = self._start_ax210(
            "ldac,aac,sbc", "all", duration=26.0, timeout=80.0, tag="yt_skip", send_delay_report=True
        )
        failures: list[str] = []
        tracks: list[dict[str, Any]] = []
        try:
            self._pair_audio_and_wait(ax210)
            before = read_radio_state_retry(self.args.device)
            expected_total = 0
            for idx in range(1, 4):
                b0 = read_radio_state_retry(self.args.device)
                _ = play_music_on_dongle(7.0, rate=48000)
                exp = int(round(7.0 * 44100)) * 4
                b1 = read_radio_state_retry(self.args.device)
                d = compute_radio_deltas(b0, b1)
                expected_total += exp
                tracks.append({"track": idx, "deltas": d})
                if d["overflows"] > 0:
                    failures.append(f"track {idx}: overflows={d['overflows']}")
                if d["underflows"] > 0:
                    failures.append(f"track {idx}: underflows={d['underflows']}")
                if d["audio_errors"] > 0:
                    failures.append(f"track {idx}: audio_errors={d['audio_errors']}")
                if idx < 3:
                    time.sleep(0.5)
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, expected_total, ax_report, self.thresholds))
            return failures, {"deltas": deltas, "tracks": tracks, "ax210": ax_report}
        finally:
            ax210.stop()

    def scenario_edge_ytmusic_rf_jitter_backpressure(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_ytmusic_rf_jitter_backpressure (15s broadband music + 40ms RF jitter/3s)...", flush=True)
        set_live_codec(self.args.device, "auto", seq=184)
        ax210 = self._start_ax210(
            "ldac,aac,sbc",
            "all",
            duration=18.0,
            timeout=65.0,
            tag="yt_jitter",
            send_delay_report=True,
            rx_jitter_ms=40.0,
            rx_jitter_every=3.0,
        )
        failures: list[str] = []
        try:
            self._pair_audio_and_wait(ax210)
            before = read_radio_state_retry(self.args.device)
            _ = play_music_on_dongle(15.0, rate=48000)
            expected_bytes = int(round(15.0 * 44100)) * 4
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, expected_bytes, ax_report, self.thresholds))
            return failures, {"deltas": deltas, "expected_pcm_bytes": expected_bytes, "ax210": ax_report}
        finally:
            ax210.stop()

    def scenario_edge_tx_queue_stall_drop(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_tx_queue_stall_drop (200ms RF stall + abrupt ACL drop + 500Hz coex recovery)...", flush=True)
        self._set_dualsense_poll_rate("500hz")
        set_live_codec(self.args.device, "auto", seq=186)
        ax210 = self._start_ax210(
            "ldac,aac,sbc",
            "all",
            duration=12.0,
            timeout=60.0,
            tag="tx_stall1",
            abrupt_disconnect_after=4.0,
            rx_jitter_ms=200.0,
            rx_jitter_every=0.6,
        )
        ub500 = self._start_ub500(rate=500.0, duration=30.0, timeout=110.0, tag="tx_stall")
        failures: list[str] = []
        ax210_rec: BumbleProcess | None = None
        try:
            self._pair_audio_and_wait(ax210)
            send_bt_command(self.args.device, CMD_PAIR_CONTROLLER, ub500.bd_addr or "", seq=187)
            self._wait_with_proc_logs(
                lambda s: bool(s.get("audio_authenticated")) and int(s.get("controllers", 0)) >= 1,
                timeout=self.args.connect_timeout,
                desc="coex connected before tx_queue stall",
                procs=[ax210, ub500],
            )
            time.sleep(2.5)
            _ = play_music_on_dongle(6.0, rate=48000)
            ax_report_1 = ax210.wait_and_read_report(timeout=20.0)

            # Verify USB HID management is immediately responsive (no AB-BA deadlock).
            st_after_kill = read_radio_state_retry(self.args.device)
            with HidPort(self.args.device) as port:
                _ = read_profile_state(port, sequence=188)

            ax210_rec = self._start_ax210("ldac,aac,sbc", "all", duration=10.0, timeout=50.0, tag="tx_stall2")
            self._pair_audio_and_wait(ax210_rec)
            before_rec = read_radio_state_retry(self.args.device)
            _ = play_tone_on_dongle(5.0, rate=48000)
            exp_rec = int(round(5.0 * 44100)) * 4
            after_rec = read_radio_state_retry(self.args.device)
            rec_deltas = compute_radio_deltas(before_rec, after_rec)
            disconnect_targets(self.args.device, [ax210_rec.bd_addr or "", ub500.bd_addr or ""])
            ax_report_2 = ax210_rec.wait_and_read_report(timeout=20.0)
            ub_report = ub500.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(rec_deltas, exp_rec, ax_report_2, self.thresholds))
            failures.extend(evaluate_controller_metrics(ub_report, 500.0, self.thresholds))
            return failures, {
                "state_after_kill": st_after_kill,
                "ax210_drop": ax_report_1,
                "rec_deltas": rec_deltas,
                "ax210_recover": ax_report_2,
                "ub500": ub_report,
            }
        finally:
            ax210.stop()
            if ax210_rec is not None:
                ax210_rec.stop()
            ub500.stop()

    def scenario_edge_idle_reconnect_leak(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_idle_reconnect_leak (45s powered-off peer reconnect cycles + recovery)...", flush=True)
        self._set_dualsense_poll_rate("500hz")
        set_live_codec(self.args.device, "auto", seq=190)
        ax210 = self._start_ax210(
            "ldac,aac,sbc",
            "all",
            duration=8.0,
            timeout=45.0,
            tag="idle_rec1",
            abrupt_disconnect_after=2.5,
        )
        ub500 = self._start_ub500(rate=500.0, duration=5.0, timeout=45.0, tag="idle_rec1")
        failures: list[str] = []
        ax210_rec: BumbleProcess | None = None
        ub500_rec: BumbleProcess | None = None
        try:
            self._pair_audio_and_wait(ax210)
            send_bt_command(self.args.device, CMD_PAIR_CONTROLLER, ub500.bd_addr or "", seq=191)
            self._wait_with_proc_logs(
                lambda s: bool(s.get("audio_authenticated")) and int(s.get("controllers", 0)) >= 1,
                timeout=self.args.connect_timeout,
                desc="initial save of AX210 + UB500",
                procs=[ax210, ub500],
            )
            time.sleep(2.5)
            # Trigger A2DP START so AX210 abrupt_disconnect_after fires, and wait for both peers to exit cleanly.
            _ = play_tone_on_dongle(4.0, rate=48000)
            _ = ax210.wait_and_read_report(timeout=20.0)
            _ = ub500.wait_and_read_report(timeout=20.0)
            wait_for_radio_condition(
                self.args.device,
                lambda s: not bool(s.get("audio_connected")) and int(s.get("controllers", 0)) == 0,
                timeout=20.0,
                desc="peers dropped before idle reconnect window",
            )
            uart_marker = self.uart.mark() if self.uart else 0
            for step in range(9):
                time.sleep(5.0)
                st = read_radio_state_retry(self.args.device)
                if not st.get("ready"):
                    failures.append(f"radio not ready during idle reconnect step {step}")
            idle_heap_samples: list[dict[str, int]] = []
            if self.uart is not None:
                idle_uart = self.uart.read_since(uart_marker)
                idle_heap_samples = parse_uart_heap_stats(idle_uart)
                failures.extend(evaluate_heap_stability(idle_heap_samples))

            ax210_rec = self._start_ax210("ldac,aac,sbc", "all", duration=10.0, timeout=45.0, tag="idle_rec2")
            ub500_rec = self._start_ub500(rate=500.0, duration=10.0, timeout=45.0, tag="idle_rec2")
            self._pair_audio_and_wait(ax210_rec)
            send_bt_command(self.args.device, CMD_PAIR_CONTROLLER, ub500_rec.bd_addr or "", seq=192)
            self._wait_with_proc_logs(
                lambda s: bool(s.get("audio_authenticated")) and int(s.get("controllers", 0)) >= 1,
                timeout=self.args.connect_timeout,
                desc="recovery after idle reconnect window",
                procs=[ax210_rec, ub500_rec],
            )
            time.sleep(2.5)
            before = read_radio_state_retry(self.args.device)
            _ = play_tone_on_dongle(5.0, rate=48000)
            exp = int(round(5.0 * 44100)) * 4
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210_rec.bd_addr or "", ub500_rec.bd_addr or ""])
            ax_report = ax210_rec.wait_and_read_report(timeout=20.0)
            ub_report = ub500_rec.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, exp, ax_report, self.thresholds))
            failures.extend(evaluate_controller_metrics(ub_report, 500.0, self.thresholds))
            return failures, {
                "idle_heap_samples": idle_heap_samples,
                "deltas": deltas,
                "ax210": ax_report,
                "ub500": ub_report,
            }
        finally:
            ax210.stop()
            ub500.stop()
            if ax210_rec is not None:
                ax210_rec.stop()
            if ub500_rec is not None:
                ub500_rec.stop()

    def scenario_edge_ds_device_initiated_reconnect(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_ds_device_initiated_reconnect (0x01->0x31, strict 0x08, 2x PS-button reconnect)...", flush=True)
        self._set_dualsense_poll_rate("250hz")
        failures: list[str] = []
        cycles: list[dict[str, Any]] = []
        ub_init = self._start_ub500(rate=250.0, duration=4.0, timeout=45.0, tag="ds_init", exit_on_disconnect=True)
        m62_addr = ""
        try:
            send_bt_command(self.args.device, CMD_PAIR_CONTROLLER, ub_init.bd_addr or "", seq=240)
            self._wait_with_proc_logs(
                lambda s: int(s.get("controllers", 0)) >= 1,
                timeout=self.args.connect_timeout,
                desc="initial UB500 pairing",
                procs=[ub_init],
            )
            init_report = ub_init.wait_and_read_report(timeout=20.0)
            disconnect_targets(self.args.device, [ub_init.bd_addr or ""])
            wait_for_radio_condition(
                self.args.device,
                lambda s: int(s.get("controllers", 0)) == 0,
                timeout=10.0,
                desc="UB500 disconnected before device-initiated reconnect",
            )
            failures.extend(
                evaluate_controller_metrics(
                    init_report, 250.0, self.thresholds, require_full_report_mode=True
                )
            )
            m62_addr = str((init_report or {}).get("peer_bd_addr", "")).strip()
            if not m62_addr:
                failures.append("UB500 initial report missing peer_bd_addr (M62 BD_ADDR)")
                return failures, {"init": init_report, "cycles": cycles}
        finally:
            ub_init.stop()

        for idx in range(1, 3):
            time.sleep(1.0)
            ub_rec = self._start_ub500(
                rate=250.0,
                duration=4.0,
                timeout=45.0,
                tag=f"ds_rec{idx}",
                reconnect_to=m62_addr,
                reconnect_delay=0.5,
                exit_on_disconnect=True,
            )
            try:
                self._wait_with_proc_logs(
                    lambda s: int(s.get("controllers", 0)) >= 1,
                    timeout=self.args.connect_timeout,
                    desc=f"UB500 device-initiated reconnect cycle {idx}",
                    procs=[ub_rec],
                )
                rec_report = ub_rec.wait_and_read_report(timeout=20.0)
                disconnect_targets(self.args.device, [ub_rec.bd_addr or ""])
                wait_for_radio_condition(
                    self.args.device,
                    lambda s: int(s.get("controllers", 0)) == 0,
                    timeout=10.0,
                    desc=f"UB500 disconnected after reconnect cycle {idx}",
                )
                f = evaluate_controller_metrics(
                    rec_report, 250.0, self.thresholds, require_full_report_mode=True
                )
                if not (rec_report or {}).get("reconnected_outgoing"):
                    f.append("UB500 did not complete outgoing reconnect")
                cycles.append({"cycle": idx, "passed": not f, "failures": f, "ub500": rec_report})
                failures.extend([f"reconnect cycle {idx}: {item}" for item in f])
            finally:
                ub_rec.stop()

        return failures, {"m62_addr": m62_addr, "init": init_report, "cycles": cycles}

    def scenario_edge_theatre_u_device_initiated_reconnect(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_theatre_u_device_initiated_reconnect (Theatre U AVRCP+HFP+DelayReport outgoing reconnect)...", flush=True)
        set_live_codec(self.args.device, "auto", seq=244)
        failures: list[str] = []
        ax_init = self._start_ax210(
            "ldac,aac,sbc", "all", duration=8.0, timeout=55.0, tag="tu_init", profile="theatre-u", exit_on_disconnect=True
        )
        m62_addr = ""
        init_report: dict[str, Any] | None = None
        try:
            self._pair_audio_and_wait(ax_init)
            self._wait_with_proc_logs(
                lambda s: int(s.get("audio_state", 0)) in (4, 5),
                timeout=self.args.connect_timeout,
                desc="Theatre U AVDTP open",
                procs=[ax_init],
            )
            before_init = read_radio_state_retry(self.args.device)
            _ = play_music_on_dongle(4.0, rate=48000)
            exp_init = int(round(4.0 * 44100)) * 4
            after_init = read_radio_state_retry(self.args.device)
            init_deltas = compute_radio_deltas(before_init, after_init)
            disconnect_targets(self.args.device, [ax_init.bd_addr or ""])
            init_report = ax_init.wait_and_read_report(timeout=20.0)
            wait_for_radio_condition(
                self.args.device,
                lambda s: not bool(s.get("audio_connected")),
                timeout=10.0,
                desc="AX210 disconnected before Theatre U outgoing reconnect",
            )
            failures.extend(evaluate_audio_metrics(init_deltas, exp_init, init_report, self.thresholds))
            m62_addr = str((init_report or {}).get("peer_bd_addr", "")).strip()
            if not m62_addr:
                failures.append("AX210 initial report missing peer_bd_addr (M62 BD_ADDR)")
                return failures, {"init": init_report, "init_deltas": init_deltas, "ax_init_tail": ax_init.tail_logs(25)}
        finally:
            ax_init.stop()

        time.sleep(1.0)
        ax_rec = self._start_ax210(
            "ldac,aac,sbc",
            "all",
            duration=10.0,
            timeout=55.0,
            tag="tu_rec",
            profile="theatre-u",
            reconnect_to=m62_addr,
            reconnect_delay=0.5,
            initiate_avdtp=True,
            exit_on_disconnect=True,
        )
        try:
            self._wait_with_proc_logs(
                lambda s: bool(s.get("audio_connected")) and bool(s.get("audio_authenticated")) and int(s.get("audio_state", 0)) in (4, 5),
                timeout=self.args.connect_timeout,
                desc="Theatre U outgoing reconnect AVDTP open",
                procs=[ax_rec],
            )
            before_rec = read_radio_state_retry(self.args.device)
            _ = play_music_on_dongle(6.0, rate=48000)
            exp_rec = int(round(6.0 * 44100)) * 4
            after_rec = read_radio_state_retry(self.args.device)
            rec_deltas = compute_radio_deltas(before_rec, after_rec)
            disconnect_targets(self.args.device, [ax_rec.bd_addr or ""])
            rec_report = ax_rec.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(rec_deltas, exp_rec, rec_report, self.thresholds))
            return failures, {
                "m62_addr": m62_addr,
                "init_deltas": init_deltas,
                "init": init_report,
                "rec_deltas": rec_deltas,
                "reconnect": rec_report,
            }
        finally:
            ax_rec.stop()

    def scenario_edge_real_devices_coex_reconnect_race(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_real_devices_coex_reconnect_race (simultaneous Theatre U + DualSense 500Hz outgoing reconnect)...", flush=True)
        self._set_dualsense_poll_rate("500hz")
        set_live_codec(self.args.device, "auto", seq=248)
        failures: list[str] = []
        ax_init = self._start_ax210(
            "ldac,aac,sbc", "all", duration=8.0, timeout=60.0, tag="race_tu_init", profile="theatre-u", exit_on_disconnect=True
        )
        ub_init = self._start_ub500(rate=500.0, duration=4.0, timeout=60.0, tag="race_ds_init", exit_on_disconnect=True)
        m62_addr = ""
        try:
            self._pair_audio_and_wait(ax_init)
            send_bt_command(self.args.device, CMD_PAIR_CONTROLLER, ub_init.bd_addr or "", seq=249)
            self._wait_with_proc_logs(
                lambda s: bool(s.get("audio_authenticated")) and int(s.get("controllers", 0)) >= 1,
                timeout=self.args.connect_timeout,
                desc="initial bond of Theatre U + DualSense",
                procs=[ax_init, ub_init],
            )
            disconnect_targets(self.args.device, [ax_init.bd_addr or "", ub_init.bd_addr or ""])
            ax_init_rep = ax_init.wait_and_read_report(timeout=20.0)
            ub_init_rep = ub_init.wait_and_read_report(timeout=20.0)
            wait_for_radio_condition(
                self.args.device,
                lambda s: not bool(s.get("audio_connected")) and int(s.get("controllers", 0)) == 0,
                timeout=15.0,
                desc="both peers disconnected before coex reconnect race",
            )
            m62_addr = str(
                (ax_init_rep or {}).get("peer_bd_addr")
                or (ub_init_rep or {}).get("peer_bd_addr")
                or ""
            ).strip()
            if not m62_addr:
                failures.append("Initial bond reports missing peer_bd_addr (M62 BD_ADDR)")
                return failures, {"ax_init": ax_init_rep, "ub_init": ub_init_rep}
        finally:
            ax_init.stop()
            ub_init.stop()

        time.sleep(1.0)
        # Launch both adapters simultaneously to race incoming ACLs, role switches, SDP, and USB re-enum.
        ax_rec = self._start_ax210(
            "ldac,aac,sbc",
            "all",
            duration=16.0,
            timeout=75.0,
            tag="race_tu_rec",
            profile="theatre-u",
            reconnect_to=m62_addr,
            reconnect_delay=0.5,
            initiate_avdtp=True,
            exit_on_disconnect=True,
        )
        ub_rec = self._start_ub500(
            rate=500.0,
            duration=16.0,
            timeout=75.0,
            tag="race_ds_rec",
            reconnect_to=m62_addr,
            reconnect_delay=0.5,
            exit_on_disconnect=True,
        )
        try:
            self._wait_with_proc_logs(
                lambda s: bool(s.get("audio_authenticated")) and int(s.get("audio_state", 0)) in (4, 5) and int(s.get("controllers", 0)) >= 1,
                timeout=self.args.connect_timeout,
                desc="simultaneous coex reconnect AVDTP open",
                procs=[ax_rec, ub_rec],
            )
            time.sleep(2.0)  # Let Windows USB audio re-enumeration settle
            before = read_radio_state_retry(self.args.device)
            _ = play_music_on_dongle(10.0, rate=48000)
            exp = int(round(10.0 * 44100)) * 4
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax_rec.bd_addr or "", ub_rec.bd_addr or ""])
            ax_report = ax_rec.wait_and_read_report(timeout=20.0)
            ub_report = ub_rec.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, exp, ax_report, self.thresholds))
            failures.extend(
                evaluate_controller_metrics(
                    ub_report, 500.0, self.thresholds, require_full_report_mode=True
                )
            )
            return failures, {
                "m62_addr": m62_addr,
                "deltas": deltas,
                "ax210": ax_report,
                "ub500": ub_report,
            }
        finally:
            ax_rec.stop()
            ub_rec.stop()

    def scenario_edge_theatre_u_overrun_underrun_ldac_48k(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_theatre_u_overrun_underrun_ldac_48k (MTU=895, +150ppm drift, 50ms RF stall/4s, periodic DelayReport)...", flush=True)
        set_live_codec(self.args.device, "auto", seq=250)
        ax210 = self._start_ax210(
            "ldac,aac,sbc",
            "all",
            duration=24.0,
            timeout=80.0,
            tag="tu_ovf_ldac48",
            profile="theatre-u",
            media_mtu=895,
            jitter_buf_ms=180.0,
            jitter_target_ms=90.0,
            clock_drift_ppm=150.0,
            rx_jitter_ms=50.0,
            rx_jitter_every=4.0,
            periodic_delay_report_every=8.0,
            exit_on_disconnect=True,
        )
        failures: list[str] = []
        try:
            self._pair_audio_and_wait(ax210)
            self._wait_with_proc_logs(
                lambda s: int(s.get("audio_state", 0)) in (4, 5),
                timeout=self.args.connect_timeout,
                desc="Theatre U LDAC 48k AVDTP open",
                procs=[ax210],
            )
            before = read_radio_state_retry(self.args.device)
            _ = play_music_on_dongle(20.0, rate=48000)
            expected_bytes = int(round(20.0 * 44100)) * 4
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, expected_bytes, ax_report, self.thresholds))
            return failures, {"deltas": deltas, "expected_pcm_bytes": expected_bytes, "ax210": ax_report}
        finally:
            ax210.stop()

    def scenario_edge_theatre_u_overrun_underrun_aac_mtu679(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_theatre_u_overrun_underrun_aac_mtu679 (AAC MTU=679, -150ppm drift, 15s music)...", flush=True)
        set_live_codec(self.args.device, "auto", seq=252)
        ax210 = self._start_ax210(
            "aac,sbc",
            "all",
            duration=19.0,
            timeout=70.0,
            tag="tu_ovf_aac679",
            profile="theatre-u",
            media_mtu=679,
            jitter_buf_ms=180.0,
            jitter_target_ms=90.0,
            clock_drift_ppm=-150.0,
            exit_on_disconnect=True,
        )
        failures: list[str] = []
        try:
            self._pair_audio_and_wait(ax210)
            self._wait_with_proc_logs(
                lambda s: int(s.get("audio_state", 0)) in (4, 5),
                timeout=self.args.connect_timeout,
                desc="Theatre U AAC MTU 679 AVDTP open",
                procs=[ax210],
            )
            before = read_radio_state_retry(self.args.device)
            _ = play_music_on_dongle(15.0, rate=48000)
            expected_bytes = int(round(15.0 * 44100)) * 4
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, expected_bytes, ax_report, self.thresholds))
            return failures, {"deltas": deltas, "expected_pcm_bytes": expected_bytes, "ax210": ax_report}
        finally:
            ax210.stop()

    def scenario_edge_theatre_u_ldac_96k_rf_burst(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_theatre_u_ldac_96k_rf_burst (MTU=895, 96kHz music, 45ms RF stall/4.5s)...", flush=True)
        set_live_codec(self.args.device, "auto", seq=254)
        ax210 = self._start_ax210(
            "ldac,aac,sbc",
            "all",
            duration=19.0,
            timeout=70.0,
            tag="tu_ldac96_burst",
            profile="theatre-u",
            media_mtu=895,
            jitter_buf_ms=180.0,
            jitter_target_ms=90.0,
            rx_jitter_ms=45.0,
            rx_jitter_every=4.5,
            exit_on_disconnect=True,
        )
        failures: list[str] = []
        try:
            self._pair_audio_and_wait(ax210)
            self._wait_with_proc_logs(
                lambda s: int(s.get("audio_state", 0)) in (4, 5),
                timeout=self.args.connect_timeout,
                desc="Theatre U LDAC 96k AVDTP open",
                procs=[ax210],
            )
            before = read_radio_state_retry(self.args.device)
            _ = play_music_on_dongle(15.0, rate=96000)
            expected_bytes = int(round(15.0 * 44100)) * 4
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, expected_bytes, ax_report, self.thresholds))
            return failures, {"deltas": deltas, "expected_pcm_bytes": expected_bytes, "ax210": ax_report}
        finally:
            ax210.stop()

    def scenario_edge_theatre_u_hfp_sco_a2dp_resume(self) -> tuple[list[str], dict[str, Any]]:
        print("[EDGE] edge_theatre_u_hfp_sco_a2dp_resume (5s music -> 3s HFP mic SCO -> 8s music resume)...", flush=True)
        set_live_codec(self.args.device, "auto", seq=256)
        prev_mic_source: int | None = None
        try:
            with HidPort(self.args.device) as port:
                prev_mic = read_mic_state(port, sequence=256)
                if prev_mic is not None:
                    prev_mic_source = int(prev_mic.get("configured_source", MIC_SOURCE_IDS["off"]))
                    if prev_mic_source != MIC_SOURCE_IDS["headphone"]:
                        set_mic_source(port, MIC_SOURCE_IDS["headphone"], sequence=257)
        except Exception as exc:
            print(f"[EDGE] mic source switch warning: {exc}", flush=True)
        ax210 = self._start_ax210(
            "ldac,aac,sbc",
            "all",
            duration=24.0,
            timeout=85.0,
            tag="tu_sco_resume",
            profile="theatre-u",
            media_mtu=895,
            jitter_buf_ms=180.0,
            jitter_target_ms=90.0,
            avrcp_activity_every=3.0,
            exit_on_disconnect=True,
        )
        failures: list[str] = []
        mic_bytes = 0
        mic_opened = False
        try:
            self._pair_audio_and_wait(ax210)
            self._wait_with_proc_logs(
                lambda s: int(s.get("audio_state", 0)) in (4, 5),
                timeout=self.args.connect_timeout,
                desc="Theatre U AVDTP open before HFP SCO resume test",
                procs=[ax210],
            )
            before = read_radio_state_retry(self.args.device)
            _ = play_music_on_dongle(5.0, rate=48000)

            try:
                mic_id, _mic_name = find_windows_wavein_device()
                mic_opened = True
                pcm_mic = record_pcm_windows(mic_id, seconds=3.0, sample_rate=16000, channels=1)
                mic_bytes = len(pcm_mic)
            except Exception as exc:
                print(f"[EDGE] waveIn mic probe warning: {exc}", flush=True)
            time.sleep(2.0)

            _ = play_music_on_dongle(8.0, rate=48000)
            expected_bytes = int(round(13.0 * 44100)) * 4
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            failures.extend(evaluate_audio_metrics(deltas, expected_bytes, ax_report, self.thresholds))
            hfp_info = (ax_report or {}).get("hfp", {})
            if mic_opened and hfp_info.get("slc_ready") and int(hfp_info.get("sco_connections", 0)) < 1:
                failures.append(
                    f"AX210 HFP SCO did not connect during mic capture (sco_requests={hfp_info.get('sco_requests', 0)}, sco_connections={hfp_info.get('sco_connections', 0)})"
                )
            return failures, {
                "deltas": deltas,
                "expected_pcm_bytes": expected_bytes,
                "mic_opened": mic_opened,
                "mic_bytes": mic_bytes,
                "ax210": ax_report,
            }
        finally:
            ax210.stop()
            if prev_mic_source is not None and prev_mic_source != MIC_SOURCE_IDS["headphone"]:
                try:
                    with HidPort(self.args.device) as port:
                        set_mic_source(port, prev_mic_source, sequence=258)
                except Exception as exc:
                    print(f"[EDGE] mic source restore warning: {exc}", flush=True)

    def scenario_stress_rapid_reconnect_heap_leak(self) -> tuple[list[str], dict[str, Any]]:
        cycles = max(5, int(self.args.cycles))
        print(f"[STRESS] stress_rapid_reconnect_heap_leak ({cycles} coex connect/stream/disconnect cycles)...", flush=True)
        self._set_dualsense_poll_rate("500hz")
        failures: list[str] = []
        cycle_reports: list[dict[str, Any]] = []
        uart_marker = self.uart.mark() if self.uart else 0
        for idx in range(cycles):
            codec_mode = "ldac" if (idx % 2 == 0) else "aac"
            set_live_codec(self.args.device, codec_mode, seq=195 + idx)
            ax210 = self._start_ax210(codec_mode, "44100", duration=8.0, timeout=45.0, tag=f"leak_{idx}")
            ub500 = self._start_ub500(rate=500.0, duration=8.0, timeout=45.0, tag=f"leak_{idx}")
            try:
                self._pair_audio_and_wait(ax210)
                send_bt_command(self.args.device, CMD_PAIR_CONTROLLER, ub500.bd_addr or "", seq=210 + idx)
                self._wait_with_proc_logs(
                    lambda s: bool(s.get("audio_authenticated")) and int(s.get("controllers", 0)) >= 1,
                    timeout=self.args.connect_timeout,
                    desc=f"rapid coex cycle {idx + 1}/{cycles} ({codec_mode})",
                    procs=[ax210, ub500],
                )
                time.sleep(3.5)
                before = read_radio_state_retry(self.args.device)
                exp = play_tone_on_dongle(4.0)
                after = read_radio_state_retry(self.args.device)
                deltas = compute_radio_deltas(before, after)
                disconnect_targets(self.args.device, [ax210.bd_addr or "", ub500.bd_addr or ""])
                ax_rep = ax210.wait_and_read_report(timeout=20.0)
                ub_rep = ub500.wait_and_read_report(timeout=20.0)
                f = evaluate_audio_metrics(
                    deltas,
                    exp,
                    ax_rep,
                    ScenarioThresholds(min_usb_audio_ratio=0.80, min_bt_audio_ratio=0.75),
                )
                f.extend(evaluate_controller_metrics(ub_rep, 500.0, self.thresholds))
                cycle_reports.append({"cycle": idx + 1, "codec": codec_mode, "deltas": deltas, "failures": f})
                if f:
                    failures.extend([f"cycle {idx + 1} ({codec_mode}): {item}" for item in f])
                self._ensure_clean_idle()
            finally:
                ax210.stop()
                ub500.stop()
        heap_samples: list[dict[str, int]] = []
        if self.uart is not None:
            heap_samples = parse_uart_heap_stats(self.uart.read_since(uart_marker))
            failures.extend(evaluate_heap_stability(heap_samples))
        return failures, {"cycles": cycle_reports, "heap_samples": heap_samples}

    def scenario_stress_overnight_soak(self) -> tuple[list[str], dict[str, Any]]:
        duration_s = max(20.0, float(self.args.soak_duration))
        print(f"[STRESS] stress_overnight_soak ({duration_s:.0f}s broadband music + 500Hz coex + 1Hz HID poll + pause/resume)...", flush=True)
        self._set_dualsense_poll_rate("500hz")
        set_live_codec(self.args.device, "auto", seq=230)
        ax210 = self._start_ax210(
            "ldac,aac,sbc",
            "all",
            duration=duration_s + 15.0,
            timeout=duration_s + 90.0,
            tag="overnight",
            send_delay_report=True,
        )
        ub500 = self._start_ub500(rate=500.0, duration=duration_s + 15.0, timeout=duration_s + 90.0, tag="overnight")
        failures: list[str] = []
        samples: list[dict[str, Any]] = []
        uart_marker = self.uart.mark() if self.uart else 0
        try:
            self._pair_audio_and_wait(ax210)
            send_bt_command(self.args.device, CMD_PAIR_CONTROLLER, ub500.bd_addr or "", seq=231)
            self._wait_with_proc_logs(
                lambda s: bool(s.get("audio_authenticated")) and int(s.get("controllers", 0)) >= 1,
                timeout=self.args.connect_timeout,
                desc="overnight soak coex connected",
                procs=[ax210, ub500],
            )
            time.sleep(2.0)
            before = read_radio_state_retry(self.args.device)
            half_s = duration_s / 2.0

            def _on_poll(elapsed_s: float, _pcm_bytes: int) -> None:
                try:
                    with HidPort(self.args.device) as port:
                        st = radio_state(port)
                        _ = read_audio_metrics(port)
                        _ = read_dualsense_metrics(port, slot=0, sequence=232)
                        _ = read_profile_state(port, sequence=233)
                    d = compute_radio_deltas(before, st)
                    samples.append({"elapsed_s": round(elapsed_s, 1), **d})
                except Exception as exc:
                    failures.append(f"HID poll error at t={elapsed_s:.1f}s: {exc}")

            _ = play_music_on_dongle(half_s, on_progress=_on_poll, progress_interval=2.0, rate=48000)
            time.sleep(1.0)  # Pause/resume transition mid-soak
            _ = play_music_on_dongle(duration_s - half_s, on_progress=_on_poll, progress_interval=2.0, rate=48000)
            expected_bytes = int(round(duration_s * 44100)) * 4
            after = read_radio_state_retry(self.args.device)
            deltas = compute_radio_deltas(before, after)
            disconnect_targets(self.args.device, [ax210.bd_addr or "", ub500.bd_addr or ""])
            ax_report = ax210.wait_and_read_report(timeout=20.0)
            ub_report = ub500.wait_and_read_report(timeout=20.0)
            failures.extend(
                evaluate_audio_metrics(
                    deltas,
                    expected_bytes,
                    ax_report,
                    ScenarioThresholds(min_usb_audio_ratio=0.92, min_bt_audio_ratio=0.85),
                )
            )
            failures.extend(evaluate_controller_metrics(ub_report, 500.0, self.thresholds))
            heap_samples: list[dict[str, int]] = []
            if self.uart is not None:
                heap_samples = parse_uart_heap_stats(self.uart.read_since(uart_marker))
                failures.extend(evaluate_heap_stability(heap_samples))
            return failures, {
                "deltas": deltas,
                "expected_pcm_bytes": expected_bytes,
                "samples": samples,
                "heap_samples": heap_samples,
                "ax210": ax_report,
                "ub500": ub_report,
            }
        finally:
            ax210.stop()
            ub500.stop()

    def run(self, scenarios: list[str]) -> list[ScenarioResult]:
        if self.args.uart_port:
            uart_log = Path(self.args.uart_log) if self.args.uart_log else None
            self.uart = UartCapture(self.args.uart_port, self.args.uart_baud, uart_log)
            self.uart.start()

        results: list[ScenarioResult] = []
        try:
            wait_for_radio_condition(
                self.args.device,
                lambda s: bool(s.get("ready")),
                timeout=10.0,
                desc="M62 radio ready",
            )
            if self.args.remove_audio_first:
                with HidPort(self.args.device) as port:
                    remove_audio(port, sequence=95)
            self._ensure_clean_idle()

            for name in scenarios:
                if name in RELIABILITY_SCENARIOS:
                    category = "reliability"
                elif name in EDGE_SCENARIOS:
                    category = "edge"
                else:
                    category = "stress"
                uart_marker = self.uart.mark() if self.uart else 0
                t0 = time.monotonic()
                failures: list[str] = []
                metrics: dict[str, Any] = {}
                try:
                    fn = getattr(self, f"scenario_{name}")
                    failures, metrics = fn()
                except Exception as exc:
                    failures.append(f"exception: {exc}")
                    if self.args.rts_reset_on_fail and self.args.uart_port:
                        try:
                            rts_reset_dongle(self.args.uart_port, self.args.uart_baud)
                            time.sleep(5.0)
                        except Exception:
                            pass
                finally:
                    try:
                        self._ensure_clean_idle()
                    except Exception as cleanup_exc:
                        print(f"[STRESS] Warning: cleanup after {name} failed: {cleanup_exc}", flush=True)

                elapsed = round(time.monotonic() - t0, 2)
                if self.uart is not None:
                    uart_chunk = self.uart.read_since(uart_marker)
                    anomalies = scan_uart_anomalies(uart_chunk)
                    if anomalies:
                        failures.append(f"UART fatal log(s): {anomalies[:3]}")
                        metrics["uart_anomalies"] = anomalies
                    abr_events = parse_uart_ldac_abr_events(uart_chunk)
                    if abr_events:
                        metrics["ldac_abr_events"] = abr_events
                        abr_failures = evaluate_ldac_abr_stability(abr_events, elapsed)
                        if abr_failures:
                            failures.extend(abr_failures)
                    heap_samples = parse_uart_heap_stats(uart_chunk)
                    if heap_samples and "heap_samples" not in metrics:
                        metrics["heap_samples"] = heap_samples

                passed = len(failures) == 0
                res = ScenarioResult(name=name, category=category, passed=passed, duration_s=elapsed, failures=failures, metrics=metrics)
                results.append(res)
                status = "PASS" if passed else "FAIL"
                print(f"[STRESS] {name}: {status} ({elapsed:.1f}s)" + (f" -> {failures}" if failures else ""), flush=True)
        finally:
            if self.uart is not None:
                self.uart.close()
            self.tmp_dir.cleanup()
        return results


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="auto" if os.name == "nt" else "/dev/hidraw0", help="M62 HID management device")
    parser.add_argument("--suite", choices=("reliability", "edge", "stress", "all"), default="all", help="Test suite to run")
    parser.add_argument("--scenarios", nargs="+", help=f"Specific scenarios from: {', '.join(ALL_SCENARIOS)}")
    parser.add_argument("--cycles", type=int, default=3, help="Connect/disconnect cycles for reliability tests (default: 3)")
    parser.add_argument("--soak-duration", type=int, default=30, help="Soak duration in seconds for stress_coex_soak (default: 30)")
    parser.add_argument("--soak-poll-rate", choices=("250hz", "500hz", "750hz"), default="250hz", help="DualSense polling rate for stress_coex_soak (default: 250hz)")
    parser.add_argument("--step-duration", type=int, default=8, help="Audio duration per step in seconds (default: 8)")
    parser.add_argument("--ax210-transport", default="usb:8087:0032", help="Bumble transport for AX210")
    parser.add_argument("--ub500-transport", default="usb:2357:0604", help="Bumble transport for UB500")
    parser.add_argument("--python-exe", default="", help="Python interpreter for Bumble scripts (defaults to .venv-bumble)")
    parser.add_argument("--uart-port", default="", help="Optional CH340 UART port (e.g. COM7)")
    parser.add_argument("--uart-baud", type=int, default=115200, help="UART baud rate (default: 115200)")
    parser.add_argument("--uart-log", default="", help="Optional file path to append raw UART output")
    parser.add_argument("--rts-reset-on-fail", action="store_true", help="Pulse CH340 RTS to reset M62 if a scenario raises")
    parser.add_argument("--ready-timeout", type=float, default=45.0, help="Seconds to wait for Bumble adapters to power on (default: 45)")
    parser.add_argument("--connect-timeout", type=float, default=30.0, help="Seconds to wait for BT pairing/connection (default: 30)")
    parser.add_argument("--remove-audio-first", action="store_true", help="Clear saved M62 headphone record before starting tests")
    parser.add_argument("--min-ds-rate-ratio", type=float, default=0.85, help="Minimum achieved DualSense Hz ratio vs target")
    parser.add_argument("--report", default="", help="Optional path to write consolidated JSON report")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    scenarios = resolve_scenarios(args.suite, args.scenarios)
    runner = HardwareTestRunner(args)
    results = runner.run(scenarios)
    passed_count = sum(1 for r in results if r.passed)
    summary = {
        "suite": args.suite,
        "scenarios_run": len(results),
        "passed": passed_count,
        "failed": len(results) - passed_count,
        "results": [asdict(r) for r in results],
    }
    print("[STRESS-SUMMARY]", json.dumps({"passed": summary["passed"], "failed": summary["failed"], "scenarios_run": summary["scenarios_run"]}), flush=True)
    if args.report:
        Path(args.report).write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"[STRESS] Wrote report to {args.report}", flush=True)
    return 0 if passed_count == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
