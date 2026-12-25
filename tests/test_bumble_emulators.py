import struct
import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / ".agents" / "skills" / "bumble-hw-bench" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import bumble_a2dp_sink as a2dp_sink
import bumble_dualsense as ds


class BumbleDualSenseEmulatorTests(unittest.TestCase):
    def test_starts_in_01_and_upgrades_to_31_on_get_report_05(self):
        state = ds.DualSenseProtocolState()
        tel = ds.DualSenseTelemetry(target_hz=250.0)
        bd = bytes([0xE8, 0x48, 0xB8, 0xC8, 0x20, 0x00])

        # Before GET_REPORT 0x05, controller emits basic 10-byte 0x01 report
        pdu, rep_id = state.next_input_pdu(seq=1, phase=0.2)
        self.assertEqual(rep_id, 0x01)
        self.assertEqual(len(pdu), 11)
        self.assertEqual(pdu[0], 0xA1)
        self.assertEqual(pdu[1], 0x01)
        self.assertEqual(pdu[6], 0x08)  # neutral hat switch

        # GET_REPORT Feature 0x05 triggers upgrade to 0x31
        resp, should_drop = state.handle_ctrl_sdu(b"\x43\x05", bd, tel)
        self.assertFalse(should_drop)
        self.assertIsNotNone(resp)
        assert resp is not None
        self.assertEqual(resp[0], 0xA3)
        self.assertEqual(resp[1], 0x05)
        self.assertEqual(len(resp), 42)
        expected_crc = ds.ds_crc32(0xA3, resp[1:38])
        got_crc = struct.unpack_from("<I", resp, 38)[0]
        self.assertEqual(got_crc, expected_crc)
        self.assertTrue(state.full_report_mode)
        self.assertTrue(tel.full_report_mode)

        # Now emits 78-byte 0x31 report with valid CRC32 and realistic fields
        pdu31, rep_id31 = state.next_input_pdu(
            seq=7,
            phase=0.5,
            sensor_ts=12345,
            headset_plugged=True,
            mic_muted=True,
        )
        self.assertEqual(rep_id31, 0x31)
        self.assertEqual(len(pdu31), 79)
        self.assertEqual(pdu31[0], 0xA1)
        self.assertEqual(pdu31[1], 0x31)
        self.assertEqual(struct.unpack_from("<I", pdu31, 29)[0], 12345)
        self.assertEqual(pdu31[34], 0x80)
        self.assertEqual(pdu31[38], 0x80)
        self.assertEqual(pdu31[54], 0x1A)
        self.assertEqual(pdu31[55], 0x0D)  # 0x01 | 0x04 | 0x08
        self.assertEqual(
            struct.unpack_from("<I", pdu31, 75)[0],
            ds.ds_crc32(0xA1, pdu31[1:75]),
        )

    def test_set_report_08_triggers_disconnect_trap(self):
        state = ds.DualSenseProtocolState(strict_feat_08=True)
        tel = ds.DualSenseTelemetry(target_hz=250.0)
        bd = bytes([1, 2, 3, 4, 5, 6])

        resp, should_drop = state.handle_ctrl_sdu(b"\x53\x08" + b"\x00" * 47, bd, tel)
        self.assertIsNone(resp)
        self.assertTrue(should_drop)
        self.assertEqual(tel.feat_08_disconnects, 1)

    def test_set_report_80_then_get_report_81_busy_then_done(self):
        state = ds.DualSenseProtocolState()
        tel = ds.DualSenseTelemetry(target_hz=250.0)
        bd = bytes([1, 2, 3, 4, 5, 6])

        payload = bytearray(64)
        payload[0] = 0x80
        payload[1] = 0x09  # cmd
        payload[2] = 0x02  # subcmd
        crc = ds.ds_crc32(0x53, bytes(payload[:60]))
        struct.pack_into("<I", payload, 60, crc)

        resp, should_drop = state.handle_ctrl_sdu(b"\x53" + bytes(payload), bd, tel)
        self.assertFalse(should_drop)
        self.assertEqual(resp, b"\x00")
        self.assertEqual(tel.feat_sets, 1)
        self.assertEqual(tel.rx_feat_crc_errors, 0)

        # First GET_REPORT 0x81 returns busy (buf[3] == 0x01)
        resp1, _ = state.handle_ctrl_sdu(b"\x43\x81", bd, tel)
        assert resp1 is not None
        self.assertEqual(resp1[0], 0xA3)
        self.assertEqual(resp1[1], 0x81)
        self.assertEqual(resp1[2], 0x09)
        self.assertEqual(resp1[3], 0x02)
        self.assertEqual(resp1[4], 0x01)  # busy
        self.assertEqual(struct.unpack_from("<I", resp1, 61)[0], ds.ds_crc32(0xA3, resp1[1:61]))

        # Second GET_REPORT 0x81 returns done (buf[3] == 0x00)
        resp2, _ = state.handle_ctrl_sdu(b"\x43\x81", bd, tel)
        assert resp2 is not None
        self.assertEqual(resp2[4], 0x00)  # done
        self.assertEqual(struct.unpack_from("<I", resp2, 61)[0], ds.ds_crc32(0xA3, resp2[1:61]))

    def test_handle_int_sdu_31_and_39_validation(self):
        state = ds.DualSenseProtocolState()
        tel = ds.DualSenseTelemetry(target_hz=500.0)

        # Valid 0x31 with rumble + LED flags
        out31 = bytearray(78)
        out31[0] = 0x31
        out31[2] = 0x03  # rumble flags
        out31[3] = 0x05  # led flags
        out31[4] = 0x80
        struct.pack_into("<I", out31, 74, ds.ds_crc32(0xA2, bytes(out31[:74])))
        state.handle_int_sdu(b"\xA2" + bytes(out31), tel)
        self.assertEqual(tel.rx_packets, 1)
        self.assertEqual(tel.rx_crc_errors, 0)
        self.assertEqual(tel.rx_rumble_packets, 1)
        self.assertEqual(tel.rx_led_packets, 1)

        # Valid 0x39 audio/haptics report (547 bytes payload + 0xA2 header = 548)
        out39 = bytearray(547)
        out39[0] = 0x39
        struct.pack_into("<I", out39, 543, ds.ds_crc32(0xA2, bytes(out39[:543])))
        state.handle_int_sdu(b"\xA2" + bytes(out39), tel)
        self.assertEqual(tel.rx_39_packets, 1)
        self.assertEqual(tel.rx_39_crc_errors, 0)

        # Corrupt 0x39 CRC
        out39[-1] ^= 0xFF
        state.handle_int_sdu(b"\xA2" + bytes(out39), tel)
        self.assertEqual(tel.rx_39_packets, 2)
        self.assertEqual(tel.rx_39_crc_errors, 1)


