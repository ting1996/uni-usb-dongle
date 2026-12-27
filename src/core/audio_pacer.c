#include "dongle/audio_pacer.h"

void dongle_audio_pacer_reset(dongle_audio_pacer_t *pacer)
{
    if (pacer == NULL) {
        return;
    }
    pacer->primed = false;
    pacer->next_send_us = 0ULL;
    pacer->starve_start_us = 0ULL;
}

size_t dongle_audio_pacer_target_bytes(uint32_t usb_rate_hz,
                                       size_t usb_frame_bytes,
                                       size_t buf_capacity_bytes)
{
    if (buf_capacity_bytes == 0U) {
        return 0U;
    }
    const uint32_t rate = usb_rate_hz ? usb_rate_hz : 44100U;
    size_t bytes_per_ms = (size_t)(((uint64_t)rate * 4ULL) / 1000ULL);
    if (bytes_per_ms == 0U) {
        bytes_per_ms = 1U;
    }
    const size_t min_for_frame = usb_frame_bytes * 2U + bytes_per_ms * 12U;
    size_t target = bytes_per_ms * 32U;
    if (min_for_frame > target) {
        target = min_for_frame;
    }
    const size_t max_target = buf_capacity_bytes / 4U;
    if (target > max_target) {
        target = max_target;
    }
    if (target < usb_frame_bytes && buf_capacity_bytes >= usb_frame_bytes) {
        target = usb_frame_bytes;
    }
    return target;
}

dongle_audio_pacer_action_t dongle_audio_pacer_step(
    dongle_audio_pacer_t *pacer,
    uint64_t now_us,
    uint64_t last_rx_us,
    size_t available_bytes,
    size_t usb_frame_bytes,
    size_t bt_frame_samples,
    uint32_t usb_rate_hz,
    uint32_t bt_rate_hz,
    size_t buf_capacity_bytes,
    bool *out_underflow,
    bool *out_congestion_hint)
{
    if (out_underflow != NULL) {
        *out_underflow = false;
    }
    if (out_congestion_hint != NULL) {
        *out_congestion_hint = false;
    }
    if (pacer == NULL || usb_frame_bytes == 0U || bt_frame_samples == 0U ||
        buf_capacity_bytes == 0U) {
        return DONGLE_AUDIO_PACER_WAIT;
    }

    const uint32_t usb_rate = usb_rate_hz ? usb_rate_hz : 44100U;
    const uint32_t bt_rate = bt_rate_hz ? bt_rate_hz : 44100U;
    size_t bytes_per_ms = (size_t)(((uint64_t)usb_rate * 4ULL) / 1000ULL);
    if (bytes_per_ms == 0U) {
        bytes_per_ms = 1U;
    }
    const size_t target_bytes =
        dongle_audio_pacer_target_bytes(usb_rate, usb_frame_bytes, buf_capacity_bytes);

    if (!pacer->primed) {
        if (available_bytes < target_bytes) {
            return DONGLE_AUDIO_PACER_WAIT;
        }
        pacer->primed = true;
        pacer->next_send_us = now_us;
        pacer->starve_start_us = 0ULL;
    }

    if (available_bytes < usb_frame_bytes) {
        if (now_us >= last_rx_us && (now_us - last_rx_us) > 20000ULL) {
            /* Clean host playback pause: re-prime without reporting an underrun. */
            pacer->primed = false;
            pacer->starve_start_us = 0ULL;
            return DONGLE_AUDIO_PACER_WAIT;
        }
        /* Active USB stream: allow brief ISOC jitter grace before declaring underrun. */
        if (pacer->starve_start_us == 0ULL) {
            pacer->starve_start_us = now_us;
            return DONGLE_AUDIO_PACER_WAIT;
        }
        if (now_us >= pacer->starve_start_us &&
            (now_us - pacer->starve_start_us) < 6000ULL) {
            return DONGLE_AUDIO_PACER_WAIT;
        }
        if (out_underflow != NULL) {
            *out_underflow = true;
        }
        pacer->primed = false;
        pacer->starve_start_us = 0ULL;
        return DONGLE_AUDIO_PACER_WAIT;
    }

    pacer->starve_start_us = 0ULL;

    const size_t emergency_water = (buf_capacity_bytes * 7U) / 8U;
    if (now_us < pacer->next_send_us && available_bytes < emergency_water) {
        return DONGLE_AUDIO_PACER_WAIT;
    }

    const uint64_t nominal_us =
        ((uint64_t)bt_frame_samples * 1000000ULL) / (uint64_t)bt_rate;
    const int64_t err_ms =
        ((int64_t)available_bytes - (int64_t)target_bytes) / (int64_t)bytes_per_ms;

    if (err_ms > 25 || available_bytes >= (buf_capacity_bytes / 2U)) {
        if (out_congestion_hint != NULL) {
            *out_congestion_hint = true;
        }
    }

    int32_t scale_pm;
    if (available_bytes >= emergency_water) {
        scale_pm = 800;
    } else if (err_ms > 50 || available_bytes >= (buf_capacity_bytes / 2U)) {
        scale_pm = 880;
    } else if (err_ms > 15) {
        scale_pm = (int32_t)(970 - ((err_ms - 15) * 90) / 35);
    } else if (err_ms >= -15) {
        scale_pm = (int32_t)(1000 - err_ms * 2);
    } else {
        int32_t s = (int32_t)(1030 + ((-err_ms - 15) * 30) / 15);
        scale_pm = s > 1060 ? 1060 : s;
    }

    uint64_t step_us = (nominal_us * (uint64_t)scale_pm) / 1000ULL;
    if (step_us < 500ULL) {
        step_us = 500ULL;
    }

    /* Anti-burst / anti-freeze schedule update. */
    if (now_us > pacer->next_send_us + nominal_us * 2ULL ||
        pacer->next_send_us > now_us + nominal_us) {
        pacer->next_send_us = now_us + step_us;
    } else {
        pacer->next_send_us += step_us;
    }

    return DONGLE_AUDIO_PACER_SEND;
}
