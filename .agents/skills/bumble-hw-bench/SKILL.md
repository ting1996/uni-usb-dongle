---
name: bumble-hw-bench
description: >-
  Run automated real-hardware Bluetooth Classic audio (AAC, LDAC MQ/SQ/HQ) and
  PS5 DualSense (250/500/750 Hz) coexistence benchmarks on the M62 12F USB dongle
  using Intel AX210 and TP-Link UB500 with Google Bumble on Windows.
---

# Real-Hardware Bumble Benchmark (M62 12F + AX210 + UB500)

Use this skill to benchmark and debug Bluetooth Classic A2DP audio (AAC, LDAC MQ/SQ/HQ), DualSense BT HID latency/rate (250/500/750 Hz), and concurrent audio + controller coexistence on real M62 12F hardware without needing physical headphones or a physical PS5 controller.

## Hardware & Driver Prerequisites (Windows)

1. **M62 12F Dongle**:
   - Native USB (`054c:0ce6` in DualSense profile, or active profile VID/PID) attached to Windows.
   - CH340 USB-UART attached (e.g., `COM7`) for optional `[RADIO]` / `[AUDIO]` console logs.
2. **Intel AX210 (`usb:8087:0032`) — A2DP Headphone Sink**:
   - Bind to **`libusbK`** using Zadig (do **not** use `WinUSB`, which fails `claimInterface(0)` with `LIBUSB_ERROR_ACCESS [-3]`).
   - On cold boot under `libusbK`, Bumble requires `ibt-0041-0041.sfi` and `ibt-0041-0041.ddc`, staged once via:
     ```powershell
     .venv-bumble\Scripts\bumble-intel-fw-download.exe --single ibt-0041-0041
     ```
3. **TP-Link UB500 (`usb:2357:0604`) — DualSense BT HID Controller**:
   - Bind to **`libusbK`** using Zadig.
   - Stage the Realtek RTL8761BU firmware from Windows DriverStore (`rtl8761b_mp_chip_bt40_fw_asic_rom_patch_new.dat`) to `%LOCALAPPDATA%\uni-usb-dongle\rtk_fw\rtl8761bu_fw.bin` (or set `BUMBLE_RTK_FIRMWARE_DIR`):
     ```powershell
     $fwDir = "$env:LOCALAPPDATA\uni-usb-dongle\rtk_fw"
     New-Item -ItemType Directory -Force -Path $fwDir | Out-Null
     $src = Get-ChildItem "C:\Windows\System32\DriverStore\FileRepository" -Recurse -Filter "rtl8761b_mp_chip_bt40_fw_asic_rom_patch_new.dat" | Select-Object -First 1 -ExpandProperty FullName
     Copy-Item $src "$fwDir\rtl8761bu_fw.bin"
     ```
4. **Python 3.12 Bumble venv** (`.venv-bumble`):
   - Requires `bumble`, `pyusb`, `libusb-package`, and `pyserial`.

> [!IMPORTANT]
> - All hardware commands (`usb_hid_check.py`, `bluetooth_check.py`, `usb_audio_check.py`, `uart_monitor.py`, Bumble scripts, firmware builds, and HID-OTA flashes) must run **outside the sandbox** (`BypassSandbox: true`).
> - PowerShell 5.1 does **not** support `&&`; use `;` or `; if ($?) { ... }`.

---

## Step 1: Pre-Flight Checks

1. Confirm both USB Bluetooth adapters are on `libusbK`:
   ```powershell
   Get-PnpDevice | Where-Object { $_.InstanceId -match "VID_8087&PID_0032|VID_2357&PID_0604" } | Select-Object Status, FriendlyName, Service, InstanceId
   ```
2. Verify M62 HID management interface and radio status:
   ```powershell
   python tools\usb_hid_check.py
   python tools\bluetooth_check.py
   ```
3. Optional UART log capture (must use `.venv-bumble` Python for `pyserial`):
   ```powershell
   .venv-bumble\Scripts\python.exe tools\uart_monitor.py --port COM7 --duration 30
   ```

---

## Step 2: Audio-Only A2DP Benchmark (AAC / LDAC MQ / SQ / HQ)

1. Start the AX210 Bumble A2DP Sink (set `--timeout 180` so it does not exit before audio starts):
   - **LDAC (44.1 kHz / 909 kbps HQ alone, or 48 kHz / 990 kbps)**:
     ```powershell
     .venv-bumble\Scripts\python.exe .agents\skills\bumble-hw-bench\scripts\bumble_a2dp_sink.py --codecs ldac --ldac-rate 44100 --duration 25 --timeout 180
     ```
     *(Use `--ldac-rate 48000` for 990 kbps, or `--codecs aac` for AAC.)*