class BumbleA2dpSinkEmulatorTests(unittest.TestCase):
    def test_resolve_profile_settings_theatre_u_default(self):
        args = a2dp_sink.parse_args([])
        settings = a2dp_sink.resolve_profile_settings(args)
        self.assertEqual(settings["profile"], "theatre-u")
        self.assertEqual(settings["name"], "BRAVIA Theatre U")
        self.assertEqual(settings["class_of_device"], 0x240414)
        self.assertTrue(settings["enable_avrcp"])
        self.assertTrue(settings["enable_hfp"])
        self.assertTrue(settings["send_delay_report"])

    def test_resolve_profile_settings_overrides_and_generic(self):
        args_off = a2dp_sink.parse_args(["--no-avrcp", "--no-hfp", "--no-delay-report", "--name", "Custom TU"])
        settings_off = a2dp_sink.resolve_profile_settings(args_off)
        self.assertEqual(settings_off["name"], "Custom TU")
        self.assertFalse(settings_off["enable_avrcp"])
        self.assertFalse(settings_off["enable_hfp"])
        self.assertFalse(settings_off["send_delay_report"])

        args_gen = a2dp_sink.parse_args(["--profile", "generic"])
        settings_gen = a2dp_sink.resolve_profile_settings(args_gen)
        self.assertEqual(settings_gen["profile"], "generic")
        self.assertEqual(settings_gen["name"], "Bumble AX210 Headphone")
        self.assertEqual(settings_gen["class_of_device"], 0x240418)
        self.assertFalse(settings_gen["enable_avrcp"])
        self.assertFalse(settings_gen["enable_hfp"])
        self.assertFalse(settings_gen["send_delay_report"])

    def test_parse_args_reconnect_flags(self):
        args = a2dp_sink.parse_args(
            ["--profile", "theatre-u", "--reconnect-to", "AA:BB:CC:DD:EE:FF", "--initiate-avdtp"]
        )
        self.assertEqual(args.reconnect_to, "AA:BB:CC:DD:EE:FF")
        self.assertTrue(args.initiate_avdtp)


if __name__ == "__main__":
    unittest.main()
