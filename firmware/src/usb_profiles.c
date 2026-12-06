#include "dongle/usb_profiles.h"
#include "dongle/a2dp_codec.h"
#include "dongle/bluetooth.h"
#include "dongle/usb_gamepad.h"
#include "dongle/usb_audio.h"
#include "FreeRTOS.h"
#include "task.h"
#include <string.h>

static volatile uint8_t active, requested, codec_requested, transition, failure;
static volatile uint8_t active_ds_poll, requested_ds_poll;
static volatile uint8_t saved_default;
static volatile bool persisted_default;
static volatile uint8_t active_gamepads = 0U, desired_gamepads = 0U;
static volatile bool active_audio = false, desired_audio = false;
static TickType_t apply_at;
static uint8_t config_fs[512], config_hs[512], config_other_fs[512], config_other_hs[512];
_Static_assert(9U + DONGLE_AUDIO_DESCRIPTOR_SIZE + 25U + 2U * 40U <= sizeof(config_fs),
               "profile config descriptor buffer too small");
_Static_assert(9U + DONGLE_DUALSENSE_AUDIO_DESCRIPTOR_SIZE + 32U + 25U +
               DONGLE_HEADPHONE_AUDIO_DESCRIPTOR_SIZE <= sizeof(config_fs),
               "dualsense audio config descriptor buffer too small");
static uint8_t device_descriptor[18] = {
    18,1,0,2,0xef,2,1,64,0xff,0xff,0xff,0xff,0x04,0x01,1,2,3,1
};

static const uint8_t ps4_report[] = {
    0x05,1,0x09,5,0xa1,1,0x85,1,
    0x09,0x30,0x09,0x31,0x09,0x32,0x09,0x35,
    0x15,0,0x26,0xff,0,0x75,8,0x95,4,0x81,2,
    0x09,0x39,0x15,0,0x25,7,0x75,4,0x95,1,0x81,0x42,
    0x05,9,0x19,1,0x29,14,0x15,0,0x25,1,0x75,1,0x95,14,0x81,2,
    0x06,0,0xff,0x09,0x20,0x75,6,0x95,1,0x25,0x3f,0x81,2,
    0x05,1,0x09,0x33,0x09,0x34,0x15,0,0x26,0xff,0,0x75,8,0x95,2,0x81,2,
    0x06,0,0xff,0x09,0x21,0x95,54,0x81,2,
    0x85,5,0x09,0x22,0x95,31,0x91,2,
    0x85,2,0x09,0x23,0x95,36,0xb1,2,
    0x85,3,0x09,0x24,0x95,47,0xb1,2,
    0x85,0x12,0x09,0x25,0x95,15,0xb1,2,
    0x85,0xa3,0x09,0x26,0x95,48,0xb1,2,0xc0
};
static const uint8_t switch_report[] = {
    0x05,1,0x09,5,0xa1,1,0x06,0,0xff,0x15,0,0x26,0xff,0,0x75,8,
    0x85,0x30,0x09,0x30,0x95,63,0x81,2,
    0x85,0x21,0x09,0x21,0x95,63,0x81,2,
    0x85,0x81,0x09,0x81,0x95,63,0x81,2,
    0x85,1,0x09,1,0x95,63,0x91,2,
    0x85,0x10,0x09,0x10,0x95,63,0x91,2,
    0x85,0x80,0x09,0x80,0x95,63,0x91,2,0xc0
};
static const uint8_t dualsense_report[] = {
    0x05,1,0x09,5,0xa1,1,
    0x85,1,
    0x09,0x30,0x09,0x31,0x09,0x32,0x09,0x35,
    0x09,0x33,0x09,0x34,
    0x15,0,0x26,0xff,0,0x75,8,0x95,6,0x81,2,
    0x06,0,0xff,0x09,0x20,0x95,1,0x81,2,
    0x05,1,0x09,0x39,0x15,0,0x25,7,0x35,0,0x46,0x3b,1,0x65,0x14,0x75,4,0x95,1,0x81,0x42,
    0x35,0,0x45,0,0x65,0,
    0x05,9,0x19,1,0x29,0x0f,0x15,0,0x25,1,0x75,1,0x95,0x0f,0x81,2,
    0x06,0,0xff,0x09,0x21,0x25,0x1f,0x75,5,0x95,1,0x81,2,
    0x09,0x22,0x26,0xff,0,0x75,8,0x95,0x35,0x81,2,
    0x85,2,0x09,0x23,0x95,0x2f,0x91,2,
    0x85,5,0x09,0x33,0x95,0x28,0xb1,2,
    0x85,8,0x09,0x34,0x95,0x2f,0xb1,2,
    0x85,9,0x09,0x24,0x95,0x13,0xb1,2,
    0x85,0x20,0x09,0x26,0x95,0x3f,0xb1,2,
    0x85,0x22,0x09,0x27,0x95,0x3f,0xb1,2,
    0x85,0x80,0x09,0x28,0x95,0x3f,0xb1,2,
    0x85,0x81,0x09,0x29,0x95,0x3f,0xb1,2,
    0x85,0x85,0x09,0x2d,0x95,0x02,0xb1,2,
    0xc0
};
/* XUSB compatible IDs for the gamepad interfaces (MI_03/MI_04 with audio,
 * MI_00/MI_01 without audio), not the audio or HID management interfaces.
 * Format follows Microsoft OS descriptors v1. */