2. Connect M62 to AX210 (`E0:3A:AA:B7:75:18`, or the BD_ADDR printed by `bumble_a2dp_sink.py`):
   ```powershell
   python tools\bluetooth_check.py --pair-audio E0:3A:AA:B7:75:18
   ```
   Confirm `audio_connected: true` and `audio_authenticated: true`.
3. Run the 8-second 44.1 kHz USB tone benchmark and check M62 counters:
   ```powershell
   python tools\usb_audio_check.py --seconds 8 --tone --amplitude 8000; python tools\bluetooth_check.py
   ```
   *(Pass `--rate 48000` to `usb_audio_check.py` when testing 48 kHz / 990 kbps LDAC.)*

---

## Step 3: Concurrent Headphone + DualSense Benchmark (250 / 500 / 750 Hz)

1. Set M62 to DualSense profile and target USB polling rate (`250hz`, `500hz`, or `750hz`), then wait ~5 s for USB re-enumeration:
   ```powershell
   python tools\usb_hid_check.py --set-profile dualsense --ds-poll-rate 500hz; Start-Sleep -Seconds 5; python tools\usb_hid_check.py
   ```
   *(Add `--persist` if you want the polling rate saved across reboots.)*
2. Launch **both** Bumble emulators in parallel background tasks with `--timeout 180`:
   - **AX210 Sink**:
     ```powershell
     .venv-bumble\Scripts\python.exe .agents\skills\bumble-hw-bench\scripts\bumble_a2dp_sink.py --codecs ldac --ldac-rate 44100 --duration 25 --timeout 180
     ```
   - **UB500 DualSense Controller** (`--rate 250`, `500`, or `750`):
     ```powershell
     .venv-bumble\Scripts\python.exe .agents\skills\bumble-hw-bench\scripts\bumble_dualsense.py --rate 250 --duration 120 --timeout 180
     ```
3. Wait ~6 s for both adapters to power on, then connect both from M62:
   ```powershell
   python tools\bluetooth_check.py --pair-audio E0:3A:AA:B7:75:18; python tools\bluetooth_check.py --pair-controller E8:48:B8:C8:20:00
   ```
4. Poll `python tools\bluetooth_check.py` until **both** `controllers != 0` and `audio_authenticated == true` (`streaming == true`).
5. Run the 8-second USB audio tone benchmark while both links are active:
   ```powershell
   python tools\usb_audio_check.py --seconds 8 --tone --amplitude 8000; python tools\bluetooth_check.py
   ```
6. Collect telemetry from all three endpoints:
   - **M62**: `usb_bytes`, `bluetooth_bytes`, `overflows`, `underflows`, `audio_errors`.
   - **AX210**: `[STATS]` / `[SUMMARY]` (`avg_kbps`, `dt_avg`, `dt_max`, `seq_gaps`, `stutters`, `codec_errors`).
   - **UB500**: `[DS-STATS]` (`hz`, `dt_avg`, `tx_err`).
7. Cleanly stop/kill both Bumble background tasks when finished so M62 does not hit an abrupt HCI command timeout.

---

## Pass Criteria & Reference Baselines

- **Pass Criteria**:
  - `usb_audio_check.py` exits `0` (`~1,411,200` USB PCM bytes for 8 s @ 44.1 kHz).
  - M62 reports `overflows == 0`, `underflows == 0`, `audio_errors == 0`.
  - AX210 reports `seq_gaps == 0`, `codec_errors == 0`, and `avg_kbps` matching target (`~606 kbps` LDAC SQ, `~909/990 kbps` LDAC HQ, `~256/160 kbps` AAC).
  - UB500 reports `tx_err == 0` at the target input rate (`~250 Hz`, `~500 Hz`, or `~750 Hz`).
  - *Note*: `bumble_a2dp_sink.py` flags `stutters` whenever `dt_ms > 2.5 * median_dt_ms`, which can trigger on normal 2-packet bursts at 909/990 kbps (`median_dt_ms ~3.9 ms`); judge real audio drops by `overflows == 0`, `seq_gaps == 0`, `codec_errors == 0`, and `avg_kbps`.

