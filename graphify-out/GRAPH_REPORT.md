# Graph Report - uni-usb-dongle  (2026-12-04)

## Corpus Check
- 119 files · ~127,841 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: (none) 8, .bin 3, .ota 3)

## Summary
- 1603 nodes · 4107 edges · 96 communities (69 shown, 27 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 539 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `05c37b4f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- a2dp_source.c
- protocol.mjs
- FakeDevice
- windows.ps1
- bluetooth.c
- usb_hid_transport.c
- struct
- usb_gamepad_check.py
- status_led.c
- bl616_pt_check.py
- usb_hid_check.py
- usb_gamepad.c
- HardwareTestRunner
- with
- on_int_channel
- output_profile_test.c
- with
- hfp_ag.c
- usb_gamepad_backend_test.c
- usb_audio_check.py
- mic_pipeline.c
- app.mjs
- usb_profiles.c
- deploy-pages.yml
- main.c
- usb_audio.c
- settings_store.c
- steps
- usb_ota_service.c
- audio_stream.c
- fill_mic_frame
- disconnected
- ds_lock
- build_web_pages.mjs
- publish-nightly
- dongle_usb_gamepad_attach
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
- dongle_catalog_address_is_valid
- dualsense.c
- RepoConfigTests
- main
- make_handlers
- publish-nightly
- run_dualsense
- string
- dongle_usb_ota_service_start
- deepseek_runner.py
- main
- radio_task
- suspend_other_tasks_for_ota
- prefs_codec.c
- gamepad_task
- wireEvents
- uart_monitor.py
- build_request_payload
- test_usb_audio_check.py
- UartCapture
- bluetooth_storage.c
- BumbleStressTestUnitTests
- _FakeHttpResponse
- dongle_bluetooth_start
- StreamTelemetry
- ds_audio_task
- classify_configured_codec
- pathlib

## God Nodes (most connected - your core abstractions)
1. `usb_ota_task()` - 48 edges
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
- `radio_task()` --calls--> `dongle_a2dp_source_connect()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c
- `dongle_bluetooth_start()` --calls--> `dongle_a2dp_source_init()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c

## Import Cycles
- None detected.

## Communities (96 total, 27 thin omitted)

### Community 0 - "a2dp_source.c"
Cohesion: 0.12
Nodes (39): a2dp_on_state_cb(), a2dp_sig_connected(), dongle_a2dp_remote_sep_t, dongle_a2dp_source_callbacks_t, dongle_a2dp_source_t, dongle_a2dp_stream_state_t, build_codec_config(), classify_codec() (+31 more)

### Community 1 - "protocol.mjs"
Cohesion: 0.16
Nodes (21): handleApplyProfile(), resetSnapshot(), AUDIO_CODEC, audioCodecLabel(), CAPABILITY, DUALSENSE_POLL_RATE, dualsensePollRateLabel(), formatAddress() (+13 more)

### Community 2 - "FakeDevice"
Cohesion: 0.16
Nodes (11): FakeDevice, make_state(), UsbDeviceCheckTests, address(), format_address(), main(), check_device(), ControllerState (+3 more)

### Community 3 - "windows.ps1"
Cohesion: 0.14
Nodes (41): ConvertFrom-JUnitXml(), ConvertTo-NormalizedPathForCompare(), Find-BouffaloSdkBase(), Find-CMakeTools(), Find-CommandExe(), Find-FirmwareTools(), Find-FirstExistingFile(), Find-HostCompilerInfo() (+33 more)

### Community 4 - "bluetooth.c"
Cohesion: 0.05
Nodes (22): a2dp_media_connected(), a2dp_open_media_cb(), a2dp_send_l2cap(), a2dp_sig_recv(), a2dp_sig_send_cb(), accept_control(), accept_input(), avdtp_l2cap_accept() (+14 more)

### Community 5 - "usb_hid_transport.c"
Cohesion: 0.12
Nodes (27): dongle_usb_hid_get_feature(), dongle_usb_hid_reply(), dongle_usb_hid_reply_seen(), dongle_usb_hid_reset(), dongle_usb_hid_set_feature(), dongle_usb_hid_take(), lock(), unlock() (+19 more)

### Community 6 - "struct"
Cohesion: 0.14
Nodes (14): FakeDevice, make_test_image(), UsbOtaTests, decode_feature(), feature_fragments(), decode_frame(), encode_frame(), main() (+6 more)

### Community 7 - "usb_gamepad_check.py"
Cohesion: 0.13
Nodes (14): UsbGamepadCheckTests, check_gamepads(), wait_for(), check_gamepads_windows(), arm_read(), wait_for(), check_tick_rate(), find_windows_gamepads() (+6 more)

### Community 8 - "status_led.c"
Cohesion: 0.25
Nodes (6): dongle_status_led_set_ota(), dongle_status_led_start(), set_rgb_channel_enabled(), set_rgb_mask(), status_led_task(), set_ota_indicator()

### Community 9 - "bl616_pt_check.py"
Cohesion: 0.25
Nodes (8): _decode_name(), _extract_active_fw(), format_report(), _infer_base_offset(), inspect_dump(), main(), _parse_int_auto(), parse_table()

### Community 10 - "usb_hid_check.py"
Cohesion: 0.13
Nodes (25): HidCheckTests, _request(), block_device(), decode_blocklist(), decode_dualsense_metrics(), decode_mic_state(), decode_profile_state(), find_windows_hid_devices() (+17 more)

### Community 11 - "usb_gamepad.c"
Cohesion: 0.13
Nodes (25): dongle_bluetooth_local_address(), dongle_mic_pipeline_set_source(), dongle_usb_audio_event(), active_gamepad_count(), dongle_usb_gamepad_diagnostics(), dongle_usb_gamepad_dualsense_raw(), dongle_usb_gamepad_event(), dongle_usb_gamepad_generic_descriptor() (+17 more)

### Community 12 - "HardwareTestRunner"
Cohesion: 0.10
Nodes (30): radio_state(), BumbleProcess, compute_radio_deltas(), disconnect_targets(), evaluate_audio_metrics(), evaluate_controller_metrics(), evaluate_heap_stability(), HardwareTestRunner (+22 more)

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
Nodes (15): vApplicationStackOverflowHook(), ds_audio_received(), gamepad_complete(), gamepad_out_complete(), assert_fifo_exclusivity(), complete_both(), deliver_out(), dongle_usb_profile_dualsense_poll_rate() (+7 more)

### Community 19 - "usb_audio_check.py"
Cohesion: 0.13
Nodes (15): build_music_like_pcm(), build_sine_tone_pcm(), play_tone_stream_windows(), analyze_pcm16_mono(), analyze_sbc_rtp_packet(), _dongle_vid_pid_tags(), _find_windows_wave_device(), find_windows_wavein_device() (+7 more)

### Community 20 - "mic_pipeline.c"
Cohesion: 0.16
Nodes (17): dongle_mic_pipeline_desired_ds_slot(), dongle_mic_pipeline_desired_hfp_sco(), dongle_mic_pipeline_feed_dualsense_opus(), dongle_mic_pipeline_metrics(), drain_opus_ring(), drain_sco_ring(), feed_sco_msbc_chunk(), fill_sco_tx_silence() (+9 more)

### Community 21 - "app.mjs"
Cohesion: 0.12
Nodes (31): activateTab(), applyTheme(), capabilityNames(), discoveryEntries, elements, formatRumbleGainLabel(), handleApplyMicSource(), handleApplyRumbleGain() (+23 more)

### Community 22 - "usb_profiles.c"
Cohesion: 0.17
Nodes (25): dongle_bluetooth_set_usb_sample_rate(), audio_received(), dongle_usb_audio_attach(), usbd_audio_close(), usbd_audio_get_sampling_freq(), usbd_audio_open(), usbd_audio_set_sampling_freq(), usb_ota_config_descriptor_callback() (+17 more)

### Community 23 - "deploy-pages.yml"
Cohesion: 0.07
Nodes (31): runs-on, steps, concurrency, cancel-in-progress, group, environment, needs, runs-on (+23 more)

### Community 24 - "main.c"
Cohesion: 0.18
Nodes (4): dongle_log_runtime_stats(), main(), vAssertCalled(), vAssertCalledAt()

### Community 25 - "usb_audio.c"
Cohesion: 0.18
Nodes (7): dongle_a2dp_encoder_ldac_eqmid(), dongle_bluetooth_audio_metrics(), dongle_usb_audio_diagnostics(), dongle_usb_audio_last_tx_error(), dongle_usb_audio_metrics(), dongle_usb_audio_mic_write(), put32()

### Community 26 - "settings_store.c"
Cohesion: 0.08
Nodes (33): dongle_app_task(), dongle_settings_store_close(), dongle_settings_store_init(), dongle_settings_store_load(), dongle_settings_store_save(), partition_state(), store_give(), store_take() (+25 more)

### Community 27 - "steps"
Cohesion: 0.08
Nodes (23): default, description, required, description, inputs, board, out-dir, name (+15 more)

### Community 28 - "usb_ota_service.c"
Cohesion: 0.10
Nodes (26): avrcp_chain(), dongle_bluetooth_active_audio_codec(), dongle_bluetooth_command(), dongle_bluetooth_disconnect_address(), dongle_bluetooth_ready(), dongle_bluetooth_removed(), dongle_usb_audio_is_streaming(), abort_session() (+18 more)

### Community 30 - "audio_stream.c"
Cohesion: 0.11
Nodes (26): dongle_usb_audio_get_rumble_gain(), dongle_usb_audio_register(), dongle_usb_audio_set_rumble_gain(), copy_from_ring(), copy_into_ring(), dongle_audio_format_is_supported(), dongle_audio_sbc_rtp_timestamp(), dongle_audio_stream_init() (+18 more)

### Community 31 - "fill_mic_frame"
Cohesion: 0.47
Nodes (5): db_to_q15_gain(), fill_mic_frame(), mic_sent(), usb_write(), usbd_ep_start_write()

### Community 32 - "disconnected"
Cohesion: 0.26
Nodes (12): a2dp_on_controller_coex_changed(), channel_disconnected(), channel_peer(), control_connected(), disconnected(), dongle_bluetooth_connected(), effective_a2dp_codec(), input_connected() (+4 more)

### Community 34 - "ds_lock"
Cohesion: 0.18
Nodes (18): dongle_bluetooth_dualsense_feature(), dongle_bluetooth_dualsense_metrics(), dongle_bluetooth_dualsense_mic_active(), dongle_bluetooth_send_dualsense_audio_haptics(), dongle_bluetooth_send_dualsense_feature(), dongle_bluetooth_send_dualsense_output(), dongle_bluetooth_send_dualsense_output_ex(), dongle_bluetooth_set_dualsense_audio_mute() (+10 more)

### Community 35 - "build_web_pages.mjs"
Cohesion: 0.16
Nodes (11): buildWebPages(), DEFAULT_OUT_DIR, DEFAULT_SOURCE_DIR, isInsideDir(), isSamePath(), REPO_ROOT, rewriteHtmlRefs(), rewriteJsRefs() (+3 more)

### Community 36 - "publish-nightly"
Cohesion: 0.25
Nodes (7): concurrency, cancel-in-progress, group, jobs, name, permissions, contents

### Community 37 - "dongle_usb_gamepad_attach"
Cohesion: 0.27
Nodes (9): dongle_usb_audio_attach_headphone(), dongle_usb_gamepad_attach(), dongle_usb_gamepad_register(), attach_usb_stack(), usb_ota_string_descriptor_callback(), dongle_usb_profile(), usbd_add_endpoint(), usbd_add_interface() (+1 more)

### Community 38 - "a2dp_packetizer.c"
Cohesion: 0.12
Nodes (23): aac_target_bitrate(), dongle_a2dp_encoder_close(), dongle_a2dp_encoder_encode(), dongle_a2dp_encoder_frame_samples(), dongle_a2dp_encoder_on_tx_congestion(), dongle_a2dp_encoder_on_tx_healthy(), dongle_a2dp_encoder_open(), dongle_a2dp_encoder_set_controller_active() (+15 more)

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
Cohesion: 0.22
Nodes (7): build_codec_capabilities(), main(), parse_args(), run_sink(), _disable_scan(), on_avdtp_connection(), on_connection()

### Community 49 - "refreshAll"
Cohesion: 0.29
Nodes (20): appendLog(), handleBlockAddress(), handleDisconnectAddress(), handlePairDevice(), handleRemoveAudio(), handleRemoveSlot(), handleSelectSlot(), handleUnblockAddress() (+12 more)

### Community 50 - "dongle_catalog_address_is_valid"
Cohesion: 0.45
Nodes (10): load_blocklist(), blocklist_is_valid(), dongle_blocklist_add(), dongle_blocklist_contains(), dongle_blocklist_decode(), dongle_blocklist_encode(), dongle_blocklist_init(), dongle_blocklist_remove() (+2 more)

### Community 51 - "dualsense.c"
Cohesion: 0.17
Nodes (25): dongle_dualsense_bt_feature_to_usb(), dongle_dualsense_bt_to_usb_input(), dongle_dualsense_bt_unlock_leds(), dongle_dualsense_crc32(), dongle_dualsense_feature_size(), dongle_dualsense_from_ps4_output(), dongle_dualsense_from_switch_rumble(), dongle_dualsense_from_xinput_output() (+17 more)

### Community 53 - "RepoConfigTests"
Cohesion: 0.15
Nodes (4): _parse_jobs(), _read(), RepoConfigTests, normalize_reasoning_effort()

### Community 54 - "main"
Cohesion: 0.14
Nodes (17): dongle_bluetooth_set_audio_codec(), dongle_usb_profile_activate(), dongle_usb_profile_complete(), dongle_usb_profile_pending(), dongle_usb_profile_request(), dongle_usb_profile_set_connected_devices(), usb_layout_matches_desired(), dongle_usb_profile() (+9 more)

### Community 55 - "make_handlers"
Cohesion: 0.30
Nodes (9): make_handlers(), _abrupt_disconnect_after(), on_rtp_open(), on_start(), _remote_seid(), _rx_jitter_loop(), _send_delay_report(), _sink_abort_after() (+1 more)

### Community 56 - "publish-nightly"
Cohesion: 0.40
Nodes (5): publish-nightly, if, name, needs, runs-on

### Community 57 - "run_dualsense"
Cohesion: 0.20
Nodes (6): DualSenseTelemetry, main(), make_hid_sdp_records(), parse_args(), run_dualsense(), on_connection()

### Community 58 - "string"
Cohesion: 0.20
Nodes (7): clamp_s16(), clamp_s8(), dongle_ds_audio_build_report_39(), dongle_ds_audio_decimate_haptics(), dongle_ds_audio_resample_512_480(), main(), read_le32()

### Community 59 - "dongle_usb_ota_service_start"
Cohesion: 0.18
Nodes (9): configure_page_scan_activity(), disable_default_link_policy(), dongle_bluetooth_bind_blocklist(), dongle_bluetooth_set_rumble_gain(), dongle_bluetooth_start(), dongle_bluetooth_storage_bind(), dongle_mic_pipeline_init(), dongle_usb_ota_service_start() (+1 more)

### Community 62 - "deepseek_runner.py"
Cohesion: 0.19
Nodes (6): build_arg_parser(), capture_git_diff(), _forbidden_input_reason(), _format_numbered_file(), _read_text_input(), _resolve_git_executable()

### Community 63 - "main"
Cohesion: 0.21
Nodes (5): DeepSeekRunnerTests, build_user_prompt(), load_dotenv_values(), main(), parse_review_verdict()

### Community 66 - "radio_task"
Cohesion: 0.09
Nodes (29): a2dp_media_disconnected(), a2dp_on_error_cb(), a2dp_sig_disconnected(), address_out(), audio_failure(), configure_packet_type(), configure_qos(), configure_supervision_timeout() (+21 more)

### Community 67 - "suspend_other_tasks_for_ota"
Cohesion: 0.33
Nodes (13): dongle_bluetooth_ota_is_suspended(), dongle_bluetooth_set_ota_suspended(), dongle_mic_pipeline_ota_is_suspended(), dongle_mic_pipeline_set_ota_suspended(), dongle_usb_audio_ota_is_suspended(), dongle_usb_audio_set_ota_suspended(), dongle_usb_gamepad_set_ota_suspended(), begin_update() (+5 more)

### Community 68 - "prefs_codec.c"
Cohesion: 0.30
Nodes (10): load_prefs(), save_prefs(), dongle_codec_crc32(), dongle_codec_read_le32(), dongle_codec_write_le32(), dongle_prefs_decode(), dongle_prefs_encode(), dongle_prefs_init_defaults() (+2 more)

### Community 71 - "gamepad_task"
Cohesion: 0.27
Nodes (8): ds_poll_min_gap_ticks(), ds_sensor_ts_step(), encode_gamepad_report(), encode_gamepad_report_snapshot(), fifo_is_empty(), gamepad_task(), out_fifo_bytes(), dongle_usb_profile_dualsense_poll_rate()

### Community 72 - "wireEvents"
Cohesion: 0.44
Nodes (10): disconnectClient(), handleAbortOta(), handleDiscover(), handleUploadOta(), setStatus(), stopAutoRefresh(), syncUiEnabled(), updateProfileCardSelection() (+2 more)

### Community 73 - "uart_monitor.py"
Cohesion: 0.27
Nodes (3): UartMonitorTest, main(), open_uart()

### Community 75 - "build_request_payload"
Cohesion: 0.22
Nodes (4): build_request_payload(), invoke_deepseek_api(), _redact_secret(), role_system_prompt()

### Community 78 - "bluetooth_storage.c"
Cohesion: 0.36
Nodes (5): path_for(), __wrap_easyflash_init(), __wrap_ef_del_env(), __wrap_ef_get_env_blob_offset(), __wrap_ef_set_env_blob()

### Community 81 - "dongle_bluetooth_start"
Cohesion: 0.32
Nodes (8): hfp_ag_reset_state(), hfp_ag_sync_mic_state(), hfp_dlc_connected_cb(), hfp_dlc_disconnected_cb(), hfp_dlc_recv_cb(), hfp_rfcomm_tx(), dongle_mic_pipeline_set_hfp_state(), dongle_hfp_ag_init()

### Community 86 - "ds_audio_task"
Cohesion: 0.50
Nodes (4): dongle_bluetooth_dualsense_headset_plugged(), dongle_bluetooth_send_dualsense_audio_report(), ds_send_l2cap_report(), ds_audio_task()

### Community 91 - "pathlib"
Cohesion: 0.16
Nodes (4): Bl616PtCheckTests, _build_bfpt_table(), _build_dual_8k_dump(), M62FlashPlanTests

## Knowledge Gaps
- **27 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `usb_ota_task()` connect `usb_ota_service.c` to `ds_lock`, `radio_task`, `bluetooth.c`, `usb_hid_transport.c`, `dongle_usb_gamepad_attach`, `suspend_other_tasks_for_ota`, `prefs_codec.c`, `usb_gamepad.c`, `dongle_catalog_address_is_valid`, `usb_gamepad_backend_test.c`, `mic_pipeline.c`, `main`, `main.c`, `usb_audio.c`, `settings_store.c`, `dongle_usb_ota_service_start`, `audio_stream.c`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **Are the 33 inferred relationships involving `usb_ota_task()` (e.g. with `dongle_log_runtime_stats()` and `dongle_bluetooth_audio_metrics()`) actually correct?**
  _`usb_ota_task()` has 33 INFERRED edges - model-reasoned connections that need verification._
- **Should `a2dp_source.c` be split into smaller, more focused modules?**
  _Cohesion score 0.12173913043478261 - nodes in this community are weakly interconnected._
- **Why does `radio_task()` connect `radio_task` to `disconnected`, `a2dp_source.c`, `ds_lock`, `bluetooth.c`, `dongle_bluetooth_start`, `hfp_ag.c`, `dualsense.c`, `mic_pipeline.c`, `usb_gamepad_backend_test.c`, `ds_audio_task`, `dongle_usb_ota_service_start`, `usb_ota_service.c`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **Are the 19 inferred relationships involving `radio_task()` (e.g. with `dongle_mic_pipeline_desired_ds_slot()` and `dongle_mic_pipeline_desired_hfp_sco()`) actually correct?**
  _`radio_task()` has 19 INFERRED edges - model-reasoned connections that need verification._
- **Should `windows.ps1` be split into smaller, more focused modules?**
  _Cohesion score 0.1406423034330011 - nodes in this community are weakly interconnected._
- **Should `bluetooth.c` be split into smaller, more focused modules?**
  _Cohesion score 0.049773755656108594 - nodes in this community are weakly interconnected._