static const uint8_t msos_string[] = {18,3,'M',0,'S',0,'F',0,'T',0,'1',0,'0',0,'0',0,0x20,0};
static const uint8_t compatible_ids_1_audio[] = {
    40,0,0,0,0,1,4,0,1,0,0,0,0,0,0,0,
    3,1,'X','U','S','B','1','0',0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
};
static const uint8_t compatible_ids_2_audio[] = {
    64,0,0,0,0,1,4,0,2,0,0,0,0,0,0,0,
    3,1,'X','U','S','B','1','0',0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
    4,1,'X','U','S','B','1','0',0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
};
static const uint8_t compatible_ids_1_noaudio[] = {
    40,0,0,0,0,1,4,0,1,0,0,0,0,0,0,0,
    0,1,'X','U','S','B','1','0',0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
};
static const uint8_t compatible_ids_2_noaudio[] = {
    64,0,0,0,0,1,4,0,2,0,0,0,0,0,0,0,
    0,1,'X','U','S','B','1','0',0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
    1,1,'X','U','S','B','1','0',0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
};
static const struct usb_msosv1_descriptor msos_1_audio = {
    .string = msos_string, .vendor_code = 0x20, .compat_id = compatible_ids_1_audio,
};
static const struct usb_msosv1_descriptor msos_2_audio = {
    .string = msos_string, .vendor_code = 0x20, .compat_id = compatible_ids_2_audio,
};
static const struct usb_msosv1_descriptor msos_1_noaudio = {
    .string = msos_string, .vendor_code = 0x20, .compat_id = compatible_ids_1_noaudio,
};
static const struct usb_msosv1_descriptor msos_2_noaudio = {
    .string = msos_string, .vendor_code = 0x20, .compat_id = compatible_ids_2_noaudio,
};

extern uint16_t dongle_usb_gamepad_generic_descriptor(const uint8_t **descriptor);

static void apply_device_identity(uint8_t profile)
{
    uint16_t vid = 0xffffU;
    uint16_t pid = 0xffffU;
    uint16_t bcd = 0x0104U;
    uint8_t iserial = 3U;
    uint8_t dev_class = 0xefU, dev_sub = 0x02U, dev_proto = 0x01U;
    if (profile == DONGLE_PROFILE_XINPUT) { vid = 0x045eU; pid = 0x028eU; }
    if (profile == DONGLE_PROFILE_PS4) { vid = 0x054cU; pid = 0x09ccU; }
    if (profile == DONGLE_PROFILE_SWITCH) { vid = 0x057eU; pid = 0x2009U; }
    if (profile == DONGLE_PROFILE_DUALSENSE) {
        vid = 0x054cU;
        pid = 0x0ce6U;
        if (dongle_usb_profile_has_dualsense_audio()) {
            bcd = 0x0100U;
            iserial = 0U;
            dev_class = 0x00U;
            dev_sub = 0x00U;
            dev_proto = 0x00U;
        } else {
            bcd = 0x0101U;
            iserial = 3U;
        }
    }
    device_descriptor[4] = dev_class;
    device_descriptor[5] = dev_sub;
    device_descriptor[6] = dev_proto;
    device_descriptor[8] = (uint8_t)(vid & 0xffU);
    device_descriptor[9] = (uint8_t)(vid >> 8U);
    device_descriptor[10] = (uint8_t)(pid & 0xffU);
    device_descriptor[11] = (uint8_t)(pid >> 8U);
    device_descriptor[12] = (uint8_t)(bcd & 0xffU);
    device_descriptor[13] = (uint8_t)(bcd >> 8U);
    device_descriptor[16] = iserial;
}

