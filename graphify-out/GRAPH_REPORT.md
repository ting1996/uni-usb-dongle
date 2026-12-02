# Graph Report - uni-usb-dongle  (2026-12-02)

## Corpus Check
- 119 files · ~124,045 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: (none) 8, .bin 3, .ota 3)

## Summary
- 1579 nodes · 3985 edges · 90 communities (63 shown, 27 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 534 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `7b4ec977`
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
- usb_ota_service.c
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
- dongle_catalog_init
- dongle_settings_decode
- dongle_usb_ota_service_start
- disconnected
- pathlib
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
- gamepad_task
- dualsense.c
- uart_monitor.py
- RepoConfigTests
- deepseek_runner.py
- gamepad_router_test.c
- publish-nightly
- a2dp_source_test.c
- usb_audio.c
- main
- argparse
- UartCapture
- address_out
- dongle_usb_ota_service_start
- build_request_payload
- hfp_ag_sync_mic_state
- bluetooth_storage.c
- BumbleStressTestUnitTests
- dualsense_audio.c
- _FakeHttpResponse
- test_repo_config.py

## God Nodes (most connected - your core abstractions)
1. `usb_ota_task()` - 46 edges
2. `radio_task()` - 36 edges
3. `HidPort` - 32 edges
4. `HardwareTestRunner` - 30 edges
5. `_request()` - 27 edges
6. `wireEvents()` - 21 edges
7. `dongle_a2dp_source_t` - 21 edges
8. `disconnect_targets()` - 20 edges
9. `main()` - 20 edges
10. `main()` - 19 edges

## Surprising Connections (you probably didn't know these)
- `a2dp_open_media_cb()` --calls--> `dongle_a2dp_source_media_connected()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c
- `a2dp_sig_recv()` --calls--> `dongle_a2dp_source_recv_signal()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c
- `is_host_addr_blocked()` --calls--> `dongle_blocklist_contains()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/device_blocklist.c
- `hfp_dlc_recv_cb()` --calls--> `dongle_hfp_ag_feed()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/hfp_ag.c
- `receive_control()` --calls--> `dongle_dualsense_bt_feature_to_usb()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/dualsense.c

## Import Cycles
- None detected.

## Communities (90 total, 27 thin omitted)

### Community 0 - "a2dp_source.c"
Cohesion: 0.16
Nodes (35): dongle_a2dp_remote_sep_t, dongle_a2dp_source_callbacks_t, dongle_a2dp_source_t, build_codec_config(), classify_codec(), codec_for_local_seid(), dongle_a2dp_source_close(), dongle_a2dp_source_connect() (+27 more)

### Community 1 - "protocol.mjs"
Cohesion: 0.13
Nodes (29): capabilityNames(), handleApplyProfile(), refreshMetricsAndDiag(), renderOverviewAndProfile(), requestOptional(), resetSnapshot(), AUDIO_CODEC, audioCodecLabel() (+21 more)

### Community 2 - "usb_audio_check.py"
Cohesion: 0.19
Nodes (12): analyze_pcm16_mono(), analyze_sbc_rtp_packet(), _dongle_vid_pid_tags(), _find_windows_wave_device(), find_windows_wavein_device(), find_windows_waveout_device(), main(), pcm_device() (+4 more)

### Community 3 - "windows.ps1"
Cohesion: 0.14
Nodes (41): ConvertFrom-JUnitXml(), ConvertTo-NormalizedPathForCompare(), Find-BouffaloSdkBase(), Find-CMakeTools(), Find-CommandExe(), Find-FirmwareTools(), Find-FirstExistingFile(), Find-HostCompilerInfo() (+33 more)

### Community 4 - "bluetooth.c"
Cohesion: 0.05
Nodes (23): a2dp_media_connected(), a2dp_open_media_cb(), a2dp_send_l2cap(), a2dp_sig_connected(), a2dp_sig_recv(), a2dp_sig_send_cb(), accept_control(), accept_input() (+15 more)

### Community 5 - "usb_hid_transport.c"
Cohesion: 0.12
Nodes (27): dongle_usb_hid_get_feature(), dongle_usb_hid_reply(), dongle_usb_hid_reply_seen(), dongle_usb_hid_reset(), dongle_usb_hid_set_feature(), dongle_usb_hid_take(), lock(), unlock() (+19 more)

### Community 6 - "struct"
Cohesion: 0.14
Nodes (13): FakeDevice, make_test_image(), UsbOtaTests, decode_feature(), decode_frame(), encode_frame(), main(), probe() (+5 more)

### Community 7 - "usb_gamepad_check.py"
Cohesion: 0.12
Nodes (14): UsbGamepadCheckTests, check_gamepads(), wait_for(), check_gamepads_windows(), arm_read(), wait_for(), check_tick_rate(), find_windows_gamepads() (+6 more)

### Community 8 - "status_led.c"
Cohesion: 0.29
Nodes (5): dongle_status_led_set_ota(), dongle_status_led_start(), set_rgb_channel_enabled(), set_rgb_mask(), status_led_task()

### Community 9 - "usb_ota_service.c"
Cohesion: 0.06
Nodes (63): dongle_bluetooth_active_audio_codec(), dongle_bluetooth_audio_metrics(), dongle_bluetooth_command(), dongle_bluetooth_disconnect_address(), dongle_bluetooth_ota_is_suspended(), dongle_bluetooth_removed(), dongle_bluetooth_set_ota_suspended(), dongle_mic_pipeline_ota_is_suspended() (+55 more)

### Community 10 - "usb_hid_check.py"
Cohesion: 0.12
Nodes (27): HidCheckTests, _request(), block_device(), decode_blocklist(), decode_dualsense_metrics(), decode_mic_state(), decode_profile_state(), feature_fragments() (+19 more)

### Community 11 - "usb_gamepad.c"
Cohesion: 0.14
Nodes (22): dongle_bluetooth_local_address(), active_gamepad_count(), dongle_usb_gamepad_diagnostics(), dongle_usb_gamepad_dualsense_raw(), dongle_usb_gamepad_event(), dongle_usb_gamepad_generic_descriptor(), dongle_usb_gamepad_ota_is_suspended(), dongle_usb_gamepad_register() (+14 more)

### Community 12 - "bumble_stress_test.py"
Cohesion: 0.09
Nodes (29): radio_state(), build_music_like_pcm(), build_sine_tone_pcm(), BumbleProcess, compute_radio_deltas(), disconnect_targets(), evaluate_audio_metrics(), evaluate_controller_metrics() (+21 more)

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
Cohesion: 0.11
Nodes (10): assert_fifo_exclusivity(), complete_both(), deliver_out(), dongle_usb_profile(), dongle_usb_profile_dualsense_poll_rate(), dongle_usb_profile_gamepad_out_ep(), dongle_usb_profile_report_descriptor(), poll_at() (+2 more)

### Community 19 - "bl616_pt_check.py"
Cohesion: 0.24
Nodes (8): _decode_name(), _extract_active_fw(), format_report(), _infer_base_offset(), inspect_dump(), main(), _parse_int_auto(), parse_table()

### Community 20 - "mic_pipeline.c"
Cohesion: 0.13
Nodes (20): dongle_mic_pipeline_desired_ds_slot(), dongle_mic_pipeline_desired_hfp_sco(), dongle_mic_pipeline_feed_dualsense_opus(), dongle_mic_pipeline_init(), dongle_mic_pipeline_metrics(), dongle_mic_pipeline_set_source(), drain_opus_ring(), drain_sco_ring() (+12 more)

### Community 21 - "app.mjs"
Cohesion: 0.14
Nodes (32): activateTab(), applyTheme(), disconnectClient(), discoveryEntries, elements, formatRumbleGainLabel(), handleAbortOta(), handleApplyMicSource() (+24 more)

### Community 22 - "usb_profiles.c"
Cohesion: 0.11
Nodes (36): dongle_bluetooth_set_audio_codec(), dongle_bluetooth_set_usb_sample_rate(), audio_received(), usbd_audio_close(), usbd_audio_get_sampling_freq(), usbd_audio_open(), usbd_audio_set_sampling_freq(), usb_ota_config_descriptor_callback() (+28 more)

### Community 23 - "deploy-pages.yml"
Cohesion: 0.07
Nodes (31): runs-on, steps, concurrency, cancel-in-progress, group, environment, needs, runs-on (+23 more)

### Community 24 - "status_led.c"
Cohesion: 0.14
Nodes (3): dongle_log_runtime_stats(), vAssertCalled(), vAssertCalledAt()

### Community 25 - "dualsense_haptics.c"
Cohesion: 0.23
Nodes (14): dongle_usb_audio_get_rumble_gain(), dongle_usb_audio_set_rumble_gain(), abs_diff_u8(), abs_s16_le(), dongle_ds_haptics_get_gain(), dongle_ds_haptics_init(), dongle_ds_haptics_process_4ch(), dongle_ds_haptics_reset() (+6 more)

### Community 26 - "settings_store.c"
Cohesion: 0.21
Nodes (8): dongle_app_task(), dongle_settings_store_close(), dongle_settings_store_init(), dongle_settings_store_load(), dongle_settings_store_save(), partition_state(), store_give(), store_take()

### Community 27 - "steps"
Cohesion: 0.08
Nodes (23): default, description, required, description, inputs, board, out-dir, name (+15 more)

### Community 28 - "dongle_catalog_init"
Cohesion: 0.40
Nodes (10): dongle_catalog_init(), dongle_catalog_pair_controller(), dongle_catalog_remove_controller(), dongle_catalog_select_controller(), main(), test_duplicate_pairing_and_full_catalog_do_not_mutate_slots(), test_invalid_arguments_and_addresses_are_rejected(), test_remove_and_select_validate_slots() (+2 more)

### Community 30 - "dongle_settings_decode"
Cohesion: 0.33
Nodes (9): catalog_is_valid(), dongle_settings_decode(), dongle_settings_encode(), read_crc32(), settings_crc32(), write_crc32(), main(), test_corrupt_data_is_rejected_without_changing_output() (+1 more)

### Community 31 - "dongle_usb_ota_service_start"
Cohesion: 0.31
Nodes (10): dongle_usb_audio_attach(), dongle_usb_audio_attach_headphone(), dongle_usb_audio_register(), dongle_usb_gamepad_attach(), attach_usb_stack(), usb_ota_string_descriptor_callback(), dongle_usb_profile(), usbd_add_endpoint() (+2 more)

### Community 32 - "disconnected"
Cohesion: 0.42
Nodes (9): a2dp_on_controller_coex_changed(), channel_disconnected(), channel_peer(), control_connected(), disconnected(), dongle_bluetooth_connected(), input_connected(), dongle_mic_pipeline_set_ds_connected() (+1 more)

### Community 33 - "pathlib"
Cohesion: 0.12
Nodes (6): Bl616PtCheckTests, _build_bfpt_table(), _build_dual_8k_dump(), M62FlashPlanTests, _build_sbc_rtp_packet(), UsbAudioCheckTests

### Community 34 - "ds_lock"
Cohesion: 0.18
Nodes (18): dongle_bluetooth_dualsense_feature(), dongle_bluetooth_dualsense_metrics(), dongle_bluetooth_dualsense_mic_active(), dongle_bluetooth_send_dualsense_audio_haptics(), dongle_bluetooth_send_dualsense_feature(), dongle_bluetooth_send_dualsense_output(), dongle_bluetooth_send_dualsense_output_ex(), dongle_bluetooth_set_dualsense_audio_mute() (+10 more)

### Community 35 - "build_web_pages.mjs"
Cohesion: 0.16
Nodes (11): buildWebPages(), DEFAULT_OUT_DIR, DEFAULT_SOURCE_DIR, isInsideDir(), isSamePath(), REPO_ROOT, rewriteHtmlRefs(), rewriteJsRefs() (+3 more)

### Community 36 - "publish-nightly"
Cohesion: 0.25
Nodes (7): concurrency, cancel-in-progress, group, jobs, name, permissions, contents

### Community 38 - "a2dp_packetizer.c"
Cohesion: 0.08
Nodes (35): dongle_a2dp_encoder_close(), dongle_a2dp_encoder_encode(), dongle_a2dp_encoder_frame_samples(), dongle_a2dp_encoder_on_tx_congestion(), dongle_a2dp_encoder_on_tx_healthy(), dongle_a2dp_encoder_open(), dongle_a2dp_encoder_set_controller_active(), audio_task() (+27 more)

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
Cohesion: 0.09
Nodes (19): build_codec_capabilities(), classify_configured_codec(), main(), parse_args(), run_sink(), _disable_scan(), on_avdtp_connection(), make_handlers() (+11 more)

### Community 49 - "refreshAll"
Cohesion: 0.29
Nodes (20): appendLog(), handleBlockAddress(), handleDisconnectAddress(), handlePairDevice(), handleRemoveAudio(), handleRemoveSlot(), handleSelectSlot(), handleUnblockAddress() (+12 more)

### Community 50 - "gamepad_task"
Cohesion: 0.27
Nodes (8): ds_poll_min_gap_ticks(), ds_sensor_ts_step(), encode_gamepad_report(), encode_gamepad_report_snapshot(), fifo_is_empty(), gamepad_task(), out_fifo_bytes(), dongle_usb_profile_dualsense_poll_rate()

### Community 51 - "dualsense.c"
Cohesion: 0.18
Nodes (24): dongle_dualsense_bt_feature_to_usb(), dongle_dualsense_bt_to_usb_input(), dongle_dualsense_bt_unlock_leds(), dongle_dualsense_crc32(), dongle_dualsense_feature_size(), dongle_dualsense_from_switch_rumble(), dongle_dualsense_from_xinput_output(), dongle_dualsense_input() (+16 more)

### Community 52 - "uart_monitor.py"
Cohesion: 0.31
Nodes (3): UartMonitorTest, main(), open_uart()

### Community 54 - "deepseek_runner.py"
Cohesion: 0.20
Nodes (5): capture_git_diff(), _forbidden_input_reason(), _format_numbered_file(), _read_text_input(), _resolve_git_executable()

### Community 55 - "gamepad_router_test.c"
Cohesion: 0.27
Nodes (6): dongle_gamepad_router_forward(), main(), pair_two_controllers(), test_invalid_arguments_and_rejected_output_are_reported(), test_reports_route_to_stable_indexes_independent_of_selection(), test_unpaired_or_misconfigured_slots_are_not_forwarded()

### Community 56 - "publish-nightly"
Cohesion: 0.40
Nodes (5): publish-nightly, if, name, needs, runs-on

### Community 57 - "a2dp_source_test.c"
Cohesion: 0.29
Nodes (3): a2dp_on_state_cb(), dongle_a2dp_stream_state_t, mock_on_state()

### Community 59 - "usb_audio.c"
Cohesion: 0.10
Nodes (24): main(), vApplicationStackOverflowHook(), a2dp_media_disconnected(), dongle_bluetooth_dualsense_headset_plugged(), db_to_q15_gain(), dongle_usb_audio_diagnostics(), dongle_usb_audio_event(), dongle_usb_audio_playback_open() (+16 more)

### Community 62 - "main"
Cohesion: 0.17
Nodes (6): DeepSeekRunnerTests, build_arg_parser(), build_user_prompt(), load_dotenv_values(), main(), parse_review_verdict()

### Community 63 - "argparse"
Cohesion: 0.16
Nodes (11): FakeDevice, make_state(), UsbDeviceCheckTests, address(), format_address(), main(), check_device(), ControllerState (+3 more)

### Community 66 - "address_out"
Cohesion: 0.10
Nodes (25): a2dp_on_error_cb(), a2dp_sig_disconnected(), address_out(), audio_failure(), configure_packet_type(), configure_qos(), configure_supervision_timeout(), connected() (+17 more)

### Community 72 - "dongle_usb_ota_service_start"
Cohesion: 0.19
Nodes (7): configure_page_scan_activity(), disable_default_link_policy(), dongle_bluetooth_bind_blocklist(), dongle_bluetooth_set_rumble_gain(), dongle_bluetooth_start(), dongle_bluetooth_storage_bind(), dongle_usb_ota_service_start()

### Community 75 - "build_request_payload"
Cohesion: 0.22
Nodes (4): build_request_payload(), invoke_deepseek_api(), _redact_secret(), role_system_prompt()

### Community 77 - "hfp_ag_sync_mic_state"
Cohesion: 0.32
Nodes (8): hfp_ag_reset_state(), hfp_ag_sync_mic_state(), hfp_dlc_connected_cb(), hfp_dlc_disconnected_cb(), hfp_dlc_recv_cb(), hfp_rfcomm_tx(), dongle_mic_pipeline_set_hfp_state(), dongle_hfp_ag_init()

### Community 78 - "bluetooth_storage.c"
Cohesion: 0.36
Nodes (5): path_for(), __wrap_easyflash_init(), __wrap_ef_del_env(), __wrap_ef_get_env_blob_offset(), __wrap_ef_set_env_blob()

### Community 80 - "dualsense_audio.c"
Cohesion: 0.35
Nodes (7): clamp_s16(), clamp_s8(), dongle_ds_audio_build_report_39(), dongle_ds_audio_decimate_haptics(), dongle_ds_audio_resample_512_480(), main(), read_le32()

## Knowledge Gaps
- **27 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `run_dualsense()` connect `run_dualsense` to `bumble_dualsense.py`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Are the 31 inferred relationships involving `usb_ota_task()` (e.g. with `dongle_log_runtime_stats()` and `dongle_bluetooth_audio_metrics()`) actually correct?**
  _`usb_ota_task()` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Should `protocol.mjs` be split into smaller, more focused modules?**
  _Cohesion score 0.12903225806451613 - nodes in this community are weakly interconnected._
- **Why does `radio_task()` connect `address_out` to `a2dp_source.c`, `ds_lock`, `bluetooth.c`, `dongle_usb_ota_service_start`, `usb_ota_service.c`, `hfp_ag_sync_mic_state`, `hfp_ag.c`, `dualsense.c`, `mic_pipeline.c`, `usb_audio.c`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Are the 19 inferred relationships involving `radio_task()` (e.g. with `dongle_mic_pipeline_desired_ds_slot()` and `dongle_mic_pipeline_desired_hfp_sco()`) actually correct?**
  _`radio_task()` has 19 INFERRED edges - model-reasoned connections that need verification._
- **Should `windows.ps1` be split into smaller, more focused modules?**
  _Cohesion score 0.1406423034330011 - nodes in this community are weakly interconnected._
- **Why does `usb_ota_task()` connect `usb_ota_service.c` to `ds_lock`, `address_out`, `bluetooth.c`, `usb_hid_transport.c`, `dongle_usb_ota_service_start`, `usb_gamepad.c`, `mic_pipeline.c`, `usb_profiles.c`, `status_led.c`, `dualsense_haptics.c`, `settings_store.c`, `dongle_catalog_init`, `dongle_usb_ota_service_start`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._