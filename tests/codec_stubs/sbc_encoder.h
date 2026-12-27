#ifndef TEST_CODEC_STUBS_SBC_ENCODER_H
#define TEST_CODEC_STUBS_SBC_ENCODER_H

#include <stdint.h>
#include <string.h>

typedef int16_t SINT16;

#define SBC_sf44100      0
#define SBC_sf48000      1
#define SBC_JOINT_STEREO 3
#define SUB_BANDS_8      1
#define SBC_BLOCK_3      3
#define SBC_LOUDNESS     0
#define SBC_MODE_STD     0

typedef struct {
    int16_t s16SamplingFreq;
    int16_t s16ChannelMode;
    int16_t s16NumOfSubBands;
    int16_t s16NumOfChannels;
    int16_t s16NumOfBlocks;
    int16_t s16AllocationMethod;
    int16_t s16BitPool;
    int16_t sbc_mode;
    uint8_t u8NumPacketToEncode;
    uint16_t u16PacketLength;
    SINT16 *ps16PcmBuffer;
    uint8_t *pu8Packet;
} SBC_ENC_PARAMS;

static inline void SBC_Encoder_Init(SBC_ENC_PARAMS *params)
{
    if (params == NULL) {
        return;
    }
    params->u16PacketLength = (params->s16BitPool <= 26) ? 62U : 83U;
}

static inline void SBC_Encoder(SBC_ENC_PARAMS *params)
{
    if (params == NULL || params->pu8Packet == NULL || params->u16PacketLength == 0U) {
        return;
    }
    memset(params->pu8Packet, 0x5AU, params->u16PacketLength);
    params->pu8Packet[0] = 0x9CU;
    if (params->ps16PcmBuffer != NULL && params->u16PacketLength > 4U) {
        params->pu8Packet[1] = (uint8_t)(((uint16_t)params->ps16PcmBuffer[0] >> 8) ^ 0xA5U);
        params->pu8Packet[2] = (uint8_t)(params->s16BitPool & 0xFF);
        params->pu8Packet[3] = (uint8_t)(((uint16_t)params->ps16PcmBuffer[1] >> 8) ^ 0x3CU);
    }
}

#endif