static uint8_t dualsense_ep_interval(bool hs, uint8_t poll_rate)
{
    if (poll_rate == DONGLE_DS_POLL_500HZ) {
        return (uint8_t)(hs ? 5U : 2U);
    }
    if (poll_rate == DONGLE_DS_POLL_750HZ) {
        return (uint8_t)(hs ? 4U : 1U);
    }
    return (uint8_t)(hs ? 6U : 4U);
}

void dongle_usb_profile_init(uint8_t saved_profile, uint8_t saved_codec, uint8_t saved_ds_poll_rate)
{
    if (saved_profile < DONGLE_PROFILE_COUNT) {
        active = saved_profile;
        requested = saved_profile;
        saved_default = saved_profile;
        persisted_default = true;
    } else {
        active = DONGLE_PROFILE_GENERIC;
        requested = DONGLE_PROFILE_GENERIC;
        saved_default = DONGLE_PROFILE_GENERIC;
        persisted_default = false;
    }
    const uint8_t init_poll = saved_ds_poll_rate < DONGLE_DS_POLL_RATE_COUNT
        ? saved_ds_poll_rate : (uint8_t)DONGLE_DS_POLL_250HZ;
    active_ds_poll = init_poll;
    requested_ds_poll = init_poll;
    codec_requested = saved_codec < DONGLE_AUDIO_CODEC_COUNT ? saved_codec : 0U;
    dongle_bluetooth_set_audio_codec(codec_requested);
    active_gamepads = 0U;
    desired_gamepads = 0U;
    active_audio = false;
    desired_audio = false;
    transition = 0U;
    failure = 0U;
    apply_device_identity(active);
}

