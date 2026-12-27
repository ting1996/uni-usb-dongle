#include "dongle/a2dp_encoder.h"
#include "dongle/a2dp_packetizer.h"
#include "dongle/ldac_abr.h"

#include "FreeRTOS.h"
#include "sbc_encoder.h"
#include "ldacBT.h"
#include "voAAC.h"
#include "cmnMemory.h"
#include "openaptx.h"

#include <string.h>

#define A2DP_ENCODER_SSRC 0x444F4E47U /* "DONG" */

typedef struct {
    dongle_audio_codec_t codec;
    uint32_t sample_rate_hz;
    uint16_t media_mtu;
    bool controller_active;
    uint16_t rtp_seq;
    uint32_t rtp_timestamp;

    union {
        struct {
            SBC_ENC_PARAMS params;
            uint8_t frames_buf[640];
            size_t frame_bytes;
            uint8_t target_frames;
        } sbc;
        struct {
            VO_AUDIO_CODECAPI api;
            VO_HANDLE handle;
            VO_MEM_OPERATOR mem_op;
            int bitrate;
            uint8_t raw_buf[1536];
        } aac;
        struct {
            HANDLE_LDAC_BT handle;
            int eqmid;
            uint8_t stream_buf[1024];
        } ldac;
        struct {
            struct aptx_context *ctx;
            bool is_hd;
            uint8_t pcm24[128 * 6];
            uint8_t encoded[128 * 2];
        } aptx;
    } u;
} a2dp_encoder_state_t;

static a2dp_encoder_state_t *enc_state;

static int aac_target_bitrate(uint16_t media_mtu, bool controller_active)
{
    int target_br = controller_active ? 160000 : 256000;
    if (media_mtu < 800U && target_br > 96000) {
        target_br = 96000;
    } else if (media_mtu < 960U && target_br > 192000) {
        target_br = 192000;
    }
    return target_br;
}