- **Verified M62 12F Baselines**:
  - **Audio-only**: AAC (256k), LDAC MQ (303k), LDAC HQ 44.1k (909k), LDAC HQ 48k (990k) — all **PASS** (`overflows=0`).
  - **Coexistence (AX210 + UB500)**: AAC (160k) + DualSense 250 Hz, LDAC MQ (303k) + DualSense 250 Hz, and LDAC SQ (606k) + DualSense 250 Hz / 500 Hz / 750 Hz — all **PASS** (`overflows=0`). LDAC HQ (909k) + DualSense 250 Hz exceeds BL616 + BT Classic airtime budget (`overflows=1223`).

---

## Step 4: Automated Stress & Reliability Suite (`tools/bumble_stress_test.py`)

Use `tools\bumble_stress_test.py` to run multi-cycle reliability and sustained coexistence stress tests with consolidated JSON reporting and optional CH340 UART fatal-log monitoring:

- **Reliability suite** (`rel_audio_cycle`, `rel_controller_cycle`, `rel_codec_switch`, `rel_coex_drop_recover`):
  ```powershell
  .venv-bumble\Scripts\python.exe tools\bumble_stress_test.py --suite reliability --cycles 5 --remove-audio-first --report reliability_report.json
  ```
- **Edge-case suite** (`edge_ldac_48k_96k`, `edge_small_mtu_672`, `edge_live_codec_reconfig`, `edge_usb_burst_pause_resume`, `edge_sink_suspend_delay_report`, `edge_abrupt_drop_mid_stream`, `edge_coex_48k_midstream_ctrl_toggle`, `edge_ytmusic_long_ldac_soak`, `edge_ytmusic_track_skip_cycles`, `edge_ytmusic_rf_jitter_backpressure`):
  ```powershell
  .venv-bumble\Scripts\python.exe tools\bumble_stress_test.py --suite edge --connect-timeout 45 --uart-port COM7 --rts-reset-on-fail --remove-audio-first --report edge_report.json
  ```
- **Stress suite** (`stress_coex_soak`, `stress_poll_sweep`, `stress_coex_750hz_burst`):
  ```powershell
  .venv-bumble\Scripts\python.exe tools\bumble_stress_test.py --suite stress --soak-duration 60 --step-duration 10 --report stress_report.json
  ```
- **Full suite with UART monitoring & auto-recovery**:
  ```powershell
  .venv-bumble\Scripts\python.exe tools\bumble_stress_test.py --suite all --uart-port COM7 --rts-reset-on-fail --remove-audio-first --report full_report.json
  ```