dongle_output_profile_t dongle_usb_profile(void) { return active; }
dongle_dualsense_poll_rate_t dongle_usb_profile_dualsense_poll_rate(void)
{ return (dongle_dualsense_poll_rate_t)active_ds_poll; }
uint8_t dongle_usb_profile_gamepad_count(void) { return active_gamepads <= 2U ? active_gamepads : 0U; }
bool dongle_usb_profile_has_dualsense_audio(void)
{
    return active == DONGLE_PROFILE_DUALSENSE && dongle_usb_profile_gamepad_count() > 0U;
}
bool dongle_usb_profile_has_primary_audio(void)
{
    return dongle_usb_profile_has_dualsense_audio() || active_audio;
}
bool dongle_usb_profile_dualsense_split_audio(void)
{
    return active == DONGLE_PROFILE_DUALSENSE && dongle_usb_profile_gamepad_count() == 1U;
}
bool dongle_usb_profile_has_headphone_audio(void)
{
    return dongle_usb_profile_dualsense_split_audio() && active_audio;
}
uint8_t dongle_usb_profile_gamepad_first_interface(void)
{
    return dongle_usb_profile_has_primary_audio() ? 3U : 0U;
}
uint8_t dongle_usb_profile_mgmt_interface(void)
{
    return (uint8_t)(dongle_usb_profile_gamepad_first_interface() + dongle_usb_profile_gamepad_count());
}
uint8_t dongle_usb_profile_gamepad_out_ep(uint8_t slot)
{
    if (dongle_usb_profile_dualsense_split_audio()) {
        return 0x01U;
    }
    if (slot == 0U && dongle_usb_profile_gamepad_count() == 1U &&
        active != DONGLE_PROFILE_GENERIC) {
        return 0x02U;
    }
    return (uint8_t)(0x01U + slot);
}
uint16_t dongle_usb_profile_report_descriptor(const uint8_t **descriptor)
{
    if (active == DONGLE_PROFILE_PS4) { *descriptor = ps4_report; return sizeof(ps4_report); }
    if (active == DONGLE_PROFILE_SWITCH) { *descriptor = switch_report; return sizeof(switch_report); }
    if (active == DONGLE_PROFILE_DUALSENSE) { *descriptor = dualsense_report; return sizeof(dualsense_report); }
    return dongle_usb_gamepad_generic_descriptor(descriptor);
}
static bool usb_layout_matches_desired(void)
{
    const bool poll_changed =
        requested == DONGLE_PROFILE_DUALSENSE && active_ds_poll != requested_ds_poll;
    return active == requested &&
           active_gamepads == desired_gamepads &&
           active_audio == desired_audio &&
           !poll_changed;
}
bool dongle_usb_profile_set_connected_devices(uint8_t connected_mask)
{
    const uint8_t ctrl_mask = connected_mask & 0x03U;
    const uint8_t target_gp = ctrl_mask == 0x03U ? 2U : (ctrl_mask != 0U ? 1U : 0U);
    const bool target_audio = (connected_mask & 0x04U) != 0U;
    const bool changed = (target_gp != desired_gamepads) || (target_audio != desired_audio);
    desired_gamepads = target_gp;
    desired_audio = target_audio;
    if ((transition == 0U && !usb_layout_matches_desired()) ||
        (transition == 3U && changed && !usb_layout_matches_desired())) {
        requested = active;
        transition = 1U;
        apply_at = xTaskGetTickCount() + pdMS_TO_TICKS(300U);
    } else if (transition == 1U && changed && usb_layout_matches_desired()) {
        transition = 0U;
    }
    return transition == 1U;
}
uint8_t dongle_usb_profile_request(uint8_t profile, uint8_t codec, bool persist, uint8_t ds_poll_rate)
{
    if (profile >= DONGLE_PROFILE_COUNT || codec >= DONGLE_AUDIO_CODEC_COUNT ||
        (ds_poll_rate != 0xffU && ds_poll_rate >= DONGLE_DS_POLL_RATE_COUNT)) {
        return 1;
    }
    if (transition == 1 || transition == 2) return 3;
    requested = profile; codec_requested = codec; failure = 0;
    if (ds_poll_rate != 0xffU) {
        requested_ds_poll = ds_poll_rate;
    }
    dongle_bluetooth_set_audio_codec(codec_requested);
    if (persist) {
        saved_default = profile;
        persisted_default = true;
    }
    transition = usb_layout_matches_desired() ? 0U : 1U;
    if (transition == 0U) {
        active_ds_poll = requested_ds_poll;
    }
    apply_at = xTaskGetTickCount() + pdMS_TO_TICKS(300);
    return 0;
}
size_t dongle_usb_profile_state(uint8_t out[12])
{
    const uint8_t flags = (uint8_t)((persisted_default ? 0x01U : 0U) |
                                    (active_gamepads == 2U ? 0x02U : 0U) |
                                    ((active_ds_poll & 0x03U) << 2U) |
                                    ((requested_ds_poll & 0x03U) << 4U) |
                                    0x40U);
    const uint8_t active_codec = dongle_bluetooth_active_audio_codec();
    const uint8_t state[12] = {0,1,active,requested,0x1f,codec_requested,
        active_codec,DONGLE_AUDIO_CODEC_MASK,transition,failure,
        saved_default,flags};
    memcpy(out, state, sizeof(state)); return sizeof(state);
}
bool dongle_usb_profile_pending(void)
{ return transition == 1 && (int32_t)(xTaskGetTickCount() - apply_at) >= 0; }
void dongle_usb_profile_complete(bool success)
{ transition = success ? 0 : 3; failure = success ? 0 : 5; }
void dongle_usb_profile_activate(void)
{
    transition = 2; active = requested;
    active_ds_poll = requested_ds_poll;
    active_gamepads = desired_gamepads <= 2U ? desired_gamepads : 0U;
    active_audio = desired_audio;
    apply_device_identity(active);
}
const uint8_t *dongle_usb_profile_device(void) { return device_descriptor; }
const struct usb_msosv1_descriptor *dongle_usb_profile_msos(void)
{
    const uint8_t gp = dongle_usb_profile_gamepad_count();
    if (gp == 0U) {
        return NULL;
    }
    if (dongle_usb_profile_has_primary_audio()) {
        return gp == 2U ? &msos_2_audio : &msos_1_audio;
    }
    return gp == 2U ? &msos_2_noaudio : &msos_1_noaudio;
}
static const uint8_t audio_fs[] = { DONGLE_AUDIO_DESCRIPTOR(1) };
static const uint8_t audio_hs[] = { DONGLE_AUDIO_DESCRIPTOR(4) };
static const uint8_t ds_audio_split_fs[] = { DONGLE_DUALSENSE_AUDIO_DESCRIPTOR(1, 0x02) };
static const uint8_t ds_audio_split_hs[] = { DONGLE_DUALSENSE_AUDIO_DESCRIPTOR(4, 0x02) };
static const uint8_t ds_audio_merged_fs[] = { DONGLE_DUALSENSE_AUDIO_DESCRIPTOR(1, 0x03) };
static const uint8_t ds_audio_merged_hs[] = { DONGLE_DUALSENSE_AUDIO_DESCRIPTOR(4, 0x03) };
static const uint8_t hp_audio_fs[] = { DONGLE_HEADPHONE_AUDIO_DESCRIPTOR(5, 6, 1) };
static const uint8_t hp_audio_hs[] = { DONGLE_HEADPHONE_AUDIO_DESCRIPTOR(5, 6, 4) };