int dongle_a2dp_encoder_open(dongle_audio_codec_t codec,
                             uint32_t sample_rate_hz,
                             uint16_t media_mtu,
                             bool controller_active)
{
    dongle_a2dp_encoder_close();

    if (media_mtu < 256U) {
        media_mtu = 672U;
    }

    enc_state = (a2dp_encoder_state_t *)pvPortMalloc(sizeof(a2dp_encoder_state_t));
    if (enc_state == NULL) {
        return -1;
    }
    memset(enc_state, 0, sizeof(*enc_state));
    enc_state->codec = codec;
    enc_state->sample_rate_hz = sample_rate_hz;
    enc_state->media_mtu = media_mtu;
    enc_state->controller_active = controller_active;

    switch (codec) {
        case DONGLE_AUDIO_CODEC_SBC: {
            SBC_ENC_PARAMS *p = &enc_state->u.sbc.params;
            p->s16SamplingFreq = (sample_rate_hz == 48000U) ? SBC_sf48000 : SBC_sf44100;
            p->s16ChannelMode = SBC_JOINT_STEREO;
            p->s16NumOfSubBands = SUB_BANDS_8;
            p->s16NumOfChannels = 2;
            p->s16NumOfBlocks = SBC_BLOCK_3; /* 16 blocks */
            p->s16AllocationMethod = SBC_LOUDNESS;
            p->s16BitPool = controller_active ? 26 : 35;
            p->sbc_mode = SBC_MODE_STD;
            p->u8NumPacketToEncode = 1U;
            SBC_Encoder_Init(p);
            enc_state->u.sbc.target_frames = 4U;
            return 0;
        }
        case DONGLE_AUDIO_CODEC_AAC: {
            voGetAACEncAPI(&enc_state->u.aac.api);
            enc_state->u.aac.mem_op.Alloc = cmnMemAlloc;
            enc_state->u.aac.mem_op.Copy = cmnMemCopy;
            enc_state->u.aac.mem_op.Free = cmnMemFree;
            enc_state->u.aac.mem_op.Set = cmnMemSet;
            enc_state->u.aac.mem_op.Check = cmnMemCheck;
            VO_CODEC_INIT_USERDATA user_data = {
                .memflag = VO_IMF_USERMEMOPERATOR,
                .memData = &enc_state->u.aac.mem_op,
            };
            if (enc_state->u.aac.api.Init(&enc_state->u.aac.handle,
                                          VO_AUDIO_CodingAAC, &user_data) != VO_ERR_NONE) {
                dongle_a2dp_encoder_close();
                return -1;
            }
            const int target_br = aac_target_bitrate(media_mtu, controller_active);
            AACENC_PARAM params = {
                .sampleRate = (int)sample_rate_hz,
                .bitRate = target_br,
                .nChannels = 2,
                .adtsUsed = VOAAC_RAWDATA,
            };
            if (enc_state->u.aac.api.SetParam(enc_state->u.aac.handle,
                                              VO_PID_AAC_ENCPARAM, &params) != VO_ERR_NONE) {
                dongle_a2dp_encoder_close();
                return -1;
            }
            enc_state->u.aac.bitrate = target_br;
            return 0;
        }
        case DONGLE_AUDIO_CODEC_LDAC: {
            if (media_mtu < 679U) {
                dongle_a2dp_encoder_close();
                return -1;
            }
            enc_state->u.ldac.handle = ldacBT_get_handle();
            if (enc_state->u.ldac.handle == NULL) {
                dongle_a2dp_encoder_close();
                return -1;
            }
            int ldac_mtu = (int)media_mtu;
            if (ldac_mtu > (int)(sizeof(enc_state->u.ldac.stream_buf) - 13U)) {
                ldac_mtu = (int)(sizeof(enc_state->u.ldac.stream_buf) - 13U);
            }
            /* Start at MQ (303/330 kbps, 6 frames/pkt = 16-17.4 ms) so constrained
             * 2.4 GHz / Theatre U links do not underrun on startup or build PCM
             * backlog; ABR steps up smoothly to SQ (606/660 kbps) when TX is healthy. */
            enc_state->u.ldac.eqmid = LDACBT_EQMID_MQ;
            if (ldacBT_init_handle_encode(enc_state->u.ldac.handle,
                                          ldac_mtu,
                                          LDACBT_EQMID_MQ,
                                          0x01,
                                          LDACBT_SMPL_FMT_S16,
                                          (int)sample_rate_hz) != 0) {
                dongle_a2dp_encoder_close();
                return -1;
            }
            return 0;
        }
        case DONGLE_AUDIO_CODEC_APTX:
        case DONGLE_AUDIO_CODEC_APTX_HD: {
            const bool is_hd = (codec == DONGLE_AUDIO_CODEC_APTX_HD);
            enc_state->u.aptx.is_hd = is_hd;
            enc_state->u.aptx.ctx = aptx_init(is_hd ? 1 : 0);
            if (enc_state->u.aptx.ctx == NULL) {
                dongle_a2dp_encoder_close();
                return -1;
            }
            return 0;
        }
        default:
            dongle_a2dp_encoder_close();
            return -1;
    }
}

void dongle_a2dp_encoder_close(void)
{
    if (enc_state == NULL) {
        return;
    }
    switch (enc_state->codec) {
        case DONGLE_AUDIO_CODEC_AAC:
            if (enc_state->u.aac.handle != NULL) {
                enc_state->u.aac.api.Uninit(enc_state->u.aac.handle);
            }
            break;
        case DONGLE_AUDIO_CODEC_LDAC:
            if (enc_state->u.ldac.handle != NULL) {
                ldacBT_close_handle(enc_state->u.ldac.handle);
                ldacBT_free_handle(enc_state->u.ldac.handle);
            }
            break;
        case DONGLE_AUDIO_CODEC_APTX:
        case DONGLE_AUDIO_CODEC_APTX_HD:
            if (enc_state->u.aptx.ctx != NULL) {
                aptx_finish(enc_state->u.aptx.ctx);
            }
            break;
        default:
            break;
    }
    vPortFree(enc_state);
    enc_state = NULL;
}

