#include "dongle/a2dp_encoder.h"
#include "dongle/audio_pacer.h"
#include "dongle/audio_stream.h"

#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(expr)                                                                 \
    do {                                                                            \
        if (!(expr)) {                                                              \
            fprintf(stderr, "CHECK failed at line %d: %s\n", __LINE__, #expr);      \
            exit(1);                                                                \
        }                                                                           \
    } while (0)

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static uint32_t lcg_state = 0x12345678U;

static int16_t next_noise_s16(int amplitude)
{
    lcg_state = lcg_state * 1664525U + 1013904223U;
    const int32_t centered = (int32_t)((lcg_state >> 16) & 0xFFFFU) - 32768;
    return (int16_t)((centered * amplitude) / 32768);
}

static void fill_stress_pcm(int16_t *pcm, size_t frames, uint32_t rate_hz,
                            size_t frame_offset, unsigned mode)
{
    static const double freqs_l[6] = { 110.0, 220.0, 329.63, 440.0, 1318.5, 3520.0 };
    static const double freqs_r[6] = { 110.0, 221.5, 331.0,  440.0, 1325.0, 3535.0 };
    static const double weights[6] = { 0.28,  0.22,  0.16,   0.14,  0.12,   0.08 };
    const size_t beat = rate_hz / 2U;

    for (size_t i = 0U; i < frames; ++i) {
        const size_t idx = frame_offset + i;
        if (mode == 1U) {
            /* Silence-to-impulse transient bursts. */
            const int16_t s = ((idx % 1024U) < 48U) ? (int16_t)((idx & 1U) ? 28000 : -28000) : 0;
            pcm[i * 2U] = s;
            pcm[i * 2U + 1U] = (int16_t)-s;
            continue;
        }
        if (mode == 2U) {
            /* Broadband stereo white noise. */
            pcm[i * 2U] = next_noise_s16(20000);
            pcm[i * 2U + 1U] = next_noise_s16(20000);
            continue;
        }
        const double t = (double)idx / (double)rate_hz;
        const double bp = (double)(idx % (beat ? beat : 1U)) / (double)rate_hz;
        const double env = 0.65 + 0.35 * exp(-bp * 12.0);
        double lsum = 0.0;
        double rsum = 0.0;
        for (size_t k = 0U; k < 6U; ++k) {
            lsum += weights[k] * sin(2.0 * M_PI * freqs_l[k] * t);
            rsum += weights[k] * sin(2.0 * M_PI * freqs_r[k] * t + 0.4);
        }
        int32_t lv = (int32_t)llround(16000.0 * env * lsum);
        int32_t rv = (int32_t)llround(16000.0 * env * rsum);
        if (lv > 32767) lv = 32767;
        if (lv < -32767) lv = -32767;
        if (rv > 32767) rv = 32767;
        if (rv < -32767) rv = -32767;
        pcm[i * 2U] = (int16_t)lv;
        pcm[i * 2U + 1U] = (int16_t)rv;
    }
}

static uint16_t read_be16(const uint8_t *p)
{
    return (uint16_t)(((uint16_t)p[0] << 8) | p[1]);
}

static uint32_t read_be32(const uint8_t *p)
{
    return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) |
           ((uint32_t)p[2] << 8) | p[3];
}

