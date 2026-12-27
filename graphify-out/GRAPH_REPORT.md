# Graph Report - uni-usb-dongle  (2026-12-27)

## Corpus Check
- 133 files · ~139,940 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: (none) 8, .bin 3, .ota 3)

## Summary
- 1747 nodes · 4504 edges · 96 communities (68 shown, 28 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 596 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a4281859`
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
- usb_gamepad_backend_test.c
- xTaskNotifyGive
- string
- app.mjs
- usb_profiles.c
- deploy-pages.yml
- main.c
- disconnected
- settings_store.c
- steps
- usb_ota_service.c
- hfp_ag.c
- deepseek_runner.py
- wireEvents
- resolve_profile_settings
- bluetooth_storage.c
- build_web_pages.mjs
- publish-nightly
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
- run_sink
- refreshAll
- usb_audio.c
- dualsense.c
- dongle_usb_ota_service_start
- RepoConfigTests
- uart_monitor.py
- publish-nightly
- find_peer
- dualsense_haptics.c
- radio_task
- usb_audio_check.py
- make_handlers
- BumbleA2dpSinkEmulatorTests
- radio_task
- suspend_other_tasks_for_ota
- sbc_encoder.h
- manage_role
- dongle_catalog_init
- BumbleStressTestUnitTests
- json
- prefs_codec.c
- UartCapture
- _FakeHttpResponse
- dongle_settings_decode
- pathlib
- gamepad_router_test.c
- AsyncRxStallGate
- classify_configured_stream
- SinkJitterBufferModel

## God Nodes (most connected - your core abstractions)
1. `usb_ota_task()` - 48 edges
2. `HardwareTestRunner` - 41 edges
3. `HidPort` - 36 edges
4. `radio_task()` - 36 edges
5. `disconnect_targets()` - 31 edges
6. `compute_radio_deltas()` - 29 edges
7. `read_radio_state_retry()` - 28 edges
8. `evaluate_audio_metrics()` - 27 edges
9. `_request()` - 27 edges
10. `set_live_codec()` - 25 edges

## Surprising Connections (you probably didn't know these)
- `a2dp_open_media_cb()` --calls--> `dongle_a2dp_source_media_connected()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c
- `a2dp_sig_recv()` --calls--> `dongle_a2dp_source_recv_signal()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c
- `main()` --calls--> `xTaskCreate()`  [INFERRED]
  firmware/main.c → tests/usb_gamepad_backend_test.c
- `dongle_usb_gamepad_attach()` --calls--> `usbd_hid_init_intf()`  [INFERRED]
  firmware/src/usb_gamepad.c → tests/usb_gamepad_backend_test.c
- `radio_task()` --calls--> `dongle_a2dp_source_connect()`  [INFERRED]
  firmware/src/bluetooth.c → src/core/a2dp_source.c

## Import Cycles
- None detected.

## Communities (96 total, 28 thin omitted)

### Community 0 - "a2dp_source.c"
Cohesion: 0.12
Nodes (41): a2dp_on_state_cb(), a2dp_sig_connected(), effective_a2dp_codec(), dongle_a2dp_remote_sep_t, dongle_a2dp_source_callbacks_t, dongle_a2dp_source_t, dongle_a2dp_stream_state_t, build_codec_config() (+33 more)

### Community 1 - "protocol.mjs"
Cohesion: 0.16
Nodes (21): handleApplyProfile(), resetSnapshot(), AUDIO_CODEC, audioCodecLabel(), CAPABILITY, DUALSENSE_POLL_RATE, dualsensePollRateLabel(), formatAddress() (+13 more)

### Community 2 - "argparse"
Cohesion: 0.15
Nodes (12): FakeDevice, make_state(), UsbDeviceCheckTests, address(), build_sink_profile_snapshot(), format_address(), main(), check_device() (+4 more)

### Community 3 - "windows.ps1"
Cohesion: 0.14
Nodes (41): ConvertFrom-JUnitXml(), ConvertTo-NormalizedPathForCompare(), Find-BouffaloSdkBase(), Find-CMakeTools(), Find-CommandExe(), Find-FirmwareTools(), Find-FirstExistingFile(), Find-HostCompilerInfo() (+33 more)

### Community 4 - "bluetooth.c"
Cohesion: 0.04
Nodes (24): a2dp_media_disconnected(), a2dp_open_media_cb(), a2dp_send_l2cap(), a2dp_sig_recv(), a2dp_sig_send_cb(), dongle_bluetooth_active_audio_codec(), dongle_bluetooth_bind_blocklist(), dongle_bluetooth_disconnect_address() (+16 more)

### Community 5 - "usb_hid_transport.c"
Cohesion: 0.12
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
Cohesion: 0.24
Nodes (8): _decode_name(), _extract_active_fw(), format_report(), _infer_base_offset(), inspect_dump(), main(), _parse_int_auto(), parse_table()

### Community 10 - "usb_hid_check.py"
Cohesion: 0.12
Nodes (25): HidCheckTests, _request(), block_device(), decode_blocklist(), decode_dualsense_metrics(), decode_mic_state(), decode_profile_state(), feature_fragments() (+17 more)

### Community 11 - "usb_gamepad.c"
Cohesion: 0.10
Nodes (33): dongle_bluetooth_local_address(), dongle_mic_pipeline_set_source(), active_gamepad_count(), dongle_usb_gamepad_diagnostics(), dongle_usb_gamepad_dualsense_raw(), dongle_usb_gamepad_event(), dongle_usb_gamepad_generic_descriptor(), dongle_usb_gamepad_sink() (+25 more)

### Community 12 - "bumble_stress_test.py"
Cohesion: 0.10
Nodes (34): radio_state(), build_music_like_pcm(), build_sine_tone_pcm(), BumbleProcess, compute_radio_deltas(), disconnect_targets(), evaluate_audio_metrics(), evaluate_controller_metrics() (+26 more)

### Community 13 - "with"
Cohesion: 0.06
Nodes (37): concurrency, cancel-in-progress, group, name, runs-on, steps, name, runs-on (+29 more)

### Community 14 - "mic_pipeline.c"
Cohesion: 0.12
Nodes (18): dongle_mic_pipeline_desired_ds_slot(), dongle_mic_pipeline_desired_hfp_sco(), dongle_mic_pipeline_feed_dualsense_opus(), dongle_mic_pipeline_init(), dongle_mic_pipeline_metrics(), drain_opus_ring(), drain_sco_ring(), feed_sco_msbc_chunk() (+10 more)

### Community 15 - "output_profile_test.c"
Cohesion: 0.23
Nodes (17): axis12(), dongle_output_encode(), dongle_switch_reply(), le16(), stick(), stick12(), main(), read_le16_signed() (+9 more)

### Community 16 - "with"
Cohesion: 0.06
Nodes (37): GH_TOKEN, name, runs-on, steps, name, runs-on, steps, jobs (+29 more)

### Community 18 - "usb_gamepad_backend_test.c"
Cohesion: 0.10
Nodes (13): gamepad_complete(), assert_fifo_exclusivity(), complete_both(), deliver_out(), dongle_usb_profile(), dongle_usb_profile_dualsense_poll_rate(), dongle_usb_profile_gamepad_out_ep(), dongle_usb_profile_report_descriptor() (+5 more)

### Community 19 - "xTaskNotifyGive"
Cohesion: 0.18
Nodes (18): dongle_bluetooth_dualsense_feature(), dongle_bluetooth_dualsense_metrics(), dongle_bluetooth_dualsense_mic_active(), dongle_bluetooth_send_dualsense_audio_haptics(), dongle_bluetooth_send_dualsense_feature(), dongle_bluetooth_send_dualsense_output(), dongle_bluetooth_send_dualsense_output_ex(), dongle_bluetooth_set_dualsense_audio_mute() (+10 more)

### Community 20 - "string"
Cohesion: 0.19
Nodes (7): clamp_s16(), clamp_s8(), dongle_ds_audio_build_report_39(), dongle_ds_audio_decimate_haptics(), dongle_ds_audio_resample_512_480(), main(), read_le32()

### Community 21 - "app.mjs"
Cohesion: 0.12
Nodes (31): activateTab(), applyTheme(), capabilityNames(), discoveryEntries, elements, formatRumbleGainLabel(), handleApplyMicSource(), handleApplyRumbleGain() (+23 more)

### Community 22 - "usb_profiles.c"
Cohesion: 0.15
Nodes (29): dongle_bluetooth_set_audio_codec(), usbd_audio_get_sampling_freq(), apply_device_identity(), dongle_usb_profile_activate(), dongle_usb_profile_complete(), dongle_usb_profile_config(), dongle_usb_profile_dualsense_split_audio(), dongle_usb_profile_gamepad_count() (+21 more)

### Community 23 - "deploy-pages.yml"
Cohesion: 0.07
Nodes (31): runs-on, steps, concurrency, cancel-in-progress, group, environment, needs, runs-on (+23 more)

### Community 24 - "main.c"
Cohesion: 0.14
Nodes (5): dongle_log_runtime_stats(), main(), vApplicationStackOverflowHook(), vAssertCalled(), vAssertCalledAt()

### Community 25 - "disconnected"
Cohesion: 0.31
Nodes (11): a2dp_on_controller_coex_changed(), channel_disconnected(), channel_peer(), connected_controllers_locked(), control_connected(), disconnected(), dongle_bluetooth_connected(), dongle_bluetooth_connected_devices() (+3 more)

### Community 26 - "settings_store.c"
Cohesion: 0.19
Nodes (8): dongle_app_task(), dongle_settings_store_close(), dongle_settings_store_init(), dongle_settings_store_load(), dongle_settings_store_save(), partition_state(), store_give(), store_take()

### Community 27 - "steps"
Cohesion: 0.08
Nodes (23): default, description, required, description, inputs, board, out-dir, name (+15 more)

### Community 28 - "usb_ota_service.c"
Cohesion: 0.10
Nodes (30): avrcp_chain(), dongle_bluetooth_command(), dongle_bluetooth_ready(), dongle_usb_audio_is_streaming(), abort_session(), begin_update(), dongle_usb_ota_active(), finish_update() (+22 more)

### Community 30 - "hfp_ag.c"
Cohesion: 0.30
Nodes (9): dongle_hfp_ag_feed(), dongle_hfp_ag_request_codec(), emit_str(), handle_line(), parse_codec_list(), parse_uint(), starts_with_ci(), main() (+1 more)

### Community 31 - "deepseek_runner.py"
Cohesion: 0.08
Nodes (17): DeepSeekRunnerTests, _fake_urlopen(), build_arg_parser(), build_request_payload(), build_user_prompt(), capture_git_diff(), _forbidden_input_reason(), _format_numbered_file() (+9 more)

### Community 32 - "wireEvents"
Cohesion: 0.44
Nodes (10): disconnectClient(), handleAbortOta(), handleDiscover(), handleUploadOta(), setStatus(), stopAutoRefresh(), syncUiEnabled(), updateProfileCardSelection() (+2 more)

### Community 33 - "resolve_profile_settings"
Cohesion: 0.40
Nodes (3): main(), parse_args(), resolve_profile_settings()

### Community 34 - "bluetooth_storage.c"
Cohesion: 0.27
Nodes (6): dongle_bluetooth_storage_bind(), path_for(), __wrap_easyflash_init(), __wrap_ef_del_env(), __wrap_ef_get_env_blob_offset(), __wrap_ef_set_env_blob()

### Community 35 - "build_web_pages.mjs"
Cohesion: 0.16
Nodes (11): buildWebPages(), DEFAULT_OUT_DIR, DEFAULT_SOURCE_DIR, isInsideDir(), isSamePath(), REPO_ROOT, rewriteHtmlRefs(), rewriteJsRefs() (+3 more)

### Community 36 - "publish-nightly"
Cohesion: 0.25
Nodes (7): concurrency, cancel-in-progress, group, jobs, name, permissions, contents

### Community 38 - "a2dp_encoder.c"
Cohesion: 0.06
Nodes (56): aac_target_bitrate(), dongle_a2dp_encoder_close(), dongle_a2dp_encoder_encode(), dongle_a2dp_encoder_frame_samples(), dongle_a2dp_encoder_ldac_eqmid(), dongle_a2dp_encoder_on_tx_congestion(), dongle_a2dp_encoder_on_tx_healthy(), dongle_a2dp_encoder_open() (+48 more)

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

### Community 48 - "run_sink"
Cohesion: 0.12
Nodes (9): build_codec_capabilities(), run_sink(), on_avdtp_connection(), on_connection(), on_hfp_dlc(), _run_slc(), on_sco_connection(), on_sco_request() (+1 more)

### Community 49 - "refreshAll"
Cohesion: 0.29
Nodes (20): appendLog(), handleBlockAddress(), handleDisconnectAddress(), handlePairDevice(), handleRemoveAudio(), handleRemoveSlot(), handleSelectSlot(), handleUnblockAddress() (+12 more)

### Community 50 - "usb_audio.c"
Cohesion: 0.13
Nodes (23): dongle_bluetooth_audio_metrics(), dongle_bluetooth_set_usb_sample_rate(), audio_received(), db_to_q15_gain(), dongle_usb_audio_diagnostics(), dongle_usb_audio_event(), dongle_usb_audio_get_rumble_gain(), dongle_usb_audio_last_tx_error() (+15 more)

### Community 51 - "dualsense.c"
Cohesion: 0.17
Nodes (26): dongle_dualsense_bt_feature_to_usb(), dongle_dualsense_bt_to_usb_input(), dongle_dualsense_bt_unlock_leds(), dongle_dualsense_crc32(), dongle_dualsense_feature_size(), dongle_dualsense_from_ps4_output(), dongle_dualsense_from_switch_rumble(), dongle_dualsense_from_xinput_output() (+18 more)

### Community 52 - "dongle_usb_ota_service_start"
Cohesion: 0.21
Nodes (12): dongle_bluetooth_set_rumble_gain(), dongle_usb_audio_attach(), dongle_usb_audio_attach_headphone(), dongle_usb_audio_register(), dongle_usb_audio_set_rumble_gain(), dongle_usb_gamepad_attach(), dongle_usb_gamepad_register(), attach_usb_stack() (+4 more)

### Community 53 - "RepoConfigTests"
Cohesion: 0.14
Nodes (4): M62FlashPlanTests, _parse_jobs(), _read(), RepoConfigTests

### Community 54 - "uart_monitor.py"
Cohesion: 0.31
Nodes (3): UartMonitorTest, main(), open_uart()

### Community 56 - "publish-nightly"
Cohesion: 0.40
Nodes (5): publish-nightly, if, name, needs, runs-on

### Community 57 - "find_peer"
Cohesion: 0.20
Nodes (11): a2dp_media_connected(), a2dp_on_error_cb(), a2dp_sig_disconnected(), accept_control(), accept_input(), audio_failure(), avdtp_l2cap_accept(), find_peer() (+3 more)

### Community 58 - "dualsense_haptics.c"
Cohesion: 0.26
Nodes (11): abs_diff_u8(), abs_s16_le(), dongle_ds_haptics_get_gain(), dongle_ds_haptics_init(), dongle_ds_haptics_process_4ch(), dongle_ds_haptics_set_gain(), env_to_motor(), update_envelope() (+3 more)

### Community 59 - "radio_task"
Cohesion: 0.27
Nodes (10): hfp_ag_reset_state(), hfp_ag_sync_mic_state(), hfp_dlc_connected_cb(), hfp_dlc_disconnected_cb(), radio_task(), release_sco_active_conn(), sco_hci_disconnect(), dongle_mic_pipeline_set_hfp_state() (+2 more)

### Community 60 - "usb_audio_check.py"
Cohesion: 0.19
Nodes (12): analyze_pcm16_mono(), analyze_sbc_rtp_packet(), _dongle_vid_pid_tags(), _find_windows_wave_device(), find_windows_wavein_device(), find_windows_waveout_device(), main(), pcm_device() (+4 more)

### Community 62 - "make_handlers"
Cohesion: 0.25
Nodes (12): _disable_scan(), make_handlers(), _abrupt_disconnect_after(), _avrcp_activity_loop(), on_rtp_open(), on_start(), _periodic_delay_report_loop(), _remote_seid() (+4 more)

### Community 66 - "radio_task"
Cohesion: 0.13
Nodes (14): address_out(), configure_page_scan_activity(), connected(), disable_default_link_policy(), dongle_bluetooth_remove_audio(), dongle_bluetooth_start(), inquiry_complete(), is_host_addr_blocked() (+6 more)

### Community 67 - "suspend_other_tasks_for_ota"
Cohesion: 0.28
Nodes (14): dongle_bluetooth_ota_is_suspended(), dongle_bluetooth_set_ota_suspended(), dongle_mic_pipeline_ota_is_suspended(), dongle_mic_pipeline_set_ota_suspended(), dongle_usb_audio_ota_is_suspended(), dongle_usb_audio_set_ota_suspended(), dongle_usb_gamepad_ota_is_suspended(), dongle_usb_gamepad_set_ota_suspended() (+6 more)

### Community 72 - "manage_role"
Cohesion: 0.13
Nodes (17): alloc_idle_peer_locked(), allow_role_switch(), configure_packet_type(), configure_qos(), configure_supervision_timeout(), keep_central(), manage_role(), next_retry_delay_ms() (+9 more)

### Community 78 - "dongle_catalog_init"
Cohesion: 0.36
Nodes (11): mutate_device_catalog(), dongle_catalog_init(), dongle_catalog_pair_controller(), dongle_catalog_remove_controller(), dongle_catalog_select_controller(), main(), test_duplicate_pairing_and_full_catalog_do_not_mutate_slots(), test_invalid_arguments_and_addresses_are_rejected() (+3 more)

### Community 81 - "json"
Cohesion: 0.21
Nodes (6): check_budgets(), _is_project_source(), main(), parse_args(), parse_elf32_regions(), parse_su_files()

### Community 82 - "prefs_codec.c"
Cohesion: 0.19
Nodes (20): load_blocklist(), load_prefs(), save_prefs(), dongle_codec_crc32(), dongle_codec_read_le32(), dongle_codec_write_le32(), blocklist_is_valid(), dongle_blocklist_add() (+12 more)

### Community 90 - "dongle_settings_decode"
Cohesion: 0.33
Nodes (9): catalog_is_valid(), dongle_settings_decode(), dongle_settings_encode(), read_crc32(), settings_crc32(), write_crc32(), main(), test_corrupt_data_is_rejected_without_changing_output() (+1 more)

### Community 91 - "pathlib"
Cohesion: 0.09
Nodes (8): Bl616PtCheckTests, _build_bfpt_table(), _build_dual_8k_dump(), BumbleDualSenseEmulatorTests, _build_synthetic_elf32(), FirmwareBudgetCheckTests, _build_sbc_rtp_packet(), UsbAudioCheckTests

### Community 93 - "gamepad_router_test.c"
Cohesion: 0.23
Nodes (6): dongle_gamepad_router_forward(), main(), pair_two_controllers(), test_invalid_arguments_and_rejected_output_are_reported(), test_reports_route_to_stable_indexes_independent_of_selection(), test_unpaired_or_misconfigured_slots_are_not_forwarded()

### Community 98 - "classify_configured_stream"
Cohesion: 0.50
Nodes (3): classify_configured_codec(), classify_configured_stream(), on_config()

## Knowledge Gaps
- **28 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `run_sink()` connect `run_sink` to `resolve_profile_settings`, `SinkJitterBufferModel`, `bumble_dualsense.py`, `make_handlers`, `AsyncRxStallGate`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Are the 33 inferred relationships involving `usb_ota_task()` (e.g. with `dongle_log_runtime_stats()` and `dongle_bluetooth_audio_metrics()`) actually correct?**
  _`usb_ota_task()` has 33 INFERRED edges - model-reasoned connections that need verification._
- **Should `a2dp_source.c` be split into smaller, more focused modules?**
  _Cohesion score 0.11591836734693878 - nodes in this community are weakly interconnected._
- **Why does `radio_task()` connect `radio_task` to `a2dp_source.c`, `radio_task`, `suspend_other_tasks_for_ota`, `bluetooth.c`, `manage_role`, `mic_pipeline.c`, `usb_audio.c`, `xTaskNotifyGive`, `dualsense.c`, `find_peer`, `usb_ota_service.c`, `hfp_ag.c`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `argparse` be split into smaller, more focused modules?**
  _Cohesion score 0.14855072463768115 - nodes in this community are weakly interconnected._
- **Why does `SinkJitterBufferModel` connect `SinkJitterBufferModel` to `run_sink`, `bumble_dualsense.py`, `AsyncRxStallGate`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Should `windows.ps1` be split into smaller, more focused modules?**
  _Cohesion score 0.1406423034330011 - nodes in this community are weakly interconnected._