void dongle_a2dp_encoder_set_controller_active(bool controller_active)
{
    if (enc_state == NULL) {
        return;
    }
    enc_state->controller_active = controller_active;
    switch (enc_state->codec) {
        case DONGLE_AUDIO_CODEC_LDAC:
            if (enc_state->u.ldac.handle != NULL && controller_active) {
                const dongle_ldac_tier_t cur_tier =
                    dongle_ldac_eqmid_to_tier((uint8_t)enc_state->u.ldac.eqmid);
                if (cur_tier > DONGLE_LDAC_TIER_MQ) {
                    dongle_a2dp_encoder_set_ldac_eqmid(LDACBT_EQMID_MQ);
                }
            }
            break;
        case DONGLE_AUDIO_CODEC_SBC:
            enc_state->u.sbc.params.s16BitPool = controller_active ? 26 : 35;
            SBC_Encoder_Init(&enc_state->u.sbc.params);
            break;
        case DONGLE_AUDIO_CODEC_AAC:
            if (enc_state->u.aac.handle != NULL) {
                const int target_br = aac_target_bitrate(enc_state->media_mtu, controller_active);
                if (target_br != enc_state->u.aac.bitrate) {
                    AACENC_PARAM params = {
                        .sampleRate = (int)enc_state->sample_rate_hz,
                        .bitRate = target_br,
                        .nChannels = 2,
                        .adtsUsed = VOAAC_RAWDATA,
                    };
                    if (enc_state->u.aac.api.SetParam(
                            enc_state->u.aac.handle, VO_PID_AAC_ENCPARAM, &params) == VO_ERR_NONE) {
                        enc_state->u.aac.bitrate = target_br;
                    }
                }
            }
            break;
        default:
            break;
    }
}

void dongle_a2dp_encoder_on_tx_congestion(void)
{
    if (enc_state == NULL) {
        return;
    }
    if (enc_state->codec == DONGLE_AUDIO_CODEC_LDAC &&
        enc_state->u.ldac.handle != NULL) {
        (void)ldacBT_alter_eqmid_priority(enc_state->u.ldac.handle, LDACBT_EQMID_INC_CONNECTION);
        const int cur = ldacBT_get_eqmid(enc_state->u.ldac.handle);
        if (cur >= 0) {
            enc_state->u.ldac.eqmid = cur;
        }
    }
}

void dongle_a2dp_encoder_set_ldac_eqmid(uint8_t eqmid)
{
    if (enc_state == NULL ||
        enc_state->codec != DONGLE_AUDIO_CODEC_LDAC ||
        enc_state->u.ldac.handle == NULL) {
        return;
    }
    dongle_ldac_tier_t target_tier = dongle_ldac_eqmid_to_tier(eqmid);
    if (enc_state->controller_active && target_tier > DONGLE_LDAC_TIER_MQ) {
        target_tier = DONGLE_LDAC_TIER_MQ;
    }
    if (target_tier > DONGLE_LDAC_TIER_SQ) {
        target_tier = DONGLE_LDAC_TIER_SQ;
    }
    const uint8_t target_eqmid = dongle_ldac_tier_to_eqmid(target_tier);
    int cur = ldacBT_get_eqmid(enc_state->u.ldac.handle);
    if (cur < 0) {
        return;
    }
    if ((uint8_t)cur == target_eqmid) {
        enc_state->u.ldac.eqmid = cur;
        return;
    }
    for (unsigned s = 0U; s < (unsigned)DONGLE_LDAC_TIER_COUNT; ++s) {
        const dongle_ldac_tier_t cur_tier = dongle_ldac_eqmid_to_tier((uint8_t)cur);
        if (cur_tier == target_tier) {
            break;
        }
        const int prio = (target_tier > cur_tier)
            ? LDACBT_EQMID_INC_QUALITY
            : LDACBT_EQMID_INC_CONNECTION;
        if (ldacBT_alter_eqmid_priority(enc_state->u.ldac.handle, prio) != 0) {
            break;
        }
        const int next = ldacBT_get_eqmid(enc_state->u.ldac.handle);
        if (next < 0 || next == cur) {
            break;
        }
        cur = next;
        if ((uint8_t)cur == target_eqmid) {
            break;
        }
    }
    enc_state->u.ldac.eqmid = cur;
}

void dongle_a2dp_encoder_on_tx_healthy(void)
{
    if (enc_state == NULL) {
        return;
    }
    if (enc_state->codec == DONGLE_AUDIO_CODEC_LDAC &&
        enc_state->u.ldac.handle != NULL) {
        const dongle_ldac_tier_t max_tier = enc_state->controller_active
            ? DONGLE_LDAC_TIER_MQ
            : DONGLE_LDAC_TIER_SQ;
        const int cur = ldacBT_get_eqmid(enc_state->u.ldac.handle);
        if (cur < 0) {
            return;
        }
        const dongle_ldac_tier_t cur_tier = dongle_ldac_eqmid_to_tier((uint8_t)cur);
        if (cur_tier >= max_tier) {
            if ((uint8_t)cur != dongle_ldac_tier_to_eqmid(max_tier)) {
                dongle_a2dp_encoder_set_ldac_eqmid(dongle_ldac_tier_to_eqmid(max_tier));
            }
            return;
        }
        (void)ldacBT_alter_eqmid_priority(enc_state->u.ldac.handle, LDACBT_EQMID_INC_QUALITY);
        const int next = ldacBT_get_eqmid(enc_state->u.ldac.handle);
        if (next >= 0) {
            if (next == LDACBT_EQMID_HQ ||
                (enc_state->controller_active &&
                 dongle_ldac_eqmid_to_tier((uint8_t)next) > DONGLE_LDAC_TIER_MQ)) {
                dongle_a2dp_encoder_set_ldac_eqmid(dongle_ldac_tier_to_eqmid(max_tier));
            } else {
                enc_state->u.ldac.eqmid = next;
            }
        }
    }
}