Scenarios:
- `rel_audio_cycle`: Repeated AX210 LDAC 44.1 kHz connect, 3 s tone stream, and disconnect cycles.
- `rel_controller_cycle`: Repeated UB500 DualSense 250 Hz connect, input stream, and disconnect cycles.
- `rel_codec_switch`: Sequential A2DP codec negotiation across AAC and LDAC 44.1 kHz.
- `rel_coex_drop_recover`: Concurrent AX210 + UB500 session dropping UB500 mid-stream while verifying audio stays glitch-free.
- `edge_ldac_48k_96k`: Sony BRAVIA Theatre U-like sink (`ldac,aac,sbc`, `--ldac-rate all`) with 48k -> 96k -> 44.1k -> 48k playback transitions.
- `edge_small_mtu_672`: Sink negotiating `--media-mtu 672` (verifies LDAC < 679 MTU fallback to 160 kbps AAC).
- `edge_live_codec_reconfig`: Live mid-session A2DP codec switching (`ldac -> aac -> sbc -> ldac`) without disconnecting.
- `edge_usb_burst_pause_resume`: Rapid short USB audio bursts with pause gaps and 44.1/48 kHz transitions.
- `edge_sink_suspend_delay_report`: Sink-initiated `AVDTP DelayReport` + `AVDTP SUSPEND/START` mid-stream.
- `edge_abrupt_drop_mid_stream`: Abrupt ACL drop mid-stream under 500 Hz DualSense coexistence followed by clean reconnect.
- `edge_coex_48k_midstream_ctrl_toggle`: Connecting and disconnecting a 500 Hz DualSense controller mid-audio-stream (dynamic USB re-enumeration + live codec switch).
- `edge_ytmusic_long_ldac_soak`: 20 s broadband music-like PCM soak with `AVDTP DelayReport` and 1 Hz WebHID `radio_state` + `audio_metrics` polling.
- `edge_ytmusic_track_skip_cycles`: 3 back-to-back 7 s broadband music tracks separated by 0.5 s pauses (emulating YouTube Music track skips).
- `edge_ytmusic_rf_jitter_backpressure`: 15 s broadband music stream under periodic 40 ms ACL RX backpressure jitter (`--rx-jitter-ms 40 --rx-jitter-every 3.0`).
- `edge_idle_reconnect_leak`: 45 s powered-off peer reconnect cycles + heap stability + recovery.
- `edge_ds_device_initiated_reconnect`: Realistic DualSense (`0x01 -> 0x31` upgrade, strict Feature `0x08` drop trap, `0x80/0x81` busy->done handshake) with 2x controller-initiated outgoing reconnect cycles.
- `edge_theatre_u_device_initiated_reconnect`: Sony BRAVIA Theatre U profile (`--profile theatre-u`: AVRCP Target/Controller + HFP HF + AVDTP DelayReport) with headphone-initiated outgoing ACL + AVDTP reconnect.
- `edge_real_devices_coex_reconnect_race`: Simultaneous Theatre U + DualSense 500 Hz device-initiated outgoing reconnect race followed by 10 s 48 kHz broadband music.
- `edge_theatre_u_overrun_underrun_ldac_48k`: Theatre U (`MTU=895`, `+150 ppm` drift, `75 ms` RF stall every `4 s`, periodic `DelayReport`) verifying zero M62 and sink jitter-buffer overruns/underruns.
- `edge_theatre_u_overrun_underrun_aac_mtu679`: Theatre U AAC (`MTU=679`, `-150 ppm` drift) 15 s music stream verifying zero M62 and sink jitter-buffer overruns/underruns.
- `edge_theatre_u_ldac_96k_rf_burst`: Theatre U (`MTU=895`, 96 kHz music, `70 ms` RF stall every `4.5 s`) verifying smooth anti-burst catch-up with zero overruns/underruns.
- `stress_coex_soak`: Sustained concurrent LDAC 44.1 kHz + DualSense 500 Hz soak (`--soak-duration`).
- `stress_poll_sweep`: Coexistence sweep across `250hz`, `500hz`, and `750hz` DualSense USB polling rates.
- `stress_coex_750hz_burst`: High-rate 750 Hz DualSense + LDAC 44.1 kHz coexistence stress.

---

### Realistic Emulator Flags
- **AX210 (`bumble_a2dp_sink.py`)**: Defaults to `--profile theatre-u` (name `"BRAVIA Theatre U"`, CoD `0x240414`, `media_mtu=895`, AVRCP + HFP HF + AVDTP DelayReport enabled) with a real-time sink playout jitter-buffer model (`--jitter-buf-ms`, `--jitter-target-ms`, `--clock-drift-ppm`, `--periodic-delay-report-every`). Use `--profile generic` for legacy minimal sink mode, `--no-avrcp` / `--no-hfp` / `--no-delay-report` to toggle services, and `--reconnect-to <BD_ADDR> --initiate-avdtp` for headphone-initiated reconnects.
- **UB500 (`bumble_dualsense.py`)**: Starts in basic 10-byte `0x01` mode until M62 sends `GET_REPORT 0x05`, drops ACL with reason `0x13` if forbidden `SET_REPORT Feature 0x08` arrives, simulates `0x80/0x81` busy->done polling, validates `0x31`/`0x39` CRCs, and supports `--reconnect-to <BD_ADDR>`, `--start-in-31`, `--no-strict-feat-08`, `--headset-plugged`, `--toggle-mute-after`, and `--abrupt-disconnect-after`.

## Build, HID-OTA Flash & Recovery

- **Build M62 Firmware** (`BypassSandbox: true`):
  ```powershell
  .\tools\windows.ps1 build -Target Firmware -Board m62_12f
  ```
- **Flash via USB HID OTA** (no Boot button required; wait ~6 s for reboot):
  ```powershell
  .\tools\windows.ps1 flash -Method hid -Board m62_12f -Firmware firmware\build\build_out\uni_usb_dongle_bl616.xz.ota -ConfirmFlash
  ```
- **Hardware RTS Reset via `COM7`** (if M62 ever wedges after an abrupt remote disconnect):
  ```powershell
  .venv-bumble\Scripts\python.exe -c "import serial, time; s = serial.Serial('COM7', 115200); s.rts = True; time.sleep(0.1); s.rts = False; s.close()"
  ```
