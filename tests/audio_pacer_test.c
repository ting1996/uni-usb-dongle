#include "dongle/audio_pacer.h"

#include <stdio.h>
#include <stdlib.h>

#define CHECK(expr)                                                                 \
    do {                                                                            \
        if (!(expr)) {                                                              \
            fprintf(stderr, "CHECK failed at line %d: %s\n", __LINE__, #expr);      \
            exit(1);                                                                \
        }                                                                           \
    } while (0)

static void run_drift_sim(int32_t drift_ppm, uint32_t rate_hz, size_t bt_frame_samples,
                          size_t buf_cap)
{
    dongle_audio_pacer_t pacer;
    dongle_audio_pacer_reset(&pacer);

    const size_t usb_frame_bytes = bt_frame_samples * 4U;
    const size_t target = dongle_audio_pacer_target_bytes(rate_hz, usb_frame_bytes, buf_cap);
    CHECK(target >= usb_frame_bytes * 2U);
    CHECK(target <= buf_cap / 4U);

    double avail_f = 0.0;
    uint64_t last_rx_us = 0ULL;
    unsigned underflows = 0U;
    unsigned overflows = 0U;
    const double bytes_per_us =
        ((double)rate_hz * 4.0 * (1.0 + (double)drift_ppm * 1e-6)) / 1e6;

    /* Simulate 60 s in 1 ms FreeRTOS ticks. */
    for (uint64_t now_us = 0ULL; now_us < 60000000ULL; now_us += 1000ULL) {
        avail_f += bytes_per_us * 1000.0;
        last_rx_us = now_us;
        if (avail_f > (double)buf_cap) {
            ++overflows;
            avail_f = (double)buf_cap;
        }
        for (unsigned iter = 0U; iter < 4U; ++iter) {
            bool udf = false;
            bool cong = false;
            const dongle_audio_pacer_action_t act = dongle_audio_pacer_step(
                &pacer, now_us, last_rx_us, (size_t)avail_f,
                usb_frame_bytes, bt_frame_samples, rate_hz, rate_hz,
                buf_cap, &udf, &cong);
            if (udf) {
                ++underflows;
            }
            if (act == DONGLE_AUDIO_PACER_SEND) {
                avail_f -= (double)usb_frame_bytes;
                if (avail_f < 0.0) {
                    avail_f = 0.0;
                }
            } else {
                break;
            }
        }
    }

    CHECK(underflows == 0U);
    CHECK(overflows == 0U);
}

static void test_aac_48k_clock_drift(void)
{
    run_drift_sim(200, 48000U, 1024U, 65536U);
    run_drift_sim(-200, 48000U, 1024U, 65536U);
    run_drift_sim(200, 48000U, 1024U, 32768U);
    run_drift_sim(-200, 48000U, 1024U, 32768U);
}

static void test_ldac_48k_and_96k_rf_stall(void)
{
    const uint32_t rates[2] = { 48000U, 96000U };
    const size_t caps[2] = { 65536U, 32768U };
    for (unsigned c = 0U; c < 2U; ++c) {
        for (unsigned r = 0U; r < 2U; ++r) {
            const uint32_t rate = rates[r];
            const size_t buf_cap = caps[c];
            const size_t frame_samples = 128U;
            const size_t frame_bytes = frame_samples * 4U;
            dongle_audio_pacer_t pacer;
            dongle_audio_pacer_reset(&pacer);

            double avail_f = 0.0;
            unsigned underflows = 0U;
            unsigned overflows = 0U;
            bool saw_congestion_hint = false;
            unsigned max_sends_per_ms = 0U;
            const double bytes_per_us = ((double)rate * 4.0) / 1e6;

            const uint64_t stall_us = (buf_cap >= 65536U) ? 80000ULL : 45000ULL;
            for (uint64_t now_us = 0ULL; now_us < 10000000ULL; now_us += 1000ULL) {
                avail_f += bytes_per_us * 1000.0;
                if (avail_f > (double)buf_cap) {
                    ++overflows;
                    avail_f = (double)buf_cap;
                }
                /* Inject an RF stall at t=2.0 s (80 ms for 64 KB, 45 ms for 32 KB). */
                if (now_us >= 2000000ULL && now_us < 2000000ULL + stall_us) {
                    continue;
                }
                unsigned sends_this_ms = 0U;
                for (unsigned iter = 0U; iter < 8U; ++iter) {
                    bool udf = false;
                    bool cong = false;
                    const dongle_audio_pacer_action_t act = dongle_audio_pacer_step(
                        &pacer, now_us, now_us, (size_t)avail_f,
                        frame_bytes, frame_samples, rate, rate,
                        buf_cap, &udf, &cong);
                    if (udf) ++underflows;
                    if (cong) saw_congestion_hint = true;
                    if (act == DONGLE_AUDIO_PACER_SEND) {
                        avail_f -= (double)frame_bytes;
                        ++sends_this_ms;
                    } else {
                        break;
                    }
                }
                if (sends_this_ms > max_sends_per_ms) {
                    max_sends_per_ms = sends_this_ms;
                }
            }
            CHECK(underflows == 0U);
            CHECK(overflows == 0U);
            CHECK(saw_congestion_hint);
            /* Catch-up should stay smoothly paced, never dumping 8 packets in 1 ms. */
            CHECK(max_sends_per_ms <= 3U);
        }
    }
}

static void test_usb_jitter_grace_and_pause_and_starvation(void)
{
    dongle_audio_pacer_t pacer;
    dongle_audio_pacer_reset(&pacer);
    const size_t frame_bytes = 4096U;
    const size_t buf_cap = 65536U;
    const size_t target = dongle_audio_pacer_target_bytes(48000U, frame_bytes, buf_cap);
    bool udf = false;
    bool cong = false;

    /* Prime */
    CHECK(dongle_audio_pacer_step(&pacer, 100000ULL, 100000ULL, target,
                                  frame_bytes, 1024U, 48000U, 48000U,
                                  buf_cap, &udf, &cong) == DONGLE_AUDIO_PACER_SEND);
    CHECK(pacer.primed);

    /* 4 ms USB ISOC jitter dip while USB active -> NO false underflow. */
    CHECK(dongle_audio_pacer_step(&pacer, 120000ULL, 120000ULL, 1024U,
                                  frame_bytes, 1024U, 48000U, 48000U,
                                  buf_cap, &udf, &cong) == DONGLE_AUDIO_PACER_WAIT);
    CHECK(!udf);
    CHECK(pacer.primed);
    CHECK(dongle_audio_pacer_step(&pacer, 124000ULL, 124000ULL, 1024U,
                                  frame_bytes, 1024U, 48000U, 48000U,
                                  buf_cap, &udf, &cong) == DONGLE_AUDIO_PACER_WAIT);
    CHECK(!udf);
    CHECK(pacer.primed);

    /* Starvation lasting >= 6 ms while USB active -> reports real underflow. */
    CHECK(dongle_audio_pacer_step(&pacer, 127000ULL, 127000ULL, 1024U,
                                  frame_bytes, 1024U, 48000U, 48000U,
                                  buf_cap, &udf, &cong) == DONGLE_AUDIO_PACER_WAIT);
    CHECK(udf);
    CHECK(!pacer.primed);

    /* Re-prime, then simulate 30 ms host pause -> clean re-prime, NO underflow. */
    CHECK(dongle_audio_pacer_step(&pacer, 200000ULL, 200000ULL, target,
                                  frame_bytes, 1024U, 48000U, 48000U,
                                  buf_cap, &udf, &cong) == DONGLE_AUDIO_PACER_SEND);
    CHECK(dongle_audio_pacer_step(&pacer, 230000ULL, 200000ULL, 0U,
                                  frame_bytes, 1024U, 48000U, 48000U,
                                  buf_cap, &udf, &cong) == DONGLE_AUDIO_PACER_WAIT);
    CHECK(!udf);
    CHECK(!pacer.primed);
}

int main(void)
{
    test_aac_48k_clock_drift();
    test_ldac_48k_and_96k_rf_stall();
    test_usb_jitter_grace_and_pause_and_starvation();
    puts("audio_pacer tests passed");
    return 0;
}
