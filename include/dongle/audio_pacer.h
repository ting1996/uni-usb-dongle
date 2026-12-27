#ifndef DONGLE_AUDIO_PACER_H
#define DONGLE_AUDIO_PACER_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef enum {
    DONGLE_AUDIO_PACER_WAIT = 0,
    DONGLE_AUDIO_PACER_SEND = 1,
} dongle_audio_pacer_action_t;

typedef struct {
    bool primed;
    uint64_t next_send_us;
    uint64_t starve_start_us;
} dongle_audio_pacer_t;

void dongle_audio_pacer_reset(dongle_audio_pacer_t *pacer);

size_t dongle_audio_pacer_target_bytes(uint32_t usb_rate_hz,
                                       size_t usb_frame_bytes,
                                       size_t buf_capacity_bytes);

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
    bool *out_congestion_hint);

#endif