static void test_aac_mtu_transient_stress(void)
{
    static const uint16_t mtus[3] = { 672U, 679U, 895U };
    static const uint32_t rates[2] = { 44100U, 48000U };
    int16_t pcm[1024 * 2];
    uint8_t pdu[1024];

    for (size_t m = 0U; m < 3U; ++m) {
        for (size_t r = 0U; r < 2U; ++r) {
            const uint16_t mtu = mtus[m];
            const uint32_t rate = rates[r];
            CHECK(dongle_a2dp_encoder_open(DONGLE_AUDIO_CODEC_AAC, rate, mtu, false) == 0);
            CHECK(dongle_a2dp_encoder_frame_samples() == 1024U);

            bool have_prev = false;
            uint16_t prev_seq = 0U;
            uint32_t prev_ts = 0U;
            for (size_t f = 0U; f < 150U; ++f) {
                const unsigned mode = (unsigned)((f / 50U) % 3U);
                fill_stress_pcm(pcm, 1024U, rate, f * 1024U, mode);
                size_t pdu_len = 0U;
                const int rc = dongle_a2dp_encoder_encode(
                    pcm, 1024U, pdu, sizeof(pdu), &pdu_len);
                CHECK(rc == 0);
                CHECK(pdu_len > 12U && pdu_len <= mtu);
                CHECK((pdu[1] & 0x80U) != 0U); /* RFC 3016 marker bit */
                CHECK((pdu[12] & 0x80U) == 0U); /* LATM useSameStreamMux == 0 */
                const uint16_t seq = read_be16(&pdu[2]);
                const uint32_t ts = read_be32(&pdu[4]);
                if (have_prev) {
                    CHECK(seq == (uint16_t)(prev_seq + 1U));
                    CHECK((uint32_t)(ts - prev_ts) == 1024U);
                }
                prev_seq = seq;
                prev_ts = ts;
                have_prev = true;
            }
            dongle_a2dp_encoder_close();
        }
    }
}

static void test_ldac_abr_ceiling_and_framing(void)
{
    static const uint32_t rates[3] = { 44100U, 48000U, 96000U };
    int16_t pcm[128 * 2];
    uint8_t pdu[1024];

    for (size_t r = 0U; r < 3U; ++r) {
        const uint32_t rate = rates[r];
        CHECK(dongle_a2dp_encoder_open(DONGLE_AUDIO_CODEC_LDAC, rate, 895U, false) == 0);
        CHECK(dongle_a2dp_encoder_frame_samples() == 128U);
        CHECK(dongle_a2dp_encoder_ldac_eqmid() == 2U); /* LDACBT_EQMID_MQ */

        /* Healthy callbacks at MQ must never probe Q1/Q0/SQ/HQ. */
        for (unsigned i = 0U; i < 5U; ++i) {
            dongle_a2dp_encoder_on_tx_healthy();
            CHECK(dongle_a2dp_encoder_ldac_eqmid() == 2U);
        }

        /* Stepdown MQ(2) -> Q2(5) -> Q3(6) and recover Q3 -> Q2 -> MQ. */
        dongle_a2dp_encoder_on_tx_congestion();
        CHECK(dongle_a2dp_encoder_ldac_eqmid() == 5U);
        dongle_a2dp_encoder_on_tx_congestion();
        CHECK(dongle_a2dp_encoder_ldac_eqmid() == 6U);
        dongle_a2dp_encoder_on_tx_healthy();
        CHECK(dongle_a2dp_encoder_ldac_eqmid() == 5U);
        dongle_a2dp_encoder_on_tx_healthy();
        CHECK(dongle_a2dp_encoder_ldac_eqmid() == 2U);
        dongle_a2dp_encoder_on_tx_healthy();
        CHECK(dongle_a2dp_encoder_ldac_eqmid() == 2U);

        const uint32_t ts_per_frame = (rate >= 88200U) ? 256U : 128U;
        bool have_prev = false;
        uint16_t prev_seq = 0U;
        uint32_t prev_ts = 0U;
        uint32_t prev_frames = 0U;
        unsigned packets = 0U;

        for (size_t f = 0U; f < 200U; ++f) {
            fill_stress_pcm(pcm, 128U, rate, f * 128U, 0U);
            size_t pdu_len = 0U;
            CHECK(dongle_a2dp_encoder_encode(pcm, 128U, pdu, sizeof(pdu), &pdu_len) == 0);
            if (pdu_len > 0U) {
                CHECK(pdu_len > 14U && pdu_len <= 895U);
                const uint8_t nfrm = (uint8_t)(pdu[12] & 0x0FU);
                CHECK(nfrm > 0U);
                CHECK(pdu[13] == 0xAAU);
                const uint16_t seq = read_be16(&pdu[2]);
                const uint32_t ts = read_be32(&pdu[4]);
                if (have_prev) {
                    CHECK(seq == (uint16_t)(prev_seq + 1U));
                    CHECK((uint32_t)(ts - prev_ts) == prev_frames * ts_per_frame);
                }
                prev_seq = seq;
                prev_ts = ts;
                prev_frames = nfrm;
                have_prev = true;
                ++packets;
            }
        }
        CHECK(packets > 10U);
        dongle_a2dp_encoder_close();
    }
}

