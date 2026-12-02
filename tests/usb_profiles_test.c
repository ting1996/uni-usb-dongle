#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "../firmware/src/usb_profiles.c"

#define CHECK(condition) do { if (!(condition)) { \
    fprintf(stderr, "line %d: %s\n", __LINE__, #condition); exit(1); \
} } while (0)

static TickType_t clock_ticks;
TickType_t xTaskGetTickCount(void) { return clock_ticks; }

static uint8_t mock_audio_codec;
void dongle_bluetooth_set_audio_codec(uint8_t codec) { mock_audio_codec = codec; }
uint8_t dongle_bluetooth_active_audio_codec(void) { return mock_audio_codec; }

static const uint8_t mock_generic_desc[100] = { 0x05, 0x01, 0x09, 0x05 };
uint16_t dongle_usb_gamepad_generic_descriptor(const uint8_t **descriptor)
{
    if (descriptor != NULL) {
        *descriptor = mock_generic_desc;
    }
    return (uint16_t)sizeof(mock_generic_desc);
}

static void verify_config_descriptor(uint8_t speed, uint8_t expected_intfs,
                                     bool expect_audio, uint8_t expected_gp,
                                     bool expect_hp_audio)
{
    const uint8_t *cfg = dongle_usb_profile_config(speed, false);
    CHECK(cfg[0] == 9U && cfg[1] == 2U);
    const uint16_t total_len = (uint16_t)cfg[2] | ((uint16_t)cfg[3] << 8U);
    const uint8_t num_intfs = cfg[4];
    CHECK(num_intfs == expected_intfs);
    CHECK(total_len >= 9U && total_len <= 512U);

    uint8_t seen_intfs[16] = { 0 };
    uint8_t max_intf = 0U;
    uint8_t seen_mgmt = 0U;
    size_t pos = 9U;
    while (pos < total_len) {
        const uint8_t dlen = cfg[pos];
        const uint8_t dtype = cfg[pos + 1U];
        CHECK(dlen >= 2U && pos + dlen <= total_len);
        if (dtype == 4U) {
            CHECK(dlen == 9U);
            const uint8_t intf_num = cfg[pos + 2U];
            const uint8_t alt = cfg[pos + 3U];
            CHECK(intf_num < expected_intfs);
            if (alt == 0U) {
                CHECK(seen_intfs[intf_num] == 0U);
                seen_intfs[intf_num] = 1U;
            }
            if (intf_num > max_intf) {
                max_intf = intf_num;
            }
            if (intf_num == dongle_usb_profile_mgmt_interface()) {
                ++seen_mgmt;
            }
        }
        pos += dlen;
    }
    CHECK(pos == total_len);
    for (uint8_t i = 0U; i < expected_intfs; ++i) {
        CHECK(seen_intfs[i] == 1U);
    }
    CHECK(seen_mgmt == 1U);
    CHECK(dongle_usb_profile_has_primary_audio() == expect_audio);
    CHECK(dongle_usb_profile_gamepad_count() == expected_gp);
    CHECK(dongle_usb_profile_has_headphone_audio() == expect_hp_audio);
}

static void apply_devices_now(uint8_t mask)
{
    (void)dongle_usb_profile_set_connected_devices(mask);
    if (dongle_usb_profile_pending()) {
        clock_ticks += 300U;
    } else if (transition == 1U) {
        clock_ticks += 300U;
    }
    if (dongle_usb_profile_pending()) {
        dongle_usb_profile_activate();
        dongle_usb_profile_complete(true);
    }
}

