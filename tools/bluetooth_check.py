#!/usr/bin/env python3
"""Inspect the dongle radio over HID; pairing requires an explicit address."""
import argparse
import json
import os
import struct
import time
if __package__:
    from .usb_hid_check import HidPort, read_mic_state, read_profile_state
    from .usb_device_check import _request, read_device_state
else:
    from usb_hid_check import HidPort, read_mic_state, read_profile_state
    from usb_device_check import _request, read_device_state


def build_sink_profile_snapshot(radio_st, audio_metrics=None, mic_st=None, profile_st=None):
    """Build a calibration JSON snapshot from a live connected headphone for Bumble emulation."""
    audio_metrics = audio_metrics or {}
    mic_st = mic_st or {}
    profile_st = profile_st or {}
    active_codec = str(profile_st.get("active_codec", profile_st.get("codec", "auto"))).lower()
    if active_codec in ("ldac", "aac", "sbc"):
        codecs_arg = f"{active_codec},sbc" if active_codec != "sbc" else "sbc"
    else:
        codecs_arg = "ldac,aac,sbc"
    cmd_parts = [
        "--profile", "theatre-u",
        "--codecs", codecs_arg,
    ]
    if not audio_metrics.get("avrcp_connected", False):
        cmd_parts.append("--no-avrcp")
    return {
        "headphone": radio_st.get("headphone", ""),
        "streaming": bool(radio_st.get("streaming", False)),
        "active_codec": active_codec,
        "ldac_eqmid": audio_metrics.get("ldac_eqmid"),
        "last_tx_error": audio_metrics.get("last_tx_error"),
        "avrcp_connected": bool(audio_metrics.get("avrcp_connected", False)),
        "avrcp_volume": audio_metrics.get("avrcp_volume"),
        "hfp_slc": bool(audio_metrics.get("hfp_slc", mic_st.get("hfp_slc", False))),
        "sco_active": bool(audio_metrics.get("sco_active", mic_st.get("sco_active", False))),
        "sco_msbc": bool(audio_metrics.get("sco_msbc", mic_st.get("sco_msbc", False))),
        "recommended_bumble_args": cmd_parts,
    }


def address(value):
    parts = value.split(":")
    if len(parts) != 6 or any(len(p) != 2 for p in parts):
        raise argparse.ArgumentTypeError("address must be AA:BB:CC:DD:EE:FF")
    try:
        return bytes(int(p, 16) for p in parts)
    except ValueError as error:
        raise argparse.ArgumentTypeError("invalid Bluetooth address") from error


def format_address(value):
    return ":".join(f"{byte:02X}" for byte in value)


def radio_state(port):
    data = _request(port, 0x18, 100, b"", 3)
    if len(data) not in (33, 44) or data[0]:
        raise ValueError(f"invalid radio status: {data.hex()}")
    state = dict(ready=bool(data[1]), scanning=bool(data[2]), count=data[3],
                error=data[4], controllers=data[5], streaming=bool(data[6]),
                headphone=format_address(data[7:13]),
                **dict(zip(("usb_bytes", "bluetooth_bytes", "underflows", "overflows", "audio_errors"),
                           struct.unpack_from("<5I", data, 13))))
    if len(data) == 44:
        state.update(audio_state=data[33], audio_error_stage=data[34], audio_error=data[35],
                     audio_target=format_address(data[36:42]),
                     audio_connected=bool(data[42]), audio_authenticated=bool(data[43]))
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="auto" if os.name == "nt" else "/dev/hidraw0")
    parser.add_argument("--scan", action="store_true")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--pair-controller", type=address)
    actions.add_argument("--pair-audio", type=address)
    actions.add_argument("--disconnect", type=address)
    parser.add_argument("--wait", type=float, default=0, help="seconds to observe connection progress")
    parser.add_argument("--export-sink-profile", default="", help="write live headphone calibration snapshot JSON to PATH")
    args = parser.parse_args()
    with HidPort(args.device) as port:
        if args.scan:
            data = _request(port, 0x13, 101, b"", 3)
            if data != b"\0": raise ValueError(f"discovery rejected: {data.hex()}")
            deadline = time.monotonic() + 25
            while radio_state(port)["scanning"]:
                if time.monotonic() > deadline: raise TimeoutError("discovery did not finish")
                time.sleep(0.5)
            for i in range(radio_state(port)["count"]):
                data = _request(port, 0x17, 102+i, bytes([i]), 3)
                if len(data) != 39 or data[0]: raise ValueError("invalid discovery entry")
                print(json.dumps(dict(address=format_address(data[2:8]),
                    rssi=struct.unpack("b",data[8:9])[0],
                    name=data[9:].split(b"\0")[0].decode("utf-8",errors="replace"))), flush=True)
        for command, value in ((0x14,args.pair_controller),(0x19,args.pair_audio),(0x1a,args.disconnect)):
            if value:
                data = _request(port, command, 120, value, 3)
                if data != b"\0": raise ValueError(f"connection request rejected: {data.hex()}")
        deadline = time.monotonic() + args.wait
        while True:
            print(json.dumps(radio_state(port)), flush=True)
            if time.monotonic() >= deadline: break
            time.sleep(min(2, deadline-time.monotonic()))
        print(read_device_state(port, sequence=200), flush=True)
        if args.export_sink_profile:
            if __package__:
                from .usb_audio_check import read_audio_metrics
            else:
                from usb_audio_check import read_audio_metrics
            snap = build_sink_profile_snapshot(
                radio_state(port),
                read_audio_metrics(port),
                read_mic_state(port),
                read_profile_state(port, sequence=201),
            )
            with open(args.export_sink_profile, "w", encoding="utf-8") as fh:
                json.dump(snap, fh, indent=2)
            print(json.dumps(snap, indent=2), flush=True)


if __name__ == "__main__":
    main()
