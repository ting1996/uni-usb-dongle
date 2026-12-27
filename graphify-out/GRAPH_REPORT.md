# Graph Report - uni-usb-dongle  (2026-12-27)

## Corpus Check
- 123 files · ~134,870 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: (none) 8, .bin 3, .ota 3)

## Summary
- 1672 nodes · 4302 edges · 92 communities (64 shown, 28 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 558 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5092e58d`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- a2dp_source.c
- protocol.mjs
- argparse
- windows.ps1
- bluetooth.c
- usb_hid_transport.c
- time
- usb_gamepad_check.py
- status_led.c
- bl616_pt_check.py
- usb_hid_check.py
- usb_gamepad.c
- bumble_stress_test.py
- with
- mic_pipeline.c
- output_profile_test.c
- with
- usb_ota_task
- usb_gamepad_backend_test.c
- xTaskNotifyGive
- string
- app.mjs
- usb_profiles.c
- deploy-pages.yml
- main.c
- ds_audio_task
- settings_store.c
- steps
- usb_ota_service.c
- hfp_ag.c
- main
- dongle_usb_ota_service_start
- usb_audio.c
- bluetooth_storage.c
- build_web_pages.mjs
- publish-nightly
- pathlib
- a2dp_encoder.c
- force
- with
- outputs
- steps
- hid-protocol.mjs
- env
- firmware-build
- host-tests
- bumble_dualsense.py
- make_handlers
- refreshAll
- vTaskNotifyGiveFromISR
- dualsense.c
- dongle_usb_ota_service_start
- RepoConfigTests
- uart_monitor.py
- disconnected
- publish-nightly
- find_peer
- dualsense_haptics.c
- hfp_ag_sync_mic_state
- usb_audio_check.py
- BumbleDualSenseEmulatorTests
- audio_stream.c
- BumbleA2dpSinkEmulatorTests
- radio_task
- suspend_other_tasks_for_ota
- wireEvents
- deepseek_runner.py
- BumbleStressTestUnitTests
- test_repo_config.py
- Path
- build_request_payload
- UartCapture
- _FakeHttpResponse

## God Nodes (most connected - your core abstractions)
1. `usb_ota_task()` - 48 edges
2. `HardwareTestRunner` - 40 edges
3. `radio_task()` - 36 edges
4. `HidPort` - 35 edges
5. `disconnect_targets()` - 30 edges
6. `compute_radio_deltas()` - 28 edges
7. `read_radio_state_retry()` - 27 edges
8. `_request()` - 27 edges
9. `evaluate_audio_metrics()` - 26 edges
10. `set_live_codec()` - 24 edges

## Surprising Connections (you probably didn't know these)
- `a2dp_open_media_cb()` --calls--> `dongle_a2dp_source_media_connected()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c
- `a2dp_sig_recv()` --calls--> `dongle_a2dp_source_recv_signal()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c
- `main()` --calls--> `xTaskCreate()`  [INFERRED]
  firmware/main.c → tests/usb_gamepad_backend_test.c
- `is_host_addr_blocked()` --calls--> `dongle_blocklist_contains()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/device_blocklist.c
- `hfp_dlc_recv_cb()` --calls--> `dongle_hfp_ag_feed()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/hfp_ag.c

## Import Cycles
- None detected.

## Communities (92 total, 28 thin omitted)

### Community 0 - "a2dp_source.c"
Cohesion: 0.12
Nodes (40): a2dp_on_state_cb(), a2dp_sig_connected(), dongle_a2dp_remote_sep_t, dongle_a2dp_source_callbacks_t, dongle_a2dp_source_t, dongle_a2dp_stream_state_t, build_codec_config(), classify_codec() (+32 more)

### Community 1 - "protocol.mjs"
Cohesion: 0.16
Nodes (21): handleApplyProfile(), resetSnapshot(), AUDIO_CODEC, audioCodecLabel(), CAPABILITY, DUALSENSE_POLL_RATE, dualsensePollRateLabel(), formatAddress() (+13 more)

### Community 2 - "argparse"
Cohesion: 0.16
Nodes (11): FakeDevice, make_state(), UsbDeviceCheckTests, address(), format_address(), main(), check_device(), ControllerState (+3 more)

### Community 3 - "windows.ps1"
Cohesion: 0.14
Nodes (41): ConvertFrom-JUnitXml(), ConvertTo-NormalizedPathForCompare(), Find-BouffaloSdkBase(), Find-CMakeTools(), Find-CommandExe(), Find-FirmwareTools(), Find-FirstExistingFile(), Find-HostCompilerInfo() (+33 more)

### Community 4 - "bluetooth.c"
Cohesion: 0.05
Nodes (26): a2dp_open_media_cb(), a2dp_send_l2cap(), a2dp_sig_recv(), a2dp_sig_send_cb(), allow_role_switch(), configure_packet_type(), configure_qos(), configure_supervision_timeout() (+18 more)

### Community 5 - "usb_hid_transport.c"
Cohesion: 0.13
Nodes (27): dongle_usb_hid_get_feature(), dongle_usb_hid_reply(), dongle_usb_hid_reply_seen(), dongle_usb_hid_reset(), dongle_usb_hid_set_feature(), dongle_usb_hid_take(), lock(), unlock() (+19 more)

### Community 6 - "time"
Cohesion: 0.14
Nodes (13): FakeDevice, make_test_image(), UsbOtaTests, decode_feature(), decode_frame(), encode_frame(), main(), probe() (+5 more)

### Community 7 - "usb_gamepad_check.py"
Cohesion: 0.12
Nodes (14): UsbGamepadCheckTests, check_gamepads(), wait_for(), check_gamepads_windows(), arm_read(), wait_for(), check_tick_rate(), find_windows_gamepads() (+6 more)

### Community 8 - "status_led.c"
Cohesion: 0.25
Nodes (5): dongle_status_led_set_ota(), dongle_status_led_start(), set_rgb_channel_enabled(), set_rgb_mask(), status_led_task()

### Community 9 - "bl616_pt_check.py"
Cohesion: 0.25
Nodes (8): _decode_name(), _extract_active_fw(), format_report(), _infer_base_offset(), inspect_dump(), main(), _parse_int_auto(), parse_table()

### Community 10 - "usb_hid_check.py"
Cohesion: 0.11
Nodes (26): HidCheckTests, _request(), block_device(), decode_blocklist(), decode_dualsense_metrics(), decode_mic_state(), decode_profile_state(), feature_fragments() (+18 more)

### Community 11 - "usb_gamepad.c"
Cohesion: 0.11
Nodes (27): dongle_bluetooth_local_address(), active_gamepad_count(), dongle_usb_gamepad_diagnostics(), dongle_usb_gamepad_dualsense_raw(), dongle_usb_gamepad_event(), dongle_usb_gamepad_ota_is_suspended(), dongle_usb_gamepad_test(), ds_poll_min_gap_ticks() (+19 more)

### Community 12 - "bumble_stress_test.py"
Cohesion: 0.11
Nodes (30): radio_state(), BumbleProcess, compute_radio_deltas(), disconnect_targets(), evaluate_audio_metrics(), evaluate_controller_metrics(), evaluate_heap_stability(), HardwareTestRunner (+22 more)

### Community 13 - "with"
Cohesion: 0.06
Nodes (37): concurrency, cancel-in-progress, group, name, runs-on, steps, name, runs-on (+29 more)

### Community 14 - "mic_pipeline.c"
Cohesion: 0.17
Nodes (17): dongle_mic_pipeline_desired_ds_slot(), dongle_mic_pipeline_desired_hfp_sco(), dongle_mic_pipeline_feed_dualsense_opus(), dongle_mic_pipeline_init(), dongle_mic_pipeline_metrics(), drain_opus_ring(), drain_sco_ring(), feed_sco_msbc_chunk() (+9 more)

### Community 15 - "output_profile_test.c"
Cohesion: 0.23
Nodes (17): axis12(), dongle_output_encode(), dongle_switch_reply(), le16(), stick(), stick12(), main(), read_le16_signed() (+9 more)

### Community 16 - "with"
Cohesion: 0.06
Nodes (37): GH_TOKEN, name, runs-on, steps, name, runs-on, steps, jobs (+29 more)

### Community 17 - "usb_ota_task"
Cohesion: 0.15
Nodes (25): dongle_bluetooth_active_audio_codec(), dongle_bluetooth_ready(), dongle_bluetooth_set_audio_codec(), abort_session(), begin_update(), finish_update(), handle_device_command(), handle_device_state() (+17 more)

### Community 18 - "usb_gamepad_backend_test.c"
Cohesion: 0.10
Nodes (13): assert_fifo_exclusivity(), deliver_out(), dongle_usb_profile(), dongle_usb_profile_dualsense_poll_rate(), dongle_usb_profile_gamepad_count(), dongle_usb_profile_gamepad_first_interface(), dongle_usb_profile_gamepad_out_ep(), dongle_usb_profile_mgmt_interface() (+5 more)

### Community 19 - "xTaskNotifyGive"
Cohesion: 0.20
Nodes (18): dongle_bluetooth_dualsense_feature(), dongle_bluetooth_dualsense_metrics(), dongle_bluetooth_dualsense_mic_active(), dongle_bluetooth_send_dualsense_audio_haptics(), dongle_bluetooth_send_dualsense_feature(), dongle_bluetooth_send_dualsense_output(), dongle_bluetooth_send_dualsense_output_ex(), dongle_bluetooth_set_dualsense_audio_mute() (+10 more)

### Community 21 - "app.mjs"
Cohesion: 0.12
Nodes (31): activateTab(), applyTheme(), capabilityNames(), discoveryEntries, elements, formatRumbleGainLabel(), handleApplyMicSource(), handleApplyRumbleGain() (+23 more)

### Community 22 - "usb_profiles.c"
Cohesion: 0.17
Nodes (25): dongle_bluetooth_set_usb_sample_rate(), audio_received(), usbd_audio_close(), usbd_audio_get_sampling_freq(), usbd_audio_open(), usbd_audio_set_sampling_freq(), dongle_usb_gamepad_generic_descriptor(), usb_ota_config_descriptor_callback() (+17 more)

### Community 23 - "deploy-pages.yml"
Cohesion: 0.07
Nodes (31): runs-on, steps, concurrency, cancel-in-progress, group, environment, needs, runs-on (+23 more)

### Community 24 - "main.c"
Cohesion: 0.20
Nodes (4): dongle_log_runtime_stats(), main(), vAssertCalled(), vAssertCalledAt()

### Community 25 - "ds_audio_task"
Cohesion: 0.29
Nodes (9): dongle_bluetooth_dualsense_headset_plugged(), ds_audio_task(), clamp_s16(), clamp_s8(), dongle_ds_audio_build_report_39(), dongle_ds_audio_decimate_haptics(), dongle_ds_audio_resample_512_480(), main() (+1 more)

### Community 26 - "settings_store.c"
Cohesion: 0.08
Nodes (34): dongle_app_task(), dongle_settings_store_close(), dongle_settings_store_init(), dongle_settings_store_load(), dongle_settings_store_save(), partition_state(), store_give(), store_take() (+26 more)

### Community 27 - "steps"
Cohesion: 0.08
Nodes (23): default, description, required, description, inputs, board, out-dir, name (+15 more)

### Community 28 - "usb_ota_service.c"
Cohesion: 0.17
Nodes (7): package_header_is_valid(), packet_checksum(), read_frame(), read_u16_le(), read_u32_le(), usb_read_byte(), usb_read_exact()

### Community 30 - "hfp_ag.c"
Cohesion: 0.30
Nodes (9): dongle_hfp_ag_feed(), dongle_hfp_ag_request_codec(), emit_str(), handle_line(), parse_codec_list(), parse_uint(), starts_with_ci(), main() (+1 more)

### Community 31 - "main"
Cohesion: 0.20
Nodes (6): DeepSeekRunnerTests, _fake_urlopen(), build_arg_parser(), load_dotenv_values(), main(), parse_review_verdict()

### Community 32 - "dongle_usb_ota_service_start"
Cohesion: 0.18
Nodes (21): load_blocklist(), load_prefs(), save_blocklist(), save_prefs(), dongle_codec_crc32(), dongle_codec_read_le32(), dongle_codec_write_le32(), blocklist_is_valid() (+13 more)

### Community 34 - "bluetooth_storage.c"
Cohesion: 0.36
Nodes (5): path_for(), __wrap_easyflash_init(), __wrap_ef_del_env(), __wrap_ef_get_env_blob_offset(), __wrap_ef_set_env_blob()

### Community 35 - "build_web_pages.mjs"
Cohesion: 0.16
Nodes (11): buildWebPages(), DEFAULT_OUT_DIR, DEFAULT_SOURCE_DIR, isInsideDir(), isSamePath(), REPO_ROOT, rewriteHtmlRefs(), rewriteJsRefs() (+3 more)

### Community 36 - "publish-nightly"
Cohesion: 0.25
Nodes (7): concurrency, cancel-in-progress, group, jobs, name, permissions, contents

### Community 37 - "pathlib"
Cohesion: 0.13
Nodes (5): Bl616PtCheckTests, _build_bfpt_table(), _build_dual_8k_dump(), _build_sbc_rtp_packet(), UsbAudioCheckTests

### Community 38 - "a2dp_encoder.c"
Cohesion: 0.08
Nodes (35): aac_target_bitrate(), dongle_a2dp_encoder_close(), dongle_a2dp_encoder_encode(), dongle_a2dp_encoder_frame_samples(), dongle_a2dp_encoder_ldac_eqmid(), dongle_a2dp_encoder_on_tx_congestion(), dongle_a2dp_encoder_on_tx_healthy(), dongle_a2dp_encoder_open() (+27 more)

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

### Community 47 - "bumble_dualsense.py"
Cohesion: 0.07
Nodes (21): build_feature_report(), build_input_report_01(), build_input_report_31(), ds_crc32(), DualSenseProtocolState, DualSenseTelemetry, main(), make_hid_sdp_records() (+13 more)

### Community 48 - "make_handlers"
Cohesion: 0.06
Nodes (25): build_codec_capabilities(), classify_configured_codec(), classify_configured_stream(), main(), parse_args(), resolve_profile_settings(), run_sink(), _disable_scan() (+17 more)

### Community 49 - "refreshAll"
Cohesion: 0.29
Nodes (20): appendLog(), handleBlockAddress(), handleDisconnectAddress(), handlePairDevice(), handleRemoveAudio(), handleRemoveSlot(), handleSelectSlot(), handleUnblockAddress() (+12 more)

### Community 50 - "vTaskNotifyGiveFromISR"
Cohesion: 0.22
Nodes (10): db_to_q15_gain(), dongle_usb_audio_event(), ds_audio_received(), fill_mic_frame(), mic_sent(), notify_ota_task(), usb_ota_event_handler(), usb_write() (+2 more)

### Community 51 - "dualsense.c"
Cohesion: 0.16
Nodes (27): gamepad_out_complete(), dongle_dualsense_bt_feature_to_usb(), dongle_dualsense_bt_to_usb_input(), dongle_dualsense_bt_unlock_leds(), dongle_dualsense_crc32(), dongle_dualsense_feature_size(), dongle_dualsense_from_ps4_output(), dongle_dualsense_from_switch_rumble() (+19 more)

### Community 52 - "dongle_usb_ota_service_start"
Cohesion: 0.13
Nodes (16): dongle_bluetooth_bind_blocklist(), dongle_bluetooth_set_rumble_gain(), dongle_bluetooth_storage_bind(), dongle_usb_audio_attach(), dongle_usb_audio_attach_headphone(), dongle_usb_audio_register(), dongle_usb_gamepad_attach(), dongle_usb_gamepad_register() (+8 more)

### Community 54 - "uart_monitor.py"
Cohesion: 0.31
Nodes (3): UartMonitorTest, main(), open_uart()

### Community 55 - "disconnected"
Cohesion: 0.26
Nodes (12): a2dp_on_controller_coex_changed(), channel_disconnected(), channel_peer(), control_connected(), disconnected(), dongle_bluetooth_connected(), effective_a2dp_codec(), input_connected() (+4 more)

### Community 56 - "publish-nightly"
Cohesion: 0.40
Nodes (5): publish-nightly, if, name, needs, runs-on

### Community 57 - "find_peer"
Cohesion: 0.16
Nodes (13): a2dp_media_connected(), a2dp_media_disconnected(), a2dp_on_error_cb(), a2dp_sig_disconnected(), accept_control(), accept_input(), audio_failure(), avdtp_l2cap_accept() (+5 more)

### Community 58 - "dualsense_haptics.c"
Cohesion: 0.21
Nodes (13): dongle_usb_audio_get_rumble_gain(), dongle_usb_audio_set_rumble_gain(), abs_diff_u8(), abs_s16_le(), dongle_ds_haptics_get_gain(), dongle_ds_haptics_init(), dongle_ds_haptics_process_4ch(), dongle_ds_haptics_set_gain() (+5 more)

### Community 59 - "hfp_ag_sync_mic_state"
Cohesion: 0.38
Nodes (7): hfp_ag_reset_state(), hfp_ag_sync_mic_state(), hfp_dlc_connected_cb(), hfp_dlc_disconnected_cb(), hfp_dlc_recv_cb(), hfp_rfcomm_tx(), dongle_hfp_ag_init()

### Community 60 - "usb_audio_check.py"
Cohesion: 0.13
Nodes (15): build_music_like_pcm(), build_sine_tone_pcm(), play_tone_stream_windows(), analyze_pcm16_mono(), analyze_sbc_rtp_packet(), _dongle_vid_pid_tags(), _find_windows_wave_device(), find_windows_wavein_device() (+7 more)

### Community 62 - "audio_stream.c"
Cohesion: 0.21
Nodes (13): copy_from_ring(), copy_into_ring(), dongle_audio_format_is_supported(), dongle_audio_sbc_rtp_timestamp(), dongle_audio_stream_init(), dongle_audio_stream_read(), dongle_audio_stream_reset(), dongle_audio_stream_write() (+5 more)

### Community 66 - "radio_task"
Cohesion: 0.10
Nodes (26): address_out(), alloc_idle_peer_locked(), avrcp_chain(), configure_page_scan_activity(), connected(), disable_default_link_policy(), dongle_bluetooth_command(), dongle_bluetooth_remove_audio() (+18 more)

### Community 67 - "suspend_other_tasks_for_ota"
Cohesion: 0.20
Nodes (18): vApplicationStackOverflowHook(), dongle_bluetooth_ota_is_suspended(), dongle_bluetooth_set_ota_suspended(), dongle_mic_pipeline_ota_is_suspended(), dongle_mic_pipeline_set_hfp_state(), dongle_mic_pipeline_set_ota_suspended(), dongle_mic_pipeline_set_source(), dongle_usb_audio_ota_is_suspended() (+10 more)

### Community 72 - "wireEvents"
Cohesion: 0.44
Nodes (10): disconnectClient(), handleAbortOta(), handleDiscover(), handleUploadOta(), setStatus(), stopAutoRefresh(), syncUiEnabled(), updateProfileCardSelection() (+2 more)

### Community 78 - "deepseek_runner.py"
Cohesion: 0.21
Nodes (4): capture_git_diff(), invoke_deepseek_api(), _redact_secret(), _resolve_git_executable()

### Community 81 - "Path"
Cohesion: 0.32
Nodes (4): build_user_prompt(), _forbidden_input_reason(), _format_numbered_file(), _read_text_input()

### Community 82 - "build_request_payload"
Cohesion: 0.25
Nodes (3): build_request_payload(), normalize_reasoning_effort(), role_system_prompt()

## Knowledge Gaps
- **28 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `radio_task()` connect `radio_task` to `a2dp_source.c`, `suspend_other_tasks_for_ota`, `bluetooth.c`, `mic_pipeline.c`, `xTaskNotifyGive`, `dualsense.c`, `disconnected`, `find_peer`, `hfp_ag_sync_mic_state`, `hfp_ag.c`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Are the 33 inferred relationships involving `usb_ota_task()` (e.g. with `dongle_log_runtime_stats()` and `dongle_bluetooth_audio_metrics()`) actually correct?**
  _`usb_ota_task()` has 33 INFERRED edges - model-reasoned connections that need verification._
- **Should `a2dp_source.c` be split into smaller, more focused modules?**
  _Cohesion score 0.12411347517730496 - nodes in this community are weakly interconnected._
- **Why does `usb_ota_task()` connect `usb_ota_task` to `dongle_usb_ota_service_start`, `radio_task`, `suspend_other_tasks_for_ota`, `bluetooth.c`, `dualsense_haptics.c`, `a2dp_encoder.c`, `usb_hid_transport.c`, `usb_gamepad.c`, `mic_pipeline.c`, `vTaskNotifyGiveFromISR`, `xTaskNotifyGive`, `dongle_usb_ota_service_start`, `usb_profiles.c`, `main.c`, `settings_store.c`, `usb_ota_service.c`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Are the 19 inferred relationships involving `radio_task()` (e.g. with `dongle_mic_pipeline_desired_ds_slot()` and `dongle_mic_pipeline_desired_hfp_sco()`) actually correct?**
  _`radio_task()` has 19 INFERRED edges - model-reasoned connections that need verification._
- **Should `windows.ps1` be split into smaller, more focused modules?**
  _Cohesion score 0.1406423034330011 - nodes in this community are weakly interconnected._
- **Why does `audio_task()` connect `a2dp_encoder.c` to `usb_audio.c`, `suspend_other_tasks_for_ota`, `bluetooth.c`, `vTaskNotifyGiveFromISR`, `usb_gamepad_backend_test.c`, `disconnected`, `audio_stream.c`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._