const uint8_t *dongle_usb_profile_config(uint8_t speed, bool other_speed)
{
    bool hs = speed == USB_SPEED_HIGH;
    uint8_t *out = other_speed ? (hs ? config_other_fs : config_other_hs) :
                                (hs ? config_hs : config_fs);
    if (other_speed) hs = !hs;
    size_t n = 9;
    const bool has_audio = dongle_usb_profile_has_primary_audio();
    const bool has_ds_audio = dongle_usb_profile_has_dualsense_audio();
    const bool split_audio = dongle_usb_profile_dualsense_split_audio();
    const bool has_hp_audio = dongle_usb_profile_has_headphone_audio();
    const uint8_t gp_first = dongle_usb_profile_gamepad_first_interface();
    const uint8_t gp_count = dongle_usb_profile_gamepad_count();
    const uint8_t mgmt_intf = dongle_usb_profile_mgmt_interface();
    if (has_audio) {
        if (has_ds_audio) {
            const uint8_t *ds_audio = split_audio
                ? (hs ? ds_audio_split_hs : ds_audio_split_fs)
                : (hs ? ds_audio_merged_hs : ds_audio_merged_fs);
            const size_t ds_len = split_audio ? sizeof(ds_audio_split_fs) : sizeof(ds_audio_merged_fs);
            memcpy(out + n, ds_audio, ds_len);
            n += ds_len;
        } else {
            memcpy(out + n, hs ? audio_hs : audio_fs, sizeof(audio_fs));
            n += sizeof(audio_fs);
        }
    }
    const uint8_t *report = NULL;
    uint16_t length = gp_count > 0U ? dongle_usb_profile_report_descriptor(&report) : 0U;
    for (unsigned i = 0; i < gp_count; ++i) {
        const uint8_t intf_num = (uint8_t)(gp_first + i);
        const uint8_t ep_in = (uint8_t)(0x81U + i);
        const uint8_t ep_out = dongle_usb_profile_gamepad_out_ep((uint8_t)i);
        if (active == DONGLE_PROFILE_XINPUT) {
            const uint8_t xusb[] = {
                9,4,intf_num,0,2,0xff,0x5d,1,0,
                17,0x21,0,1,1,0x25,ep_in,0x14,0,0,0,0,0x13,ep_out,8,0,0,
                7,5,ep_in,3,32,0,(uint8_t)(hs ? 6 : 4), 7,5,ep_out,3,32,0,(uint8_t)(hs ? 6 : 4)
            };
            memcpy(out + n, xusb, sizeof(xusb)); n += sizeof(xusb);
        } else {
            const bool extra = active != DONGLE_PROFILE_GENERIC;
            const bool has_out_ep = extra && ep_out != 0U;
            const uint8_t ep_interval = active == DONGLE_PROFILE_DUALSENSE
                ? dualsense_ep_interval(hs, active_ds_poll)
                : (uint8_t)(hs ? 6 : 4);
            const uint8_t hid[] = {
                9,4,intf_num,0,(uint8_t)(has_out_ep ? 2U : 1U),3,0,0,0,
                9,0x21,0x11,1,0,1,0x22,(uint8_t)(length & 255U),(uint8_t)(length >> 8U),
                7,5,ep_in,3,(uint8_t)(extra ? 64 : 10),0,ep_interval,
                7,5,ep_out,3,64,0,ep_interval
            };
            size_t size = sizeof(hid) - (has_out_ep ? 0U : 7U);
            memcpy(out + n, hid, size); n += size;
        }
    }
    const uint8_t management[] = {
        9,4,mgmt_intf,0,1,3,0,0,0, 9,0x21,0x11,1,0,1,0x22,23,0,
        7,5,0x85,3,64,0,(uint8_t)(hs ? 6 : 4)
    };
    memcpy(out + n, management, sizeof(management)); n += sizeof(management);
    if (has_hp_audio) {
        memcpy(out + n, hs ? hp_audio_hs : hp_audio_fs, sizeof(hp_audio_fs));
        n += sizeof(hp_audio_fs);
    }
    const uint8_t total_intfs = (uint8_t)((has_audio ? 3U : 0U) + gp_count + 1U + (has_hp_audio ? 2U : 0U));
    const uint8_t header[] = {9,(uint8_t)(other_speed ? 7 : 2),(uint8_t)(n & 255U),(uint8_t)(n >> 8U),total_intfs,1,0,0x80,50};
    memcpy(out, header, sizeof(header));
    return out;
}
