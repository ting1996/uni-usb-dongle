# Graph Report - uni-usb-dongle  (2026-12-02)

## Corpus Check
- 119 files · ~120,553 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: (none) 8, .bin 3, .ota 3)

## Summary
- 1555 nodes · 3830 edges · 95 communities (69 shown, 26 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 530 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `9b9b92ff`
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
- audio_stream.c
- usb_ota_service.c
- usb_hid_check.py
- usb_gamepad.c
- bumble_stress_test.py
- with
- on_int_channel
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
- dongle_catalog_address_is_valid
- prefs_codec.c
- dongle_usb_ota_service_start
- dongle_usb_ota_decode
- ds_lock
- build_web_pages.mjs
- publish-nightly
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
- find_peer
- dualsense.c
- test_bl616_pt_check.py
- RepoConfigTests
- deepseek_runner.py
- gamepad_task
- publish-nightly
- usbd_audio_open
- usb_ota_service.c
- suspend_other_tasks_for_ota
- main
- argparse
- UartCapture
- radio_task
- Path
- string
- dongle_usb_ota_service_start
- build_request_payload
- run_dualsense
- hfp_ag_sync_mic_state
- bluetooth_storage.c
- BumbleStressTestUnitTests
- dualsense_audio.c
- run_sink
- a2dp_source_test.c
- StreamTelemetry
- UsbAudioCheckTests
- usb_audio.c
- _FakeHttpResponse
- test_m62_flash_plan.py

## God Nodes (most connected - your core abstractions)
1. `usb_ota_task()` - 46 edges
2. `radio_task()` - 35 edges
3. `HidPort` - 29 edges
4. `_request()` - 27 edges
5. `wireEvents()` - 21 edges
6. `dongle_a2dp_source_t` - 21 edges
7. `HardwareTestRunner` - 20 edges
8. `main()` - 20 edges
9. `main()` - 19 edges
10. `refreshAll()` - 19 edges

## Surprising Connections (you probably didn't know these)
- `a2dp_open_media_cb()` --calls--> `dongle_a2dp_source_media_connected()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c
- `a2dp_sig_recv()` --calls--> `dongle_a2dp_source_recv_signal()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c
- `dongle_usb_gamepad_attach()` --calls--> `usbd_hid_init_intf()`  [INFERRED]
  firmware/src/usb_gamepad.c → tests/usb_gamepad_backend_test.c
- `main()` --calls--> `xTaskCreate()`  [INFERRED]
  firmware/main.c → tests/usb_gamepad_backend_test.c
- `dongle_usb_audio_streaming()` --calls--> `vTaskNotifyGiveFromISR()`  [INFERRED]
  firmware/src/usb_audio.c → tests/usb_gamepad_backend_test.c

## Import Cycles
- None detected.

## Communities (95 total, 26 thin omitted)

### Community 0 - "a2dp_source.c"
Cohesion: 0.16
Nodes (35): dongle_a2dp_remote_sep_t, dongle_a2dp_source_callbacks_t, dongle_a2dp_source_t, build_codec_config(), classify_codec(), codec_for_local_seid(), dongle_a2dp_source_close(), dongle_a2dp_source_connect() (+27 more)

### Community 1 - "protocol.mjs"
Cohesion: 0.13
Nodes (29): capabilityNames(), handleApplyProfile(), refreshMetricsAndDiag(), renderOverviewAndProfile(), requestOptional(), resetSnapshot(), AUDIO_CODEC, audioCodecLabel() (+21 more)

### Community 2 - "usb_audio_check.py"
Cohesion: 0.11
Nodes (20): build_sine_tone_pcm(), play_tone_on_dongle(), play_tone_stream_windows(), resolve_python_exe(), rts_reset_dongle(), scan_uart_anomalies(), wait_for_waveout_device(), analyze_pcm16_mono() (+12 more)

### Community 3 - "windows.ps1"
Cohesion: 0.14
Nodes (41): ConvertFrom-JUnitXml(), ConvertTo-NormalizedPathForCompare(), Find-BouffaloSdkBase(), Find-CMakeTools(), Find-CommandExe(), Find-FirmwareTools(), Find-FirstExistingFile(), Find-HostCompilerInfo() (+33 more)

### Community 4 - "bluetooth.c"
Cohesion: 0.05
Nodes (20): a2dp_open_media_cb(), a2dp_send_l2cap(), a2dp_sig_recv(), a2dp_sig_send_cb(), configure_packet_type(), configure_qos(), configure_supervision_timeout(), connected_controllers_locked() (+12 more)

### Community 5 - "usb_hid_transport.c"
Cohesion: 0.25
Nodes (15): dongle_usb_hid_get_feature(), dongle_usb_hid_reply(), dongle_usb_hid_reply_seen(), dongle_usb_hid_reset(), dongle_usb_hid_set_feature(), dongle_usb_hid_take(), lock(), unlock() (+7 more)

### Community 6 - "struct"
Cohesion: 0.12
Nodes (14): FakeDevice, make_test_image(), UsbOtaTests, decode_feature(), feature_fragments(), decode_frame(), encode_frame(), main() (+6 more)

### Community 7 - "usb_gamepad_check.py"
Cohesion: 0.12
Nodes (14): UsbGamepadCheckTests, check_gamepads(), wait_for(), check_gamepads_windows(), arm_read(), wait_for(), check_tick_rate(), find_windows_gamepads() (+6 more)

### Community 8 - "audio_stream.c"
Cohesion: 0.22
Nodes (12): copy_from_ring(), copy_into_ring(), dongle_audio_format_is_supported(), dongle_audio_sbc_rtp_timestamp(), dongle_audio_stream_init(), dongle_audio_stream_read(), dongle_audio_stream_write(), main() (+4 more)

### Community 9 - "usb_ota_service.c"
Cohesion: 0.14
Nodes (23): avrcp_chain(), dongle_bluetooth_active_audio_codec(), dongle_bluetooth_audio_metrics(), dongle_bluetooth_command(), dongle_bluetooth_ready(), dongle_usb_audio_is_streaming(), dongle_usb_audio_metrics(), abort_session() (+15 more)

### Community 10 - "usb_hid_check.py"
Cohesion: 0.12
Nodes (26): HidCheckTests, _request(), block_device(), decode_blocklist(), decode_dualsense_metrics(), decode_mic_state(), decode_profile_state(), find_windows_hid_devices() (+18 more)

### Community 11 - "usb_gamepad.c"
Cohesion: 0.18
Nodes (19): dongle_bluetooth_local_address(), active_gamepad_count(), dongle_usb_gamepad_diagnostics(), dongle_usb_gamepad_dualsense_raw(), dongle_usb_gamepad_sink(), dongle_usb_gamepad_test(), gamepad_out_complete(), put_le16() (+11 more)

### Community 12 - "bumble_stress_test.py"
Cohesion: 0.13
Nodes (14): radio_state(), BumbleProcess, compute_radio_deltas(), disconnect_targets(), evaluate_audio_metrics(), evaluate_controller_metrics(), HardwareTestRunner, _on_soak_progress() (+6 more)

### Community 13 - "with"
Cohesion: 0.06
Nodes (37): concurrency, cancel-in-progress, group, name, runs-on, steps, name, runs-on (+29 more)

### Community 14 - "on_int_channel"
Cohesion: 0.23
Nodes (11): build_feature_report(), build_input_report_31(), ds_crc32(), _disable_scan(), on_ctrl_channel(), on_open(), on_sdu(), on_int_channel() (+3 more)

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
Cohesion: 0.10
Nodes (12): main(), assert_fifo_exclusivity(), complete_both(), deliver_out(), dongle_usb_profile(), dongle_usb_profile_dualsense_poll_rate(), dongle_usb_profile_gamepad_out_ep(), poll_at() (+4 more)

### Community 19 - "bl616_pt_check.py"
Cohesion: 0.16
Nodes (11): _decode_name(), _extract_active_fw(), format_report(), _infer_base_offset(), inspect_dump(), main(), _parse_int_auto(), parse_table() (+3 more)

### Community 20 - "mic_pipeline.c"
Cohesion: 0.13
Nodes (20): dongle_mic_pipeline_desired_ds_slot(), dongle_mic_pipeline_desired_hfp_sco(), dongle_mic_pipeline_feed_dualsense_opus(), dongle_mic_pipeline_init(), dongle_mic_pipeline_metrics(), dongle_mic_pipeline_set_source(), drain_opus_ring(), drain_sco_ring() (+12 more)

### Community 21 - "app.mjs"
Cohesion: 0.14
Nodes (32): activateTab(), applyTheme(), disconnectClient(), discoveryEntries, elements, formatRumbleGainLabel(), handleAbortOta(), handleApplyMicSource() (+24 more)

### Community 22 - "usb_profiles.c"
Cohesion: 0.17
Nodes (26): dongle_bluetooth_set_audio_codec(), dongle_usb_gamepad_generic_descriptor(), usb_ota_config_descriptor_callback(), usb_ota_other_speed_descriptor_callback(), apply_device_identity(), dongle_usb_profile_activate(), dongle_usb_profile_complete(), dongle_usb_profile_config() (+18 more)

### Community 23 - "deploy-pages.yml"
Cohesion: 0.07
Nodes (31): runs-on, steps, concurrency, cancel-in-progress, group, environment, needs, runs-on (+23 more)

### Community 24 - "status_led.c"
Cohesion: 0.10
Nodes (9): dongle_log_runtime_stats(), vApplicationStackOverflowHook(), vAssertCalled(), vAssertCalledAt(), dongle_status_led_set_ota(), dongle_status_led_start(), set_rgb_channel_enabled(), set_rgb_mask() (+1 more)

### Community 25 - "dualsense_haptics.c"
Cohesion: 0.21
Nodes (14): dongle_usb_audio_get_rumble_gain(), dongle_usb_audio_register(), dongle_usb_audio_set_rumble_gain(), abs_diff_u8(), abs_s16_le(), dongle_ds_haptics_get_gain(), dongle_ds_haptics_init(), dongle_ds_haptics_process_4ch() (+6 more)

### Community 26 - "settings_store.c"
Cohesion: 0.08
Nodes (34): dongle_app_task(), dongle_settings_store_close(), dongle_settings_store_init(), dongle_settings_store_load(), dongle_settings_store_save(), partition_state(), store_give(), store_take() (+26 more)

### Community 27 - "steps"
Cohesion: 0.08
Nodes (23): default, description, required, description, inputs, board, out-dir, name (+15 more)

### Community 28 - "dongle_catalog_address_is_valid"
Cohesion: 0.40
Nodes (11): load_blocklist(), save_blocklist(), blocklist_is_valid(), dongle_blocklist_add(), dongle_blocklist_contains(), dongle_blocklist_decode(), dongle_blocklist_encode(), dongle_blocklist_init() (+3 more)

### Community 30 - "prefs_codec.c"
Cohesion: 0.30
Nodes (10): load_prefs(), save_prefs(), dongle_codec_crc32(), dongle_codec_read_le32(), dongle_codec_write_le32(), dongle_prefs_decode(), dongle_prefs_encode(), dongle_prefs_init_defaults() (+2 more)

### Community 31 - "dongle_usb_ota_service_start"
Cohesion: 0.31
Nodes (9): dongle_usb_audio_attach(), dongle_usb_audio_attach_headphone(), dongle_usb_gamepad_attach(), dongle_usb_gamepad_register(), attach_usb_stack(), usb_ota_string_descriptor_callback(), dongle_usb_profile(), usbd_add_endpoint() (+1 more)

### Community 33 - "dongle_usb_ota_decode"
Cohesion: 0.26
Nodes (12): crc32_update(), dongle_usb_ota_decode(), dongle_usb_ota_encode(), frame_checksum(), read_u16_le(), read_u32_le(), write_u16_le(), write_u32_le() (+4 more)

### Community 34 - "ds_lock"
Cohesion: 0.17
Nodes (19): dongle_bluetooth_dualsense_feature(), dongle_bluetooth_dualsense_metrics(), dongle_bluetooth_dualsense_mic_active(), dongle_bluetooth_send_dualsense_audio_haptics(), dongle_bluetooth_send_dualsense_feature(), dongle_bluetooth_send_dualsense_output(), dongle_bluetooth_send_dualsense_output_ex(), dongle_bluetooth_set_dualsense_audio_mute() (+11 more)

### Community 35 - "build_web_pages.mjs"
Cohesion: 0.16
Nodes (11): buildWebPages(), DEFAULT_OUT_DIR, DEFAULT_SOURCE_DIR, isInsideDir(), isSamePath(), REPO_ROOT, rewriteHtmlRefs(), rewriteJsRefs() (+3 more)

### Community 36 - "publish-nightly"
Cohesion: 0.25
Nodes (7): concurrency, cancel-in-progress, group, jobs, name, permissions, contents

### Community 38 - "a2dp_packetizer.c"
Cohesion: 0.12
Nodes (21): dongle_a2dp_encoder_close(), dongle_a2dp_encoder_encode(), dongle_a2dp_encoder_frame_samples(), dongle_a2dp_encoder_on_tx_congestion(), dongle_a2dp_encoder_open(), dongle_a2dp_encoder_set_controller_active(), audio_task(), bw_write_bits() (+13 more)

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
Cohesion: 0.20
Nodes (6): classify_configured_codec(), _disable_scan(), on_avdtp_connection(), make_handlers(), on_config(), on_start()

### Community 49 - "refreshAll"
Cohesion: 0.29
Nodes (20): appendLog(), handleBlockAddress(), handleDisconnectAddress(), handlePairDevice(), handleRemoveAudio(), handleRemoveSlot(), handleSelectSlot(), handleUnblockAddress() (+12 more)

### Community 50 - "find_peer"
Cohesion: 0.14
Nodes (20): a2dp_media_connected(), a2dp_media_disconnected(), a2dp_on_controller_coex_changed(), a2dp_sig_connected(), a2dp_sig_disconnected(), accept_control(), accept_input(), avdtp_l2cap_accept() (+12 more)

### Community 51 - "dualsense.c"
Cohesion: 0.18
Nodes (24): dongle_dualsense_bt_feature_to_usb(), dongle_dualsense_bt_to_usb_input(), dongle_dualsense_bt_unlock_leds(), dongle_dualsense_crc32(), dongle_dualsense_feature_size(), dongle_dualsense_from_switch_rumble(), dongle_dualsense_from_xinput_output(), dongle_dualsense_input() (+16 more)

### Community 52 - "test_bl616_pt_check.py"
Cohesion: 0.14
Nodes (6): Bl616PtCheckTests, _build_bfpt_table(), _build_dual_8k_dump(), UartMonitorTest, main(), open_uart()

### Community 53 - "RepoConfigTests"
Cohesion: 0.21
Nodes (3): _parse_jobs(), _read(), RepoConfigTests

### Community 54 - "deepseek_runner.py"
Cohesion: 0.16
Nodes (5): build_arg_parser(), capture_git_diff(), invoke_deepseek_api(), _redact_secret(), _resolve_git_executable()

### Community 55 - "gamepad_task"
Cohesion: 0.24
Nodes (9): ds_poll_min_gap_ticks(), ds_sensor_ts_step(), encode_gamepad_report(), encode_gamepad_report_snapshot(), fifo_is_empty(), gamepad_complete(), gamepad_task(), out_fifo_bytes() (+1 more)

### Community 56 - "publish-nightly"
Cohesion: 0.40
Nodes (5): publish-nightly, if, name, needs, runs-on

### Community 57 - "usbd_audio_open"
Cohesion: 0.14
Nodes (22): dongle_bluetooth_set_usb_sample_rate(), audio_received(), db_to_q15_gain(), dongle_usb_audio_event(), ds_audio_received(), fill_mic_frame(), mic_sent(), usbd_audio_close() (+14 more)

### Community 58 - "usb_ota_service.c"
Cohesion: 0.18
Nodes (5): package_header_is_valid(), packet_checksum(), read_u32_le(), usb_ota_device_descriptor_callback(), dongle_usb_profile_device()

### Community 59 - "suspend_other_tasks_for_ota"
Cohesion: 0.29
Nodes (14): dongle_bluetooth_ota_is_suspended(), dongle_bluetooth_set_ota_suspended(), dongle_mic_pipeline_ota_is_suspended(), dongle_mic_pipeline_set_ota_suspended(), dongle_usb_audio_ota_is_suspended(), dongle_usb_audio_set_ota_suspended(), dongle_usb_gamepad_ota_is_suspended(), dongle_usb_gamepad_set_ota_suspended() (+6 more)

### Community 62 - "main"
Cohesion: 0.24
Nodes (5): DeepSeekRunnerTests, _fake_urlopen(), load_dotenv_values(), main(), parse_review_verdict()

### Community 63 - "argparse"
Cohesion: 0.15
Nodes (11): FakeDevice, make_state(), UsbDeviceCheckTests, address(), format_address(), main(), check_device(), ControllerState (+3 more)

### Community 66 - "radio_task"
Cohesion: 0.10
Nodes (23): a2dp_on_error_cb(), address_out(), audio_failure(), configure_page_scan_activity(), connected(), disable_default_link_policy(), dongle_bluetooth_remove_audio(), dongle_bluetooth_start() (+15 more)

### Community 67 - "Path"
Cohesion: 0.24
Nodes (4): build_user_prompt(), _forbidden_input_reason(), _format_numbered_file(), _read_text_input()

### Community 71 - "string"
Cohesion: 0.20
Nodes (3): dongle_usb_profile_report_descriptor(), dongle_usb_gamepad_generic_descriptor(), xTaskGetTickCount()

### Community 72 - "dongle_usb_ota_service_start"
Cohesion: 0.22
Nodes (4): dongle_bluetooth_bind_blocklist(), dongle_bluetooth_set_rumble_gain(), dongle_bluetooth_storage_bind(), dongle_usb_ota_service_start()

### Community 75 - "build_request_payload"
Cohesion: 0.25
Nodes (3): build_request_payload(), normalize_reasoning_effort(), role_system_prompt()

### Community 76 - "run_dualsense"
Cohesion: 0.20
Nodes (6): DualSenseTelemetry, main(), make_hid_sdp_records(), parse_args(), run_dualsense(), on_connection()

### Community 77 - "hfp_ag_sync_mic_state"
Cohesion: 0.32
Nodes (8): hfp_ag_reset_state(), hfp_ag_sync_mic_state(), hfp_dlc_connected_cb(), hfp_dlc_disconnected_cb(), hfp_dlc_recv_cb(), hfp_rfcomm_tx(), dongle_mic_pipeline_set_hfp_state(), dongle_hfp_ag_init()

### Community 78 - "bluetooth_storage.c"
Cohesion: 0.36
Nodes (5): path_for(), __wrap_easyflash_init(), __wrap_ef_del_env(), __wrap_ef_get_env_blob_offset(), __wrap_ef_set_env_blob()

### Community 80 - "dualsense_audio.c"
Cohesion: 0.30
Nodes (10): dongle_bluetooth_dualsense_headset_plugged(), ds_audio_task(), clamp_s16(), clamp_s8(), dongle_ds_audio_build_report_39(), dongle_ds_audio_decimate_haptics(), dongle_ds_audio_resample_512_480(), main() (+2 more)

### Community 81 - "run_sink"
Cohesion: 0.29
Nodes (5): build_codec_capabilities(), main(), parse_args(), run_sink(), on_connection()

### Community 82 - "a2dp_source_test.c"
Cohesion: 0.29
Nodes (3): a2dp_on_state_cb(), dongle_a2dp_stream_state_t, mock_on_state()

## Knowledge Gaps
- **26 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `usb_ota_task()` connect `usb_ota_service.c` to `dongle_usb_ota_decode`, `radio_task`, `ds_lock`, `bluetooth.c`, `settings_store.c`, `usb_hid_transport.c`, `dongle_usb_ota_service_start`, `usb_gamepad.c`, `usbd_audio_open`, `mic_pipeline.c`, `usb_profiles.c`, `status_led.c`, `dualsense_haptics.c`, `usb_ota_service.c`, `suspend_other_tasks_for_ota`, `dongle_catalog_address_is_valid`, `prefs_codec.c`, `dongle_usb_ota_service_start`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Are the 31 inferred relationships involving `usb_ota_task()` (e.g. with `dongle_log_runtime_stats()` and `dongle_bluetooth_audio_metrics()`) actually correct?**
  _`usb_ota_task()` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Should `protocol.mjs` be split into smaller, more focused modules?**
  _Cohesion score 0.12903225806451613 - nodes in this community are weakly interconnected._
- **Why does `_request()` connect `usb_hid_check.py` to `usb_audio_check.py`, `struct`, `usb_gamepad_check.py`, `bumble_stress_test.py`, `argparse`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `radio_task()` (e.g. with `dongle_mic_pipeline_desired_ds_slot()` and `dongle_mic_pipeline_desired_hfp_sco()`) actually correct?**
  _`radio_task()` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Should `usb_audio_check.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10569105691056911 - nodes in this community are weakly interconnected._
- **Why does `UartCapture` connect `UartCapture` to `usb_audio_check.py`, `Path`, `bumble_stress_test.py`?**
  _High betweenness centrality (0.014) - this node is a cross-community bridge._