typedef struct {
    double capacity_ms;
    double target_ms;
    double clock_drift_ppm;
    bool primed;
    double level_ms;
    unsigned underruns;
    unsigned overruns;
    bool have_last;
    double last_rx_ms;
    bool have_seq;
    uint16_t prev_seq;
    bool have_ts;
    uint32_t prev_ts;
    unsigned seq_gaps;
    unsigned packets;
} sink_jitter_buf_t;

static void sink_jb_init(sink_jitter_buf_t *jb, double capacity_ms,
                         double target_ms, double clock_drift_ppm)
{
    memset(jb, 0, sizeof(*jb));
    jb->capacity_ms = capacity_ms;
    jb->target_ms = target_ms;
    jb->clock_drift_ppm = clock_drift_ppm;
}

static void sink_jb_on_packet(sink_jitter_buf_t *jb, double now_ms,
                              uint32_t sample_rate_hz, dongle_audio_codec_t codec,
                              const uint8_t *pdu, size_t pdu_len)
{
    CHECK(pdu_len >= 12U);
    const uint16_t seq = read_be16(&pdu[2]);
    const uint32_t ts = read_be32(&pdu[4]);

    if (jb->have_seq) {
        const uint16_t diff = (uint16_t)(seq - jb->prev_seq);
        if (diff != 1U) {
            jb->seq_gaps += (diff > 1U) ? (unsigned)(diff - 1U) : 1U;
        }
    }
    jb->prev_seq = seq;
    jb->have_seq = true;

    uint32_t pkt_samples = (codec == DONGLE_AUDIO_CODEC_AAC) ? 1024U : 512U;
    if (jb->have_ts) {
        const uint32_t delta = ts - jb->prev_ts;
        if (delta > 0U && delta <= 48000U) {
            pkt_samples = delta;
        }
    }
    jb->prev_ts = ts;
    jb->have_ts = true;

    const double dt_ms = jb->have_last ? (now_ms - jb->last_rx_ms) : 0.0;
    jb->last_rx_ms = now_ms;
    jb->have_last = true;
    const double pkt_dur_ms = ((double)pkt_samples * 1000.0) / (double)sample_rate_hz;
    ++jb->packets;

    if (!jb->primed) {
        jb->level_ms += pkt_dur_ms;
        if (jb->level_ms >= jb->target_ms) {
            jb->primed = true;
        }
        return;
    }

    jb->level_ms -= dt_ms * (1.0 + jb->clock_drift_ppm * 1e-6);
    if (jb->level_ms < 0.0) {
        ++jb->underruns;
        jb->level_ms = pkt_dur_ms;
        jb->primed = (jb->level_ms >= jb->target_ms);
        return;
    }
    jb->level_ms += pkt_dur_ms;
    if (jb->level_ms > jb->capacity_ms) {
        ++jb->overruns;
        jb->level_ms = jb->capacity_ms;
    }
}

typedef struct {
    uint8_t data[1024];
    size_t len;
} sim_pkt_t;

