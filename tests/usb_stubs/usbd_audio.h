#ifndef TEST_USBD_AUDIO_H
#define TEST_USBD_AUDIO_H

#define AUDIO_TERMINAL_STREAMING 0x0101U
#define AUDIO_OUTTERM_SPEAKER 0x0301U
#define AUDIO_INTERM_MIC 0x0201U
#define AUDIO_CHANNEL_M 0x0000U

#define AUDIO_AC_DESCRIPTOR_LEN(n) (17U + (n))
#define AUDIO_AS_DESCRIPTOR_LEN(n) (49U + 3U * (n))

#define AUDIO_SAMPLE_FREQ_3B(frq) \
    (uint8_t)((frq) & 0xFFU), (uint8_t)(((frq) >> 8U) & 0xFFU), (uint8_t)(((frq) >> 16U) & 0xFFU)

#define AUDIO_AC_DESCRIPTOR_INIT(bInterfaceNumber, numIntfs, wTotalLength, stridx, ...) \
    9, 4, (bInterfaceNumber), 0, 0, 1, 1, 0, (stridx), \
    (uint8_t)(8U + sizeof((uint8_t[]){ __VA_ARGS__ })), 0x24, 1, 0x00, 0x01, \
    (uint8_t)((wTotalLength) & 0xFFU), (uint8_t)((wTotalLength) >> 8U), \
    (uint8_t)sizeof((uint8_t[]){ __VA_ARGS__ }), __VA_ARGS__

#define AUDIO_AC_INPUT_TERMINAL_DESCRIPTOR_INIT(bTerminalID, wTerminalType, bNrChannels, wChannelConfig) \
    12, 0x24, 2, (bTerminalID), (uint8_t)((wTerminalType) & 0xFFU), (uint8_t)((wTerminalType) >> 8U), \
    0, (bNrChannels), (uint8_t)((wChannelConfig) & 0xFFU), (uint8_t)((wChannelConfig) >> 8U), 0, 0

#define AUDIO_AC_OUTPUT_TERMINAL_DESCRIPTOR_INIT(bTerminalID, wTerminalType, bSourceID) \
    9, 0x24, 3, (bTerminalID), (uint8_t)((wTerminalType) & 0xFFU), (uint8_t)((wTerminalType) >> 8U), \
    0, (bSourceID), 0

#define AUDIO_AC_FEATURE_UNIT_DESCRIPTOR_INIT(bUnitID, bSourceID, bControlSize, ...) \
    (uint8_t)(7U + sizeof((uint8_t[]){ __VA_ARGS__ })), 0x24, 6, (bUnitID), (bSourceID), (bControlSize), \
    __VA_ARGS__, 0

#define AUDIO_AS_DESCRIPTOR_INIT(bInterfaceNumber, bTerminalLink, bNrChannels, bSubframeSize, bBitResolution, bEndpointAddress, bmAttributes, wMaxPacketSize, bInterval, ...) \
    9, 4, (bInterfaceNumber), 0, 0, 1, 2, 0, 0, \
    9, 4, (bInterfaceNumber), 1, 1, 1, 2, 0, 0, \
    7, 0x24, 1, (bTerminalLink), 1, 1, 0, \
    (uint8_t)(8U + sizeof((uint8_t[]){ __VA_ARGS__ })), 0x24, 2, 1, (bNrChannels), (bSubframeSize), (bBitResolution), \
    (uint8_t)(sizeof((uint8_t[]){ __VA_ARGS__ }) / 3U), __VA_ARGS__, \
    9, 5, (bEndpointAddress), (bmAttributes), (uint8_t)((wMaxPacketSize) & 0xFFU), (uint8_t)((wMaxPacketSize) >> 8U), (bInterval), 0, 0, \
    7, 0x25, 1, 1, 0, 0, 0

#endif
