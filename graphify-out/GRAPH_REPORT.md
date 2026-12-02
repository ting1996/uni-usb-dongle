# Graph Report - uni-usb-dongle  (2026-12-03)

## Corpus Check
- 119 files · ~125,873 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: (none) 8, .bin 3, .ota 3)

## Summary
- 1590 nodes · 4080 edges · 93 communities (67 shown, 26 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 534 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b7dae36a`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- a2dp_source.c
- protocol.mjs
- usb_audio_check.py
- windows.ps1
- bluetooth.c
- usb_hid_transport.c
- struct
- usb_gamepad_check.py
- status_led.c
- dongle_catalog_address_is_valid
- usb_hid_check.py
- usb_gamepad.c
- bumble_stress_test.py
- with
- run_dualsense
- output_profile_test.c
- with
- hfp_ag.c
- usb_gamepad_backend_test.c
- bl616_pt_check.py
- mic_pipeline.c
- app.mjs
- usb_profiles.c
- deploy-pages.yml
- status_led.c
- dualsense_haptics.c
- settings_store.c
- steps
- usb_ota_task
- usb_ota_service.c
- dongle_usb_ota_service_start
- disconnected
- pathlib
- ds_lock
- build_web_pages.mjs
- publish-nightly
- find_peer
- a2dp_packetizer.c
- force
- with
- outputs
- steps
- hid-protocol.mjs
- env
- firmware-build
- host-tests
- make_handlers
- refreshAll
- audio_stream.c
- dualsense.c
- uart_monitor.py
- RepoConfigTests
- deepseek_runner.py
- make_handlers
- publish-nightly
- dongle_usb_audio_streaming
- usbd_audio_open
- usb_audio.c
- main
- argparse
- unittest
- address_out
- test_usb_audio_check.py
- string
- Path
- build_request_payload
- hfp_ag_sync_mic_state
- bluetooth_storage.c
- BumbleStressTestUnitTests
- dualsense_audio.c
- _FakeHttpResponse
- test_m62_flash_plan.py

## God Nodes (most connected - your core abstractions)
1. `usb_ota_task()` - 46 edges
2. `radio_task()` - 36 edges
3. `HidPort` - 35 edges
4. `HardwareTestRunner` - 34 edges
5. `_request()` - 27 edges
6. `disconnect_targets()` - 24 edges
7. `compute_radio_deltas()` - 23 edges
8. `read_radio_state_retry()` - 22 edges
9. `evaluate_audio_metrics()` - 21 edges
10. `play_tone_on_dongle()` - 21 edges

## Surprising Connections (you probably didn't know these)
- `a2dp_open_media_cb()` --calls--> `dongle_a2dp_source_media_connected()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c
- `a2dp_sig_recv()` --calls--> `dongle_a2dp_source_recv_signal()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c
- `main()` --calls--> `xTaskCreate()`  [INFERRED]
  firmware/main.c → tests/usb_gamepad_backend_test.c
- `a2dp_sig_connected()` --calls--> `dongle_a2dp_source_connect()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c
- `radio_task()` --calls--> `dongle_a2dp_source_connect()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c

## Import Cycles
- None detected.

## Communities (93 total, 26 thin omitted)

### Community 0 - "a2dp_source.c"
Cohesion: 0.14
Nodes (35): dongle_a2dp_remote_sep_t, dongle_a2dp_source_callbacks_t, dongle_a2dp_source_t, build_codec_config(), classify_codec(), codec_for_local_seid(), dongle_a2dp_source_close(), dongle_a2dp_source_connect() (+27 more)

### Community 1 - "protocol.mjs"
Cohesion: 0.13
Nodes (29): capabilityNames(), handleApplyProfile(), refreshMetricsAndDiag(), renderOverviewAndProfile(), requestOptional(), resetSnapshot(), AUDIO_CODEC, audioCodecLabel() (+21 more)

### Community 2 - "usb_audio_check.py"
Cohesion: 0.16
Nodes (13): build_sine_tone_pcm(), analyze_pcm16_mono(), analyze_sbc_rtp_packet(), _dongle_vid_pid_tags(), _find_windows_wave_device(), find_windows_wavein_device(), find_windows_waveout_device(), main() (+5 more)

### Community 3 - "windows.ps1"
Cohesion: 0.14
Nodes (41): ConvertFrom-JUnitXml(), ConvertTo-NormalizedPathForCompare(), Find-BouffaloSdkBase(), Find-CMakeTools(), Find-CommandExe(), Find-FirmwareTools(), Find-FirstExistingFile(), Find-HostCompilerInfo() (+33 more)

### Community 4 - "bluetooth.c"
Cohesion: 0.04
Nodes (30): a2dp_open_media_cb(), a2dp_send_l2cap(), a2dp_sig_recv(), a2dp_sig_send_cb(), configure_packet_type(), configure_qos(), configure_supervision_timeout(), dongle_bluetooth_active_audio_codec() (+22 more)

### Community 5 - "usb_hid_transport.c"
Cohesion: 0.13
Nodes (27): dongle_usb_hid_get_feature(), dongle_usb_hid_reply(), dongle_usb_hid_reply_seen(), dongle_usb_hid_reset(), dongle_usb_hid_set_feature(), dongle_usb_hid_take(), lock(), unlock() (+19 more)

### Community 6 - "struct"
Cohesion: 0.14
Nodes (13): FakeDevice, make_test_image(), UsbOtaTests, decode_feature(), decode_frame(), encode_frame(), main(), probe() (+5 more)

### Community 7 - "usb_gamepad_check.py"
Cohesion: 0.12
Nodes (14): UsbGamepadCheckTests, check_gamepads(), wait_for(), check_gamepads_windows(), arm_read(), wait_for(), check_tick_rate(), find_windows_gamepads() (+6 more)

### Community 8 - "status_led.c"
Cohesion: 0.23
Nodes (5): dongle_status_led_set_ota(), dongle_status_led_start(), set_rgb_channel_enabled(), set_rgb_mask(), status_led_task()

### Community 9 - "dongle_catalog_address_is_valid"
Cohesion: 0.18
Nodes (21): load_blocklist(), load_prefs(), save_blocklist(), save_prefs(), dongle_codec_crc32(), dongle_codec_read_le32(), dongle_codec_write_le32(), blocklist_is_valid() (+13 more)

### Community 10 - "usb_hid_check.py"
Cohesion: 0.16
Nodes (23): _request(), block_device(), decode_blocklist(), decode_dualsense_metrics(), decode_mic_state(), decode_profile_state(), find_windows_hid_devices(), _format_mac_le() (+15 more)

### Community 11 - "usb_gamepad.c"
Cohesion: 0.12
Nodes (25): dongle_bluetooth_local_address(), active_gamepad_count(), dongle_usb_gamepad_diagnostics(), dongle_usb_gamepad_generic_descriptor(), dongle_usb_gamepad_sink(), dongle_usb_gamepad_test(), ds_poll_min_gap_ticks(), ds_sensor_ts_step() (+17 more)

### Community 12 - "bumble_stress_test.py"
Cohesion: 0.10
Nodes (32): radio_state(), build_music_like_pcm(), BumbleProcess, compute_radio_deltas(), disconnect_targets(), evaluate_audio_metrics(), evaluate_controller_metrics(), evaluate_heap_stability() (+24 more)

### Community 13 - "with"
Cohesion: 0.06
Nodes (37): concurrency, cancel-in-progress, group, name, runs-on, steps, name, runs-on (+29 more)

### Community 14 - "run_dualsense"
Cohesion: 0.11
Nodes (17): build_feature_report(), build_input_report_31(), ds_crc32(), DualSenseTelemetry, main(), make_hid_sdp_records(), parse_args(), run_dualsense() (+9 more)

### Community 15 - "output_profile_test.c"
Cohesion: 0.23
Nodes (17): axis12(), dongle_output_encode(), dongle_switch_reply(), le16(), stick(), stick12(), main(), read_le16_signed() (+9 more)

### Community 16 - "with"
Cohesion: 0.06
Nodes (37): GH_TOKEN, name, runs-on, steps, name, runs-on, steps, jobs (+29 more)

### Community 17 - "hfp_ag.c"
Cohesion: 0.30
Nodes (9): dongle_hfp_ag_feed(), dongle_hfp_ag_request_codec(), emit_str(), handle_line(), parse_codec_list(), parse_uint(), starts_with_ci(), main() (+1 more)

### Community 18 - "usb_gamepad_backend_test.c"
Cohesion: 0.08
Nodes (22): dongle_usb_audio_event(), dongle_usb_gamepad_dualsense_raw(), dongle_usb_gamepad_event(), dongle_usb_gamepad_submit_dualsense(), gamepad_complete(), notify_ota_task(), usb_ota_event_handler(), assert_fifo_exclusivity() (+14 more)

### Community 19 - "bl616_pt_check.py"
Cohesion: 0.22
Nodes (8): _decode_name(), _extract_active_fw(), format_report(), _infer_base_offset(), inspect_dump(), main(), _parse_int_auto(), parse_table()

### Community 20 - "mic_pipeline.c"
Cohesion: 0.14
Nodes (19): dongle_mic_pipeline_desired_ds_slot(), dongle_mic_pipeline_desired_hfp_sco(), dongle_mic_pipeline_feed_dualsense_opus(), dongle_mic_pipeline_init(), dongle_mic_pipeline_metrics(), dongle_mic_pipeline_set_source(), drain_opus_ring(), drain_sco_ring() (+11 more)

### Community 21 - "app.mjs"
Cohesion: 0.14
Nodes (32): activateTab(), applyTheme(), disconnectClient(), discoveryEntries, elements, formatRumbleGainLabel(), handleAbortOta(), handleApplyMicSource() (+24 more)

### Community 22 - "usb_profiles.c"
Cohesion: 0.14
Nodes (29): dongle_bluetooth_set_audio_codec(), usb_ota_config_descriptor_callback(), usb_ota_other_speed_descriptor_callback(), apply_device_identity(), dongle_usb_profile_activate(), dongle_usb_profile_complete(), dongle_usb_profile_config(), dongle_usb_profile_gamepad_count() (+21 more)

### Community 23 - "deploy-pages.yml"
Cohesion: 0.07
Nodes (31): runs-on, steps, concurrency, cancel-in-progress, group, environment, needs, runs-on (+23 more)

### Community 24 - "status_led.c"
Cohesion: 0.17
Nodes (5): dongle_log_runtime_stats(), main(), vApplicationStackOverflowHook(), vAssertCalled(), vAssertCalledAt()

### Community 25 - "dualsense_haptics.c"
Cohesion: 0.31
Nodes (11): dongle_usb_audio_get_rumble_gain(), abs_diff_u8(), abs_s16_le(), dongle_ds_haptics_get_gain(), dongle_ds_haptics_init(), dongle_ds_haptics_process_4ch(), dongle_ds_haptics_reset(), dongle_ds_haptics_set_gain() (+3 more)

### Community 26 - "settings_store.c"
Cohesion: 0.08
Nodes (34): dongle_app_task(), dongle_settings_store_close(), dongle_settings_store_init(), dongle_settings_store_load(), dongle_settings_store_save(), partition_state(), store_give(), store_take() (+26 more)

### Community 27 - "steps"
Cohesion: 0.08
Nodes (23): default, description, required, description, inputs, board, out-dir, name (+15 more)

### Community 28 - "usb_ota_task"
Cohesion: 0.17
Nodes (25): dongle_bluetooth_ota_is_suspended(), dongle_bluetooth_ready(), dongle_bluetooth_set_ota_suspended(), dongle_mic_pipeline_ota_is_suspended(), dongle_mic_pipeline_set_ota_suspended(), dongle_usb_audio_ota_is_suspended(), dongle_usb_audio_set_ota_suspended(), dongle_usb_gamepad_ota_is_suspended() (+17 more)

### Community 30 - "usb_ota_service.c"
Cohesion: 0.13
Nodes (9): package_header_is_valid(), packet_checksum(), read_frame(), read_u16_le(), read_u32_le(), usb_ota_device_descriptor_callback(), usb_read_byte(), usb_read_exact() (+1 more)

### Community 31 - "dongle_usb_ota_service_start"
Cohesion: 0.20
Nodes (13): dongle_bluetooth_set_rumble_gain(), dongle_usb_audio_attach(), dongle_usb_audio_attach_headphone(), dongle_usb_audio_register(), dongle_usb_audio_set_rumble_gain(), dongle_usb_gamepad_attach(), dongle_usb_gamepad_register(), attach_usb_stack() (+5 more)

### Community 32 - "disconnected"
Cohesion: 0.29
Nodes (11): a2dp_on_controller_coex_changed(), channel_disconnected(), connected_controllers_locked(), disconnected(), dongle_bluetooth_connected(), dongle_bluetooth_connected_devices(), input_connected(), release_sco_active_conn() (+3 more)

### Community 33 - "pathlib"
Cohesion: 0.22
Nodes (3): Bl616PtCheckTests, _build_bfpt_table(), _build_dual_8k_dump()

### Community 34 - "ds_lock"
Cohesion: 0.36
Nodes (11): dongle_bluetooth_dualsense_feature(), dongle_bluetooth_dualsense_mic_active(), dongle_bluetooth_send_dualsense_audio_haptics(), dongle_bluetooth_send_dualsense_feature(), dongle_bluetooth_send_dualsense_output_ex(), ds_lock(), ds_now_ticks(), ds_unlock() (+3 more)

### Community 35 - "build_web_pages.mjs"
Cohesion: 0.16
Nodes (11): buildWebPages(), DEFAULT_OUT_DIR, DEFAULT_SOURCE_DIR, isInsideDir(), isSamePath(), REPO_ROOT, rewriteHtmlRefs(), rewriteJsRefs() (+3 more)

### Community 36 - "publish-nightly"
Cohesion: 0.25
Nodes (7): concurrency, cancel-in-progress, group, jobs, name, permissions, contents

### Community 37 - "find_peer"
Cohesion: 0.22
Nodes (8): a2dp_media_connected(), a2dp_sig_connected(), accept_control(), accept_input(), avdtp_l2cap_accept(), effective_a2dp_codec(), find_peer(), hfp_server_accept()

### Community 38 - "a2dp_packetizer.c"
Cohesion: 0.12
Nodes (22): dongle_a2dp_encoder_close(), dongle_a2dp_encoder_encode(), dongle_a2dp_encoder_frame_samples(), dongle_a2dp_encoder_on_tx_congestion(), dongle_a2dp_encoder_on_tx_healthy(), dongle_a2dp_encoder_open(), dongle_a2dp_encoder_set_controller_active(), audio_task() (+14 more)

### Community 39 - "force"
Cohesion: 0.20
Nodes (10): default, description, required, type, force, on, schedule, workflow_dispatch (+2 more)

### Community 40 - "with"
Cohesion: 0.20
Nodes (10): with, board, fetch-depth, name, node-version, out-dir, path, python-version (+2 more)

### Community 41 - "outputs"
Cohesion: 0.25
Nodes (8): name, outputs, runs-on, check-changes, head_sha, prev_sha, short_sha, should_build

### Community 42 - "steps"
Cohesion: 0.43
Nodes (8): steps, steps, steps, steps, id, name, run, uses

### Community 43 - "hid-protocol.mjs"
Cohesion: 0.08
Nodes (23): Device, feature(), connectInteractive(), openClient(), tryAutoReconnectHid(), decodeHidReply(), delay(), encodeHidFragments() (+15 more)

### Community 44 - "env"
Cohesion: 0.40
Nodes (5): GH_TOKEN, HEAD_SHA, PREV_SHA, SHORT_SHA, env

### Community 45 - "firmware-build"
Cohesion: 0.40
Nodes (5): if, name, needs, runs-on, firmware-build

### Community 46 - "host-tests"
Cohesion: 0.40
Nodes (5): if, name, needs, runs-on, host-tests

### Community 48 - "make_handlers"
Cohesion: 0.16
Nodes (8): build_codec_capabilities(), main(), parse_args(), run_sink(), _disable_scan(), on_avdtp_connection(), on_connection(), StreamTelemetry

### Community 49 - "refreshAll"
Cohesion: 0.29
Nodes (20): appendLog(), handleBlockAddress(), handleDisconnectAddress(), handlePairDevice(), handleRemoveAudio(), handleRemoveSlot(), handleSelectSlot(), handleUnblockAddress() (+12 more)

### Community 50 - "audio_stream.c"
Cohesion: 0.22
Nodes (12): copy_from_ring(), copy_into_ring(), dongle_audio_format_is_supported(), dongle_audio_sbc_rtp_timestamp(), dongle_audio_stream_init(), dongle_audio_stream_read(), dongle_audio_stream_write(), main() (+4 more)

### Community 51 - "dualsense.c"
Cohesion: 0.17
Nodes (25): dongle_dualsense_bt_feature_to_usb(), dongle_dualsense_bt_to_usb_input(), dongle_dualsense_bt_unlock_leds(), dongle_dualsense_crc32(), dongle_dualsense_feature_size(), dongle_dualsense_from_switch_rumble(), dongle_dualsense_from_xinput_output(), dongle_dualsense_input() (+17 more)

### Community 52 - "uart_monitor.py"
Cohesion: 0.14
Nodes (4): UartMonitorTest, UartCapture, main(), open_uart()

### Community 53 - "RepoConfigTests"
Cohesion: 0.21
Nodes (3): _parse_jobs(), _read(), RepoConfigTests

### Community 54 - "deepseek_runner.py"
Cohesion: 0.17
Nodes (5): build_arg_parser(), capture_git_diff(), invoke_deepseek_api(), _redact_secret(), _resolve_git_executable()

### Community 55 - "make_handlers"
Cohesion: 0.22
Nodes (11): classify_configured_codec(), make_handlers(), _abrupt_disconnect_after(), on_config(), on_rtp_open(), on_start(), _remote_seid(), _rx_jitter_loop() (+3 more)

### Community 56 - "publish-nightly"
Cohesion: 0.40
Nodes (5): publish-nightly, if, name, needs, runs-on

### Community 57 - "dongle_usb_audio_streaming"
Cohesion: 0.33
Nodes (6): a2dp_media_disconnected(), a2dp_on_state_cb(), a2dp_sig_disconnected(), dongle_usb_audio_streaming(), dongle_a2dp_stream_state_t, mock_on_state()

### Community 58 - "usbd_audio_open"
Cohesion: 0.24
Nodes (12): dongle_bluetooth_set_usb_sample_rate(), audio_received(), usbd_audio_close(), usbd_audio_get_sampling_freq(), usbd_audio_open(), usbd_audio_set_sampling_freq(), usb_write(), dongle_usb_profile_dualsense_split_audio() (+4 more)

### Community 59 - "usb_audio.c"
Cohesion: 0.24
Nodes (6): dongle_bluetooth_dualsense_headset_plugged(), db_to_q15_gain(), ds_audio_received(), ds_audio_task(), fill_mic_frame(), mic_sent()

### Community 62 - "main"
Cohesion: 0.20
Nodes (5): DeepSeekRunnerTests, _fake_urlopen(), load_dotenv_values(), main(), parse_review_verdict()

### Community 63 - "argparse"
Cohesion: 0.16
Nodes (11): FakeDevice, make_state(), UsbDeviceCheckTests, address(), format_address(), main(), check_device(), ControllerState (+3 more)

### Community 65 - "unittest"
Cohesion: 0.18
Nodes (3): HidCheckTests, feature_fragments(), _resolve_windows_mgmt_path()

### Community 66 - "address_out"
Cohesion: 0.08
Nodes (30): a2dp_on_error_cb(), address_out(), audio_failure(), avrcp_chain(), channel_peer(), configure_page_scan_activity(), connected(), control_connected() (+22 more)

### Community 72 - "Path"
Cohesion: 0.47
Nodes (4): build_user_prompt(), _forbidden_input_reason(), _format_numbered_file(), _read_text_input()

### Community 75 - "build_request_payload"
Cohesion: 0.25
Nodes (3): build_request_payload(), normalize_reasoning_effort(), role_system_prompt()

### Community 77 - "hfp_ag_sync_mic_state"
Cohesion: 0.38
Nodes (7): hfp_ag_reset_state(), hfp_ag_sync_mic_state(), hfp_dlc_connected_cb(), hfp_dlc_disconnected_cb(), hfp_dlc_recv_cb(), hfp_rfcomm_tx(), dongle_hfp_ag_init()

### Community 78 - "bluetooth_storage.c"
Cohesion: 0.27
Nodes (6): dongle_bluetooth_storage_bind(), path_for(), __wrap_easyflash_init(), __wrap_ef_del_env(), __wrap_ef_get_env_blob_offset(), __wrap_ef_set_env_blob()

### Community 80 - "dualsense_audio.c"
Cohesion: 0.35
Nodes (7): clamp_s16(), clamp_s8(), dongle_ds_audio_build_report_39(), dongle_ds_audio_decimate_haptics(), dongle_ds_audio_resample_512_480(), main(), read_le32()

## Knowledge Gaps
- **26 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `radio_task()` connect `address_out` to `disconnected`, `a2dp_source.c`, `ds_lock`, `bluetooth.c`, `find_peer`, `hfp_ag_sync_mic_state`, `hfp_ag.c`, `usb_gamepad_backend_test.c`, `dualsense.c`, `mic_pipeline.c`, `dongle_usb_audio_streaming`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Are the 31 inferred relationships involving `usb_ota_task()` (e.g. with `dongle_log_runtime_stats()` and `dongle_bluetooth_audio_metrics()`) actually correct?**
  _`usb_ota_task()` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Should `a2dp_source.c` be split into smaller, more focused modules?**
  _Cohesion score 0.13842746400885936 - nodes in this community are weakly interconnected._
- **Why does `usb_ota_task()` connect `usb_ota_task` to `disconnected`, `address_out`, `bluetooth.c`, `usb_hid_transport.c`, `usbd_audio_open`, `dongle_catalog_address_is_valid`, `usb_gamepad.c`, `mic_pipeline.c`, `usb_profiles.c`, `status_led.c`, `dualsense_haptics.c`, `settings_store.c`, `usb_ota_service.c`, `dongle_usb_ota_service_start`?**
  _High betweenness centrality (0.015) - this node is a cross-community bridge._
- **Are the 19 inferred relationships involving `radio_task()` (e.g. with `dongle_mic_pipeline_desired_ds_slot()` and `dongle_mic_pipeline_desired_hfp_sco()`) actually correct?**
  _`radio_task()` has 19 INFERRED edges - model-reasoned connections that need verification._
- **Should `protocol.mjs` be split into smaller, more focused modules?**
  _Cohesion score 0.12903225806451613 - nodes in this community are weakly interconnected._
- **Should `windows.ps1` be split into smaller, more focused modules?**
  _Cohesion score 0.1406423034330011 - nodes in this community are weakly interconnected._