static void run_closed_loop_case(dongle_audio_codec_t codec, uint16_t mtu,
                                 double clock_drift_ppm, uint64_t stall_every_us,
                                 uint64_t stall_dur_us)
{
    const uint32_t rate_hz = 44100U;
    uint8_t ring_storage[32768];
    const dongle_audio_format_t fmt = {
        .sample_rate_hz = rate_hz,
        .channels = 2U,
        .bits_per_sample = 16U,
    };
    dongle_audio_stream_t stream;
    dongle_audio_pacer_t pacer;
    sink_jitter_buf_t jb;
    CHECK(dongle_audio_stream_init(&stream, ring_storage, sizeof(ring_storage), &fmt) == DONGLE_AUDIO_STREAM_OK);
    dongle_audio_pacer_reset(&pacer);
    sink_jb_init(&jb, 180.0, 90.0, clock_drift_ppm);
    CHECK(dongle_a2dp_encoder_open(codec, rate_hz, mtu, false) == 0);

    const size_t bt_frames = dongle_a2dp_encoder_frame_samples();
    const size_t usb_bytes = bt_frames * 4U;

    sim_pkt_t txq[4];
    size_t txq_head = 0U;
    size_t txq_count = 0U;
    uint64_t link_next_tx_us = 0ULL;
    uint64_t last_congestion_us = 0ULL;
    uint64_t last_quality_up_us = 0ULL;

    unsigned m62_overflows = 0U;
    unsigned m62_underflows = 0U;
    unsigned enc_errors = 0U;
    double usb_sample_acc = 0.0;
    size_t produced_frames = 0U;
    int16_t gen_pcm[1024 * 2];
    int16_t enc_pcm[1024 * 2];
    uint8_t pdu[1024];

    const uint64_t sim_dur_us = 25000000ULL;
    for (uint64_t now_us = 0ULL; now_us < sim_dur_us; now_us += 1000ULL) {
        /* 1. Produce 1 ms of USB ISOC PCM. */
        usb_sample_acc += (double)rate_hz / 1000.0;
        size_t frames_now = (size_t)usb_sample_acc;
        if (frames_now > 1024U) frames_now = 1024U;
        if (frames_now > 0U) {
            usb_sample_acc -= (double)frames_now;
            fill_stress_pcm(gen_pcm, frames_now, rate_hz, produced_frames, 0U);
            produced_frames += frames_now;
            size_t written = 0U;
            CHECK(dongle_audio_stream_write(&stream, (const uint8_t *)gen_pcm,
                                            frames_now * 4U, &written) == DONGLE_AUDIO_STREAM_OK);
            if (written < frames_now * 4U) {
                ++m62_overflows;
            }
        }

        /* 2. Run M62 audio_task pacing + encoding + 4-deep BT tx_queue. */
        const size_t avail = atomic_load_explicit(&stream.write_cursor, memory_order_acquire) -
                             atomic_load_explicit(&stream.read_cursor, memory_order_relaxed);
        bool udf = false;
        bool cong = false;
        if (dongle_audio_pacer_step(&pacer, now_us, now_us, avail, usb_bytes, bt_frames,
                                    rate_hz, rate_hz, sizeof(ring_storage),
                                    &udf, &cong) == DONGLE_AUDIO_PACER_SEND) {
            size_t got = 0U;
            CHECK(dongle_audio_stream_read(&stream, (uint8_t *)enc_pcm, usb_bytes, &got) == DONGLE_AUDIO_STREAM_OK);
            CHECK(got == usb_bytes);
            size_t pdu_len = 0U;
            if (dongle_a2dp_encoder_encode(enc_pcm, bt_frames, pdu, sizeof(pdu), &pdu_len) != 0) {
                ++enc_errors;
            } else if (pdu_len > 0U) {
                if (txq_count < 4U) {
                    const size_t tail = (txq_head + txq_count) % 4U;
                    memcpy(txq[tail].data, pdu, pdu_len);
                    txq[tail].len = pdu_len;
                    ++txq_count;
                } else {
                    cong = true;
                    ++enc_errors;
                }
                if (cong && (now_us - last_congestion_us) >= 200000ULL) {
                    last_congestion_us = now_us;
                    last_quality_up_us = now_us;
                    dongle_a2dp_encoder_on_tx_congestion();
                } else if (!cong && (now_us - last_congestion_us) >= 15000000ULL &&
                           (now_us - last_quality_up_us) >= 15000000ULL) {
                    last_quality_up_us = now_us;
                    dongle_a2dp_encoder_on_tx_healthy();
                }
            }
        }
        if (udf) {
            ++m62_underflows;
        }

        /* 3. Drain virtual BL616->Theatre U link (16.25 ms/pkt ceiling + periodic RF stall). */
        const bool in_stall = (stall_every_us > 0ULL && stall_dur_us > 0ULL &&
                               now_us >= stall_every_us &&
                               (now_us % stall_every_us) < stall_dur_us);
        if (!in_stall && txq_count > 0U && now_us >= link_next_tx_us) {
            const sim_pkt_t *pkt = &txq[txq_head];
            sink_jb_on_packet(&jb, (double)now_us / 1000.0, rate_hz, codec, pkt->data, pkt->len);
            txq_head = (txq_head + 1U) % 4U;
            --txq_count;
            link_next_tx_us = now_us + 16250ULL;
        }
    }

    dongle_a2dp_encoder_close();
    CHECK(m62_overflows == 0U);
    CHECK(m62_underflows == 0U);
    CHECK(enc_errors == 0U);
    CHECK(jb.seq_gaps == 0U);
    CHECK(jb.underruns == 0U);
    CHECK(jb.overruns == 0U);
    CHECK(jb.packets > 500U);
}

