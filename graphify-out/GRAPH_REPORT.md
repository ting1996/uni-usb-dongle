# Graph Report - uni-usb-dongle  (2026-12-02)

## Corpus Check
- 119 files · ~119,604 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: (none) 8, .bin 3, .ota 3)

## Summary
- 1546 nodes · 3811 edges · 90 communities (62 shown, 28 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 537 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a21f2a9c`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- a2dp_source.c
- protocol.mjs
- bumble_stress_test.py
- windows.ps1
- bluetooth.c
- usb_hid_transport.c
- struct
- usb_gamepad_check.py
- a2dp_encoder.c
- usb_ota_service.c
- usb_hid_check.py
- usb_gamepad.c
- bumble_stress_test.py
- with
- on_int_channel
- output_profile_test.c
- with
- settings_store.c
- usb_gamepad_backend_test.c
- bl616_pt_check.py
- mic_pipeline.c
- app.mjs
- usb_profiles.c
- deploy-pages.yml
- dualsense_haptics.c
- hfp_ag.c
- steps
- dongle_usb_ota_service_start
- fill_mic_frame
- ds_lock
- build_web_pages.mjs
- publish-nightly
- audio_stream.c
- RepoConfigTests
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
- dualsense.c
- pathlib
- main
- find_peer
- status_led.c
- publish-nightly
- usb_audio.c
- run_dualsense
- suspend_other_tasks_for_ota
- Path
- ds_audio_task
- build_request_payload
- argparse
- UartCapture
- radio_task
- deepseek_runner.py
- _FakeHttpResponse
- bluetooth_storage.c
- run_sink
- test_usb_audio_check.py
- StreamTelemetry
- address_out
- test_m62_flash_plan.py
- BumbleStressTestUnitTests
- gamepad_out_complete

## God Nodes (most connected - your core abstractions)
1. `usb_ota_task()` - 44 edges
2. `radio_task()` - 36 edges
3. `HidPort` - 30 edges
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
- `dongle_usb_audio_mic_write()` --calls--> `dongle_audio_stream_write()`  [INFERRED]
  firmware/src/usb_audio.c → src/core/audio_stream.c
- `audio_received()` --calls--> `dongle_audio_stream_write()`  [INFERRED]
  firmware/src/usb_audio.c → src/core/audio_stream.c
- `audio_received()` --calls--> `dongle_ds_haptics_process_4ch()`  [INFERRED]
  firmware/src/usb_audio.c → src/core/dualsense_haptics.c

## Import Cycles
- None detected.

## Communities (90 total, 28 thin omitted)

### Community 0 - "a2dp_source.c"
Cohesion: 0.12
Nodes (39): a2dp_on_state_cb(), a2dp_sig_connected(), dongle_a2dp_remote_sep_t, dongle_a2dp_source_callbacks_t, dongle_a2dp_source_t, dongle_a2dp_stream_state_t, build_codec_config(), classify_codec() (+31 more)

### Community 1 - "protocol.mjs"
Cohesion: 0.13
Nodes (29): capabilityNames(), handleApplyProfile(), refreshMetricsAndDiag(), renderOverviewAndProfile(), requestOptional(), resetSnapshot(), AUDIO_CODEC, audioCodecLabel() (+21 more)

### Community 2 - "bumble_stress_test.py"
Cohesion: 0.09
Nodes (23): build_sine_tone_pcm(), main(), parse_args(), play_tone_on_dongle(), play_tone_stream_windows(), resolve_python_exe(), resolve_scenarios(), rts_reset_dongle() (+15 more)

### Community 3 - "windows.ps1"
Cohesion: 0.14
Nodes (41): ConvertFrom-JUnitXml(), ConvertTo-NormalizedPathForCompare(), Find-BouffaloSdkBase(), Find-CMakeTools(), Find-CommandExe(), Find-FirmwareTools(), Find-FirstExistingFile(), Find-HostCompilerInfo() (+33 more)

### Community 4 - "bluetooth.c"
Cohesion: 0.05
Nodes (21): a2dp_open_media_cb(), a2dp_send_l2cap(), a2dp_sig_recv(), a2dp_sig_send_cb(), configure_packet_type(), configure_qos(), configure_supervision_timeout(), connected_controllers_locked() (+13 more)

### Community 5 - "usb_hid_transport.c"
Cohesion: 0.12
Nodes (27): dongle_usb_hid_get_feature(), dongle_usb_hid_reply(), dongle_usb_hid_reply_seen(), dongle_usb_hid_reset(), dongle_usb_hid_set_feature(), dongle_usb_hid_take(), lock(), unlock() (+19 more)

### Community 6 - "struct"
Cohesion: 0.12
Nodes (14): FakeDevice, make_test_image(), UsbOtaTests, decode_feature(), feature_fragments(), decode_frame(), encode_frame(), main() (+6 more)

### Community 7 - "usb_gamepad_check.py"
Cohesion: 0.13
Nodes (14): UsbGamepadCheckTests, check_gamepads(), wait_for(), check_gamepads_windows(), arm_read(), wait_for(), check_tick_rate(), find_windows_gamepads() (+6 more)

### Community 8 - "a2dp_encoder.c"
Cohesion: 0.12
Nodes (21): dongle_a2dp_encoder_close(), dongle_a2dp_encoder_encode(), dongle_a2dp_encoder_frame_samples(), dongle_a2dp_encoder_on_tx_congestion(), dongle_a2dp_encoder_open(), dongle_a2dp_encoder_set_controller_active(), audio_task(), bw_write_bits() (+13 more)

### Community 9 - "usb_ota_service.c"
Cohesion: 0.06
Nodes (57): dongle_bluetooth_active_audio_codec(), dongle_bluetooth_audio_metrics(), dongle_bluetooth_bind_blocklist(), dongle_bluetooth_command(), dongle_bluetooth_disconnect_address(), dongle_bluetooth_removed(), dongle_bluetooth_set_rumble_gain(), dongle_usb_audio_metrics() (+49 more)

### Community 10 - "usb_hid_check.py"
Cohesion: 0.13
Nodes (26): HidCheckTests, _request(), block_device(), decode_blocklist(), decode_dualsense_metrics(), decode_mic_state(), decode_profile_state(), find_windows_hid_devices() (+18 more)

### Community 11 - "usb_gamepad.c"
Cohesion: 0.10
Nodes (26): dongle_bluetooth_local_address(), dongle_mic_pipeline_set_source(), active_gamepad_count(), dongle_usb_gamepad_diagnostics(), dongle_usb_gamepad_dualsense_raw(), dongle_usb_gamepad_generic_descriptor(), dongle_usb_gamepad_sink(), dongle_usb_gamepad_submit_dualsense() (+18 more)

### Community 12 - "bumble_stress_test.py"
Cohesion: 0.14
Nodes (12): radio_state(), BumbleProcess, compute_radio_deltas(), disconnect_targets(), evaluate_audio_metrics(), evaluate_controller_metrics(), HardwareTestRunner, _on_soak_progress() (+4 more)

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

### Community 17 - "settings_store.c"
Cohesion: 0.08
Nodes (33): dongle_app_task(), dongle_settings_store_close(), dongle_settings_store_init(), dongle_settings_store_load(), dongle_settings_store_save(), partition_state(), store_give(), store_take() (+25 more)

### Community 18 - "usb_gamepad_backend_test.c"
Cohesion: 0.11
Nodes (14): assert_fifo_exclusivity(), complete_both(), deliver_out(), dongle_usb_profile(), dongle_usb_profile_dualsense_poll_rate(), dongle_usb_profile_gamepad_count(), dongle_usb_profile_gamepad_first_interface(), dongle_usb_profile_gamepad_out_ep() (+6 more)

### Community 19 - "bl616_pt_check.py"
Cohesion: 0.24
Nodes (8): _decode_name(), _extract_active_fw(), format_report(), _infer_base_offset(), inspect_dump(), main(), _parse_int_auto(), parse_table()

### Community 20 - "mic_pipeline.c"
Cohesion: 0.15
Nodes (18): dongle_mic_pipeline_desired_ds_slot(), dongle_mic_pipeline_desired_hfp_sco(), dongle_mic_pipeline_feed_dualsense_opus(), dongle_mic_pipeline_init(), dongle_mic_pipeline_metrics(), drain_opus_ring(), drain_sco_ring(), feed_sco_msbc_chunk() (+10 more)

### Community 21 - "app.mjs"
Cohesion: 0.14
Nodes (32): activateTab(), applyTheme(), disconnectClient(), discoveryEntries, elements, formatRumbleGainLabel(), handleAbortOta(), handleApplyMicSource() (+24 more)

### Community 22 - "usb_profiles.c"
Cohesion: 0.13
Nodes (33): dongle_bluetooth_set_audio_codec(), dongle_bluetooth_set_usb_sample_rate(), audio_received(), usbd_audio_close(), usbd_audio_get_sampling_freq(), usbd_audio_open(), usbd_audio_set_sampling_freq(), apply_device_identity() (+25 more)

### Community 23 - "deploy-pages.yml"
Cohesion: 0.07
Nodes (31): runs-on, steps, concurrency, cancel-in-progress, group, environment, needs, runs-on (+23 more)

### Community 25 - "dualsense_haptics.c"
Cohesion: 0.23
Nodes (13): dongle_usb_audio_get_rumble_gain(), dongle_usb_audio_set_rumble_gain(), abs_diff_u8(), abs_s16_le(), dongle_ds_haptics_get_gain(), dongle_ds_haptics_init(), dongle_ds_haptics_process_4ch(), dongle_ds_haptics_set_gain() (+5 more)

### Community 26 - "hfp_ag.c"
Cohesion: 0.30
Nodes (9): dongle_hfp_ag_feed(), dongle_hfp_ag_request_codec(), emit_str(), handle_line(), parse_codec_list(), parse_uint(), starts_with_ci(), main() (+1 more)

### Community 27 - "steps"
Cohesion: 0.08
Nodes (23): default, description, required, description, inputs, board, out-dir, name (+15 more)

### Community 31 - "dongle_usb_ota_service_start"
Cohesion: 0.22
Nodes (12): main(), dongle_usb_audio_attach(), dongle_usb_audio_attach_headphone(), dongle_usb_audio_register(), dongle_usb_gamepad_attach(), dongle_usb_gamepad_register(), attach_usb_stack(), dongle_usb_profile() (+4 more)

### Community 33 - "fill_mic_frame"
Cohesion: 0.60
Nodes (4): db_to_q15_gain(), fill_mic_frame(), mic_sent(), usbd_ep_start_write()

### Community 34 - "ds_lock"
Cohesion: 0.18
Nodes (18): dongle_bluetooth_dualsense_feature(), dongle_bluetooth_dualsense_metrics(), dongle_bluetooth_dualsense_mic_active(), dongle_bluetooth_send_dualsense_audio_haptics(), dongle_bluetooth_send_dualsense_feature(), dongle_bluetooth_send_dualsense_output(), dongle_bluetooth_send_dualsense_output_ex(), dongle_bluetooth_set_dualsense_audio_mute() (+10 more)

### Community 35 - "build_web_pages.mjs"
Cohesion: 0.16
Nodes (11): buildWebPages(), DEFAULT_OUT_DIR, DEFAULT_SOURCE_DIR, isInsideDir(), isSamePath(), REPO_ROOT, rewriteHtmlRefs(), rewriteJsRefs() (+3 more)

### Community 36 - "publish-nightly"
Cohesion: 0.25
Nodes (7): concurrency, cancel-in-progress, group, jobs, name, permissions, contents

### Community 37 - "audio_stream.c"
Cohesion: 0.22
Nodes (12): copy_from_ring(), copy_into_ring(), dongle_audio_format_is_supported(), dongle_audio_sbc_rtp_timestamp(), dongle_audio_stream_init(), dongle_audio_stream_read(), dongle_audio_stream_write(), main() (+4 more)

### Community 38 - "RepoConfigTests"
Cohesion: 0.21
Nodes (3): _parse_jobs(), _read(), RepoConfigTests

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

### Community 51 - "dualsense.c"
Cohesion: 0.17
Nodes (25): dongle_dualsense_bt_feature_to_usb(), dongle_dualsense_bt_to_usb_input(), dongle_dualsense_bt_unlock_leds(), dongle_dualsense_crc32(), dongle_dualsense_feature_size(), dongle_dualsense_from_switch_rumble(), dongle_dualsense_from_xinput_output(), dongle_dualsense_input() (+17 more)

### Community 52 - "pathlib"
Cohesion: 0.12
Nodes (6): Bl616PtCheckTests, _build_bfpt_table(), _build_dual_8k_dump(), UartMonitorTest, main(), open_uart()

### Community 53 - "main"
Cohesion: 0.24
Nodes (5): DeepSeekRunnerTests, _fake_urlopen(), load_dotenv_values(), main(), parse_review_verdict()

### Community 54 - "find_peer"
Cohesion: 0.14
Nodes (22): a2dp_media_connected(), a2dp_media_disconnected(), a2dp_on_controller_coex_changed(), a2dp_on_error_cb(), a2dp_sig_disconnected(), accept_control(), accept_input(), audio_failure() (+14 more)

### Community 55 - "status_led.c"
Cohesion: 0.25
Nodes (5): dongle_status_led_set_ota(), dongle_status_led_start(), set_rgb_channel_enabled(), set_rgb_mask(), status_led_task()

### Community 56 - "publish-nightly"
Cohesion: 0.40
Nodes (5): publish-nightly, if, name, needs, runs-on

### Community 58 - "run_dualsense"
Cohesion: 0.20
Nodes (6): DualSenseTelemetry, main(), make_hid_sdp_records(), parse_args(), run_dualsense(), on_connection()

### Community 59 - "suspend_other_tasks_for_ota"
Cohesion: 0.31
Nodes (14): dongle_bluetooth_ota_is_suspended(), dongle_bluetooth_set_ota_suspended(), dongle_mic_pipeline_ota_is_suspended(), dongle_mic_pipeline_set_ota_suspended(), dongle_usb_audio_ota_is_suspended(), dongle_usb_audio_set_ota_suspended(), dongle_usb_gamepad_ota_is_suspended(), dongle_usb_gamepad_set_ota_suspended() (+6 more)

### Community 60 - "Path"
Cohesion: 0.24
Nodes (4): build_user_prompt(), _forbidden_input_reason(), _format_numbered_file(), _read_text_input()

### Community 61 - "ds_audio_task"
Cohesion: 0.35
Nodes (9): dongle_bluetooth_dualsense_headset_plugged(), ds_audio_task(), clamp_s16(), clamp_s8(), dongle_ds_audio_build_report_39(), dongle_ds_audio_decimate_haptics(), dongle_ds_audio_resample_512_480(), main() (+1 more)

### Community 62 - "build_request_payload"
Cohesion: 0.25
Nodes (3): build_request_payload(), normalize_reasoning_effort(), role_system_prompt()

### Community 63 - "argparse"
Cohesion: 0.15
Nodes (11): FakeDevice, make_state(), UsbDeviceCheckTests, address(), format_address(), main(), check_device(), ControllerState (+3 more)

### Community 66 - "radio_task"
Cohesion: 0.10
Nodes (20): avrcp_chain(), configure_page_scan_activity(), disable_default_link_policy(), dongle_bluetooth_start(), effective_a2dp_codec(), hfp_ag_reset_state(), hfp_ag_sync_mic_state(), hfp_dlc_connected_cb() (+12 more)

### Community 67 - "deepseek_runner.py"
Cohesion: 0.16
Nodes (5): build_arg_parser(), capture_git_diff(), invoke_deepseek_api(), _redact_secret(), _resolve_git_executable()

### Community 72 - "bluetooth_storage.c"
Cohesion: 0.27
Nodes (6): dongle_bluetooth_storage_bind(), path_for(), __wrap_easyflash_init(), __wrap_ef_del_env(), __wrap_ef_get_env_blob_offset(), __wrap_ef_set_env_blob()

### Community 73 - "run_sink"
Cohesion: 0.29
Nodes (5): build_codec_capabilities(), main(), parse_args(), run_sink(), on_connection()

### Community 77 - "address_out"
Cohesion: 0.28
Nodes (8): address_out(), connected(), dongle_bluetooth_remove_audio(), inquiry_complete(), is_host_addr_blocked(), pairing_confirm(), peer_address(), request_central()

### Community 89 - "gamepad_out_complete"
Cohesion: 0.24
Nodes (9): dongle_usb_audio_event(), ds_audio_received(), dongle_usb_gamepad_event(), gamepad_complete(), gamepad_out_complete(), notify_ota_task(), usb_ota_event_handler(), usbd_ep_start_read() (+1 more)

## Knowledge Gaps
- **28 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `radio_task()` connect `radio_task` to `a2dp_source.c`, `ds_lock`, `bluetooth.c`, `usb_ota_service.c`, `address_out`, `dualsense.c`, `mic_pipeline.c`, `find_peer`, `hfp_ag.c`, `suspend_other_tasks_for_ota`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Are the 29 inferred relationships involving `usb_ota_task()` (e.g. with `dongle_bluetooth_audio_metrics()` and `dongle_bluetooth_command()`) actually correct?**
  _`usb_ota_task()` has 29 INFERRED edges - model-reasoned connections that need verification._
- **Should `a2dp_source.c` be split into smaller, more focused modules?**
  _Cohesion score 0.12210915818686402 - nodes in this community are weakly interconnected._
- **Why does `HidPort` connect `bumble_stress_test.py` to `bumble_stress_test.py`, `struct`, `usb_gamepad_check.py`, `usb_hid_check.py`, `argparse`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Are the 19 inferred relationships involving `radio_task()` (e.g. with `dongle_mic_pipeline_desired_ds_slot()` and `dongle_mic_pipeline_desired_hfp_sco()`) actually correct?**
  _`radio_task()` has 19 INFERRED edges - model-reasoned connections that need verification._
- **Should `protocol.mjs` be split into smaller, more focused modules?**
  _Cohesion score 0.12903225806451613 - nodes in this community are weakly interconnected._
- **Why does `dongle_bluetooth_start()` connect `radio_task` to `a2dp_source.c`, `bluetooth.c`, `bluetooth_storage.c`, `usb_ota_service.c`, `address_out`, `dongle_usb_ota_service_start`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._