int main(void)
{
    clock_ticks = 100U;
    dongle_usb_profile_init(0xffU, 0U, 0U);
    CHECK(dongle_usb_profile() == DONGLE_PROFILE_GENERIC);
    CHECK(dongle_usb_profile_gamepad_count() == 0U);
    CHECK(!dongle_usb_profile_has_primary_audio());
    CHECK(dongle_usb_profile_mgmt_interface() == 0U);
    verify_config_descriptor(USB_SPEED_HIGH, 1U, false, 0U, false);
    verify_config_descriptor(USB_SPEED_FULL, 1U, false, 0U, false);

    const uint8_t profiles[] = {
        DONGLE_PROFILE_GENERIC,
        DONGLE_PROFILE_XINPUT,
        DONGLE_PROFILE_PS4,
        DONGLE_PROFILE_SWITCH,
        DONGLE_PROFILE_DUALSENSE,
    };
    for (size_t p = 0U; p < sizeof(profiles); ++p) {
        const uint8_t prof = profiles[p];
        clock_ticks += 1000U;
        CHECK(dongle_usb_profile_request(prof, 0U, false, 0U) == 0U);
        if (dongle_usb_profile_pending() || transition == 1U) {
            clock_ticks += 300U;
            CHECK(dongle_usb_profile_pending());
            dongle_usb_profile_activate();
            dongle_usb_profile_complete(true);
        }

        /* 0x00: no BT devices -> management HID only (1 interface). */
        apply_devices_now(0x00U);
        verify_config_descriptor(USB_SPEED_HIGH, 1U, false, 0U, false);
        if (prof == DONGLE_PROFILE_XINPUT) {
            CHECK(dongle_usb_profile_msos() == NULL);
        }

        /* 0x01: 1 controller, no BT headphone. */
        apply_devices_now(0x01U);
        if (prof == DONGLE_PROFILE_DUALSENSE) {
            /* DualSense 1-controller exposes DualSense 4ch audio (3) + GP (1) + Mgmt (1) = 5. */
            verify_config_descriptor(USB_SPEED_HIGH, 5U, true, 1U, false);
            CHECK(dongle_usb_profile_gamepad_first_interface() == 3U);
            CHECK(dongle_usb_profile_mgmt_interface() == 4U);
        } else {
            /* Non-DualSense 1-controller with no BT audio: GP (1) + Mgmt (1) = 2. */
            verify_config_descriptor(USB_SPEED_HIGH, 2U, false, 1U, false);
            CHECK(dongle_usb_profile_gamepad_first_interface() == 0U);
            CHECK(dongle_usb_profile_mgmt_interface() == 1U);
            if (prof == DONGLE_PROFILE_XINPUT) {
                const struct usb_msosv1_descriptor *msos = dongle_usb_profile_msos();
                CHECK(msos != NULL && msos->compat_id[16] == 0U);
            }
        }

        /* 0x03: 2 controllers, no BT headphone. */
        apply_devices_now(0x03U);
        if (prof == DONGLE_PROFILE_DUALSENSE) {
            verify_config_descriptor(USB_SPEED_HIGH, 6U, true, 2U, false);
        } else {
            verify_config_descriptor(USB_SPEED_HIGH, 3U, false, 2U, false);
            if (prof == DONGLE_PROFILE_XINPUT) {
                const struct usb_msosv1_descriptor *msos = dongle_usb_profile_msos();
                CHECK(msos != NULL && msos->compat_id[8] == 2U && msos->compat_id[16] == 0U && msos->compat_id[40] == 1U);
            }
        }

        /* 0x04: 0 controllers, 1 BT headphone -> Audio (3) + Mgmt (1) = 4. */
        apply_devices_now(0x04U);
        verify_config_descriptor(USB_SPEED_HIGH, 4U, true, 0U, false);
        CHECK(!dongle_usb_profile_has_dualsense_audio());
        CHECK(dongle_usb_profile_mgmt_interface() == 3U);
        if (prof == DONGLE_PROFILE_XINPUT) {
            CHECK(dongle_usb_profile_msos() == NULL);
        }

        /* 0x05: 1 controller + 1 BT headphone. */
        apply_devices_now(0x05U);
        if (prof == DONGLE_PROFILE_DUALSENSE) {
            /* Split audio: DS audio (3) + GP (1) + Mgmt (1) + HP audio (2) = 7. */
            verify_config_descriptor(USB_SPEED_HIGH, 7U, true, 1U, true);
        } else {
            verify_config_descriptor(USB_SPEED_HIGH, 5U, true, 1U, false);
            if (prof == DONGLE_PROFILE_XINPUT) {
                const struct usb_msosv1_descriptor *msos = dongle_usb_profile_msos();
                CHECK(msos != NULL && msos->compat_id[8] == 1U && msos->compat_id[16] == 3U);
            }
        }

        /* 0x07: 2 controllers + 1 BT headphone -> Audio (3) + 2 GP (2) + Mgmt (1) = 6. */
        apply_devices_now(0x07U);
        verify_config_descriptor(USB_SPEED_HIGH, 6U, true, 2U, false);
        if (prof == DONGLE_PROFILE_XINPUT) {
            const struct usb_msosv1_descriptor *msos = dongle_usb_profile_msos();
            CHECK(msos != NULL && msos->compat_id[8] == 2U && msos->compat_id[16] == 3U && msos->compat_id[40] == 4U);
        }
    }

    /* Debounce & bounce cancellation: connect then disconnect within 300 ms. */
    apply_devices_now(0x00U);
    CHECK(dongle_usb_profile_set_connected_devices(0x01U));
    clock_ticks += 100U;
    CHECK(!dongle_usb_profile_pending());
    CHECK(!dongle_usb_profile_set_connected_devices(0x00U));
    clock_ticks += 300U;
    CHECK(!dongle_usb_profile_pending());

    /* Device change while transition == 2 (activating) re-triggers on complete(true). */
    CHECK(dongle_usb_profile_set_connected_devices(0x01U));
    clock_ticks += 300U;
    CHECK(dongle_usb_profile_pending());
    dongle_usb_profile_activate();
    /* Suppose BT disconnected during re-attach. */
    (void)dongle_usb_profile_set_connected_devices(0x00U);
    dongle_usb_profile_complete(true);
    CHECK(dongle_usb_profile_set_connected_devices(0x00U));
    clock_ticks += 300U;
    CHECK(dongle_usb_profile_pending());
    dongle_usb_profile_activate();
    dongle_usb_profile_complete(true);
    verify_config_descriptor(USB_SPEED_HIGH, 1U, false, 0U, false);

    puts("USB profiles tests passed");
    return 0;
}