static void test_closed_loop_theatre_u_pipeline(void)
{
    run_closed_loop_case(DONGLE_AUDIO_CODEC_LDAC, 895U, 150.0, 4000000ULL, 50000ULL);
    run_closed_loop_case(DONGLE_AUDIO_CODEC_AAC, 679U, -150.0, 0ULL, 0ULL);
}

static void test_aptx_and_sbc_smoke(void)
{
    int16_t pcm[512 * 2];
    uint8_t pdu[1024];
    fill_stress_pcm(pcm, 512U, 48000U, 0U, 0U);

    static const uint32_t sbc_rates[2] = { 44100U, 48000U };
    for (size_t r = 0U; r < 2U; ++r) {
        for (int ctrl = 0; ctrl < 2; ++ctrl) {
            CHECK(dongle_a2dp_encoder_open(DONGLE_AUDIO_CODEC_SBC, sbc_rates[r], 672U, ctrl != 0) == 0);
            size_t out_len = 0U;
            const size_t nframes = dongle_a2dp_encoder_frame_samples();
            CHECK(nframes == 512U);
            CHECK(dongle_a2dp_encoder_encode(pcm, nframes, pdu, sizeof(pdu), &out_len) == 0);
            CHECK(out_len > 13U && out_len <= 672U);
            CHECK(pdu[13] == 0x9CU);
            dongle_a2dp_encoder_close();
        }
    }

    CHECK(dongle_a2dp_encoder_open(DONGLE_AUDIO_CODEC_APTX, 48000U, 672U, false) == 0);
    size_t aptx_len = 0U;
    CHECK(dongle_a2dp_encoder_encode(pcm, 128U, pdu, sizeof(pdu), &aptx_len) == 0);
    CHECK(aptx_len <= 672U);
    dongle_a2dp_encoder_close();

    CHECK(dongle_a2dp_encoder_open(DONGLE_AUDIO_CODEC_APTX_HD, 48000U, 672U, false) == 0);
    size_t aptx_hd_len = 0U;
    CHECK(dongle_a2dp_encoder_encode(pcm, 128U, pdu, sizeof(pdu), &aptx_hd_len) == 0);
    CHECK(aptx_hd_len <= 672U);
    dongle_a2dp_encoder_close();
}

int main(void)
{
    test_aac_mtu_transient_stress();
    test_ldac_abr_ceiling_and_framing();
    test_closed_loop_theatre_u_pipeline();
    test_aptx_and_sbc_smoke();
    puts("a2dp_encoder_pipeline tests passed");
    return 0;
}