uint8_t dongle_a2dp_encoder_ldac_eqmid(void)
{
    if (enc_state == NULL ||
        enc_state->codec != DONGLE_AUDIO_CODEC_LDAC ||
        enc_state->u.ldac.handle == NULL ||
        enc_state->u.ldac.eqmid < 0) {
        return 0xFFU;
    }
    return (uint8_t)enc_state->u.ldac.eqmid;
}

size_t dongle_a2dp_encoder_frame_samples(void)
{
    if (enc_state == NULL) {
        return 128U;
    }
    switch (enc_state->codec) {
        case DONGLE_AUDIO_CODEC_SBC:
            return (size_t)enc_state->u.sbc.target_frames * 128U;
        case DONGLE_AUDIO_CODEC_AAC:
            return 1024U;
        case DONGLE_AUDIO_CODEC_LDAC:
        case DONGLE_AUDIO_CODEC_APTX:
        case DONGLE_AUDIO_CODEC_APTX_HD:
            return 128U;
        default:
            return 128U;
    }
}

int dongle_a2dp_encoder_encode(const int16_t *pcm_s16,
                               size_t num_frames,
                               uint8_t *out_pdu,
                               size_t out_capacity,
                               size_t *out_len)
{
    if (enc_state == NULL || pcm_s16 == NULL || out_pdu == NULL || out_len == NULL) {
        return -1;
    }
    *out_len = 0U;

    switch (enc_state->codec) {
        case DONGLE_AUDIO_CODEC_SBC: {
            const uint8_t nframes = (uint8_t)(num_frames / 128U);
            if (nframes == 0U || num_frames % 128U != 0U) {
                return -1;
            }
            size_t total_sbc = 0U;
            uint8_t encoded_frames = 0U;
            for (uint8_t i = 0U; i < nframes; ++i) {
                SBC_ENC_PARAMS *p = &enc_state->u.sbc.params;
                if (total_sbc + p->u16PacketLength > sizeof(enc_state->u.sbc.frames_buf)) {
                    break;
                }
                p->ps16PcmBuffer = (SINT16 *)&pcm_s16[(size_t)i * 256U];
                p->pu8Packet = &enc_state->u.sbc.frames_buf[total_sbc];
                SBC_Encoder(p);
                total_sbc += p->u16PacketLength;
                ++encoded_frames;
            }
            if (encoded_frames == 0U) {
                return -1;
            }
            const size_t n = dongle_a2dp_packetize_sbc(
                out_pdu, out_capacity, enc_state->rtp_seq, enc_state->rtp_timestamp,
                A2DP_ENCODER_SSRC, encoded_frames, enc_state->u.sbc.frames_buf, total_sbc);
            if (n == 0U || n > enc_state->media_mtu) return -1;
            ++enc_state->rtp_seq;
            enc_state->rtp_timestamp += (uint32_t)encoded_frames * 128U;
            *out_len = n;
            return 0;
        }
        case DONGLE_AUDIO_CODEC_AAC: {
            if (num_frames != 1024U) {
                return -1;
            }
            VO_CODECBUFFER in_buf = {
                .Buffer = (VO_PBYTE)pcm_s16,
                .Length = (VO_U32)(num_frames * 2U * sizeof(int16_t)),
            };
            VO_CODECBUFFER out_buf = {
                .Buffer = enc_state->u.aac.raw_buf,
                .Length = sizeof(enc_state->u.aac.raw_buf),
            };
            VO_AUDIO_OUTPUTINFO out_info;
            memset(&out_info, 0, sizeof(out_info));
            if (enc_state->u.aac.api.SetInputData(enc_state->u.aac.handle, &in_buf) != VO_ERR_NONE ||
                enc_state->u.aac.api.GetOutputData(enc_state->u.aac.handle, &out_buf, &out_info) != VO_ERR_NONE) {
                return -1;
            }
            const size_t n = dongle_a2dp_packetize_aac_latm(
                out_pdu, out_capacity, enc_state->rtp_seq, enc_state->rtp_timestamp,
                A2DP_ENCODER_SSRC, enc_state->sample_rate_hz,
                enc_state->u.aac.raw_buf, out_buf.Length);
            if (n == 0U || n > enc_state->media_mtu) {
                if (n > enc_state->media_mtu && enc_state->u.aac.bitrate > 64000) {
                    int lower_br = enc_state->u.aac.bitrate - 16000;
                    if (lower_br < 64000) {
                        lower_br = 64000;
                    }
                    AACENC_PARAM params = {
                        .sampleRate = (int)enc_state->sample_rate_hz,
                        .bitRate = lower_br,
                        .nChannels = 2,
                        .adtsUsed = VOAAC_RAWDATA,
                    };
                    if (enc_state->u.aac.api.SetParam(
                            enc_state->u.aac.handle, VO_PID_AAC_ENCPARAM, &params) == VO_ERR_NONE) {
                        enc_state->u.aac.bitrate = lower_br;
                    }
                }
                return -1;
            }
            ++enc_state->rtp_seq;
            enc_state->rtp_timestamp += (uint32_t)num_frames;
            *out_len = n;
            return 0;
        }
        case DONGLE_AUDIO_CODEC_LDAC: {
            if (num_frames != 128U) {
                return -1;
            }
            int pcm_used = 0;
            int stream_sz = 0;
            int frame_num = 0;
            if (ldacBT_encode(enc_state->u.ldac.handle, (void *)pcm_s16, &pcm_used,
                              enc_state->u.ldac.stream_buf, &stream_sz, &frame_num) != 0) {
                return -1;
            }
            if (stream_sz > 0 && frame_num > 0) {
                const size_t n = dongle_a2dp_packetize_ldac(
                    out_pdu, out_capacity, enc_state->rtp_seq, enc_state->rtp_timestamp,
                    A2DP_ENCODER_SSRC, (uint8_t)frame_num,
                    enc_state->u.ldac.stream_buf, (size_t)stream_sz);
                if (n == 0U || n > enc_state->media_mtu) return -1;
                ++enc_state->rtp_seq;
                enc_state->rtp_timestamp += (uint32_t)frame_num *
                    ((enc_state->sample_rate_hz >= 88200U) ? 256U : 128U);
                *out_len = n;
            }
            return 0;
        }
        case DONGLE_AUDIO_CODEC_APTX:
        case DONGLE_AUDIO_CODEC_APTX_HD: {
            if (num_frames != 128U) {
                return -1;
            }
            uint8_t *dst = enc_state->u.aptx.pcm24;
            for (size_t i = 0U; i < 256U; ++i) {
                const uint16_t u = (uint16_t)pcm_s16[i];
                dst[i * 3U] = 0U;
                dst[i * 3U + 1U] = (uint8_t)(u & 0xFFU);
                dst[i * 3U + 2U] = (uint8_t)(u >> 8U);
            }
            size_t written = 0U;
            (void)aptx_encode(enc_state->u.aptx.ctx,
                              enc_state->u.aptx.pcm24, sizeof(enc_state->u.aptx.pcm24),
                              enc_state->u.aptx.encoded, sizeof(enc_state->u.aptx.encoded),
                              &written);
            if (written > 0U) {
                size_t n = 0U;
                if (enc_state->u.aptx.is_hd) {
                    n = dongle_a2dp_packetize_aptx_hd(
                        out_pdu, out_capacity, enc_state->rtp_seq++, enc_state->rtp_timestamp,
                        A2DP_ENCODER_SSRC, enc_state->u.aptx.encoded, written);
                    enc_state->rtp_timestamp += (uint32_t)num_frames;
                } else {
                    n = dongle_a2dp_packetize_aptx(
                        out_pdu, out_capacity, enc_state->u.aptx.encoded, written);
                }
                if (n == 0U || n > enc_state->media_mtu) return -1;
                *out_len = n;
            }
            return 0;
        }
        default:
            return -1;
    }
}
