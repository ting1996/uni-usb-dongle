import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import bumble_stress_test as bst


class BumbleStressTestUnitTests(unittest.TestCase):
    def test_compute_radio_deltas_handles_32bit_wrap(self):
        before = {
            "usb_bytes": 0xFFFFFF00,
            "bluetooth_bytes": 1000,
            "underflows": 2,
            "overflows": 0,
            "audio_errors": 1,
        }
        after = {
            "usb_bytes": 0x00000100,
            "bluetooth_bytes": 5000,
            "underflows": 2,
            "overflows": 3,
            "audio_errors": 1,
        }
        deltas = bst.compute_radio_deltas(before, after)
        self.assertEqual(deltas["usb_bytes"], 0x200)
        self.assertEqual(deltas["bluetooth_bytes"], 4000)
        self.assertEqual(deltas["underflows"], 0)
        self.assertEqual(deltas["overflows"], 3)
        self.assertEqual(deltas["audio_errors"], 0)

    def test_evaluate_audio_metrics_pass_and_failures(self):
        good_deltas = {
            "usb_bytes": 1411200,
            "bluetooth_bytes": 1400000,
            "underflows": 0,
            "overflows": 0,
            "audio_errors": 0,
        }
        good_ax = {
            "sessions": [{"packets": 1200, "seq_gaps": 0, "codec_errors": 0, "avg_kbps": 606.0}],
        }
        self.assertEqual(bst.evaluate_audio_metrics(good_deltas, 1411200, good_ax), [])

        bad_deltas = {
            "usb_bytes": 1000,
            "bluetooth_bytes": 500,
            "underflows": 1,
            "overflows": 4,
            "audio_errors": 2,
        }
        bad_ax = {
            "sessions": [{"packets": 100, "seq_gaps": 3, "codec_errors": 1, "sink_underruns": 2, "sink_overruns": 4}],
        }
        failures = bst.evaluate_audio_metrics(bad_deltas, 1411200, bad_ax)
        self.assertEqual(len(failures), 9)
        self.assertTrue(any("overflows=4" in f for f in failures))
        self.assertTrue(any("seq_gaps=3" in f for f in failures))
        self.assertTrue(any("sink_underruns=2" in f for f in failures))
        self.assertTrue(any("sink_overruns=4" in f for f in failures))

    def test_evaluate_controller_metrics(self):
        self.assertEqual(
            bst.evaluate_controller_metrics({"tx_packets": 1000, "tx_errors": 0, "actual_hz": 495.0}, target_hz=500.0),
            [],
        )
        failures = bst.evaluate_controller_metrics({"tx_packets": 500, "tx_errors": 2, "actual_hz": 300.0}, target_hz=500.0)
        self.assertEqual(len(failures), 2)
        self.assertTrue(any("tx_errors=2" in f for f in failures))
        self.assertTrue(any("300.0 Hz" in f for f in failures))

        missing = bst.evaluate_controller_metrics(None, target_hz=250.0)
        self.assertEqual(missing, ["UB500 summary missing"])

        trap_failures = bst.evaluate_controller_metrics(
            {
                "tx_packets": 500,
                "tx_31_packets": 0,
                "tx_errors": 0,
                "actual_hz": 250.0,
                "feat_08_disconnects": 1,
                "rx_crc_errors": 2,
                "rx_39_crc_errors": 1,
                "rx_feat_crc_errors": 3,
                "feat_gets": 0,
            },
            target_hz=250.0,
            require_full_report_mode=True,
        )
        self.assertTrue(any("Feature 0x08" in f for f in trap_failures))
        self.assertTrue(any("rx_crc_errors=2" in f for f in trap_failures))
        self.assertTrue(any("rx_39_crc_errors=1" in f for f in trap_failures))
        self.assertTrue(any("rx_feat_crc_errors=3" in f for f in trap_failures))
        self.assertTrue(any("0x31" in f for f in trap_failures))
        self.assertTrue(any("GET_REPORT" in f for f in trap_failures))

    def test_scan_uart_anomalies(self):
        clean_log = "[RADIO] ready\n[AUDIO] stream started\n"
        self.assertEqual(bst.scan_uart_anomalies(clean_log), [])

        dirty_log = "[RADIO] ok\nGuru Meditation Error: Core 0 panic'ed\nassertion failed at foo.c:10\n[FATAL] FreeRTOS malloc failed (free=0)\n"
        hits = bst.scan_uart_anomalies(dirty_log)
        self.assertEqual(len(hits), 3)

    def test_parse_uart_heap_stats_and_evaluate_stability(self):
        stable_log = "[STATS] heap free=76116 min_ever=74000 up_s=5\n[STATS] heap free=76000 min_ever=73800 up_s=65\n"
        samples = bst.parse_uart_heap_stats(stable_log)
        self.assertEqual(len(samples), 2)
        self.assertEqual(samples[0], {"free": 76116, "min_ever": 74000, "up_s": 5})
        self.assertEqual(bst.evaluate_heap_stability(samples), [])

        leak_log = "[STATS] heap free=76000 min_ever=75000\n[STATS] heap free=72000 min_ever=72000\n"
        leak_samples = bst.parse_uart_heap_stats(leak_log)
        failures = bst.evaluate_heap_stability(leak_samples)
        self.assertEqual(len(failures), 1)
        self.assertIn("4000 bytes", failures[0])

    def test_resolve_scenarios(self):
        self.assertEqual(bst.resolve_scenarios("reliability", None), list(bst.RELIABILITY_SCENARIOS))
        self.assertEqual(bst.resolve_scenarios("edge", None), list(bst.EDGE_SCENARIOS))
        self.assertEqual(bst.resolve_scenarios("stress", None), list(bst.STRESS_SCENARIOS))
        self.assertEqual(bst.resolve_scenarios("all", None), list(bst.ALL_SCENARIOS))
        self.assertEqual(
            bst.resolve_scenarios("all", ["rel_audio_cycle", "stress_coex_soak", "rel_audio_cycle"]),
            ["rel_audio_cycle", "stress_coex_soak"],
        )
        with self.assertRaises(ValueError):
            bst.resolve_scenarios("all", ["nonexistent_scenario"])

    def test_build_sine_tone_pcm(self):
        pcm = bst.build_sine_tone_pcm(seconds=0.5, rate=44100, amplitude=8000)
        self.assertEqual(len(pcm), 22050 * 4)
        music = bst.build_music_like_pcm(seconds=0.5, rate=44100, amplitude=12000)
        self.assertEqual(len(music), 22050 * 4)
        self.assertIn("edge_ytmusic_long_ldac_soak", bst.EDGE_SCENARIOS)
        self.assertIn("edge_ytmusic_track_skip_cycles", bst.EDGE_SCENARIOS)
        self.assertIn("edge_ytmusic_rf_jitter_backpressure", bst.EDGE_SCENARIOS)
        self.assertIn("edge_tx_queue_stall_drop", bst.EDGE_SCENARIOS)
        self.assertIn("edge_idle_reconnect_leak", bst.EDGE_SCENARIOS)
        self.assertIn("edge_ds_device_initiated_reconnect", bst.EDGE_SCENARIOS)
        self.assertIn("edge_theatre_u_device_initiated_reconnect", bst.EDGE_SCENARIOS)
        self.assertIn("edge_real_devices_coex_reconnect_race", bst.EDGE_SCENARIOS)
        self.assertIn("edge_theatre_u_overrun_underrun_ldac_48k", bst.EDGE_SCENARIOS)
        self.assertIn("edge_theatre_u_overrun_underrun_aac_mtu679", bst.EDGE_SCENARIOS)
        self.assertIn("edge_theatre_u_ldac_96k_rf_burst", bst.EDGE_SCENARIOS)
        self.assertIn("edge_theatre_u_hfp_sco_a2dp_resume", bst.EDGE_SCENARIOS)
        self.assertIn("stress_rapid_reconnect_heap_leak", bst.STRESS_SCENARIOS)
        self.assertIn("stress_overnight_soak", bst.STRESS_SCENARIOS)

    def test_build_sink_profile_snapshot(self):
        import bluetooth_check as btc

        snap = btc.build_sink_profile_snapshot(
            {"headphone": "50:5E:5C:EC:C1:23", "streaming": True},
            {"avrcp_connected": True, "avrcp_volume": 80, "ldac_eqmid": 2, "last_tx_error": 0, "hfp_slc": True, "sco_active": False, "sco_msbc": True},
            {},
            {"active_codec": "ldac"},
        )
        self.assertEqual(snap["headphone"], "50:5E:5C:EC:C1:23")
        self.assertEqual(snap["active_codec"], "ldac")
        self.assertEqual(snap["ldac_eqmid"], 2)
        self.assertIn("--profile", snap["recommended_bumble_args"])
        self.assertIn("ldac,sbc", snap["recommended_bumble_args"])

    def test_parse_args_defaults(self):
        args = bst.parse_args(["--suite", "stress", "--cycles", "2", "--soak-duration", "45"])
        self.assertEqual(args.suite, "stress")
        self.assertEqual(args.cycles, 2)
        self.assertEqual(args.soak_duration, 45)
        self.assertEqual(args.ax210_transport, "usb:8087:0032")
        self.assertEqual(args.ub500_transport, "usb:2357:0604")
        self.assertEqual(args.ready_timeout, 45.0)
        self.assertEqual(args.connect_timeout, 30.0)
        self.assertFalse(args.remove_audio_first)
        self.assertEqual(args.soak_poll_rate, "250hz")

        args_override = bst.parse_args(
            ["--ready-timeout", "60", "--connect-timeout", "20", "--remove-audio-first", "--soak-poll-rate", "500hz"]
        )
        self.assertEqual(args_override.ready_timeout, 60.0)
        self.assertEqual(args_override.connect_timeout, 20.0)
        self.assertTrue(args_override.remove_audio_first)
        self.assertEqual(args_override.soak_poll_rate, "500hz")

    def test_parse_and_evaluate_ldac_abr_uart_stability(self):
        clean_log = (
            "[AUDIO] ldac abr eqmid=2->4 ceil=1 probe=1 txq=0 ret=0\n"
            "[AUDIO] ldac abr eqmid=4->3 ceil=1 probe=1 txq=0 ret=0\n"
            "[AUDIO] ldac abr eqmid=3->1 ceil=1 probe=1 txq=0 ret=0\n"
        )
        events = bst.parse_uart_ldac_abr_events(clean_log)
        self.assertEqual(len(events), 3)
        self.assertEqual(bst.evaluate_ldac_abr_stability(events, 20.0), [])

        constrained_log = (
            "[AUDIO] ldac abr eqmid=2->4 ceil=1 probe=1 txq=0 ret=0\n"
            "[AUDIO] ldac abr eqmid=4->2 ceil=2 probe=0 txq=3 ret=0\n"
            "[AUDIO] ldac abr eqmid=2->5 ceil=2 probe=0 txq=4 ret=0\n"
        )
        self.assertEqual(
            bst.evaluate_ldac_abr_stability(bst.parse_uart_ldac_abr_events(constrained_log), 20.0),
            [],
        )

        bad_ceil = "[AUDIO] ldac abr eqmid=2->5 ceil=5 probe=0 txq=4 ret=0\n"
        ceil_errs = bst.evaluate_ldac_abr_stability(bst.parse_uart_ldac_abr_events(bad_ceil), 20.0)
        self.assertTrue(any("ceiling below MQ" in e for e in ceil_errs))

        bad_hq = "[AUDIO] ldac abr eqmid=1->0 ceil=1 probe=1 txq=0 ret=0\n"
        hq_errs = bst.evaluate_ldac_abr_stability(bst.parse_uart_ldac_abr_events(bad_hq), 20.0)
        self.assertTrue(any("illegal HQ" in e for e in hq_errs))

        thrash_log = "\n".join(
            f"[AUDIO] ldac abr eqmid=2->4 ceil=2 probe=1 txq=0 ret=0" for _ in range(10)
        )
        thrash_errs = bst.evaluate_ldac_abr_stability(bst.parse_uart_ldac_abr_events(thrash_log), 20.0)
        self.assertTrue(any("thrashing" in e for e in thrash_errs))

    def test_bumble_process_fails_fast_on_early_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = bst.BumbleProcess(
                [sys.executable, "-c", "import sys; print('boom'); sys.exit(1)"],
                Path(tmp) / "report.json",
                "TestProc",
            )
            t0 = time.monotonic()
            with self.assertRaisesRegex(RuntimeError, "boom"):
                proc.start(ready_timeout=10.0)
            elapsed = time.monotonic() - t0
            self.assertLess(elapsed, 3.0)


if __name__ == "__main__":
    unittest.main()
