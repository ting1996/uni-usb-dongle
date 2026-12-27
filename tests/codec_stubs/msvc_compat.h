#ifndef TEST_CODEC_STUBS_MSVC_COMPAT_H
#define TEST_CODEC_STUBS_MSVC_COMPAT_H

#ifdef _MSC_VER
#ifndef __attribute__
#define __attribute__(x)
#endif
#ifndef __LITTLE_ENDIAN
#define __LITTLE_ENDIAN 1234
#endif
#ifndef __BYTE_ORDER
#define __BYTE_ORDER 1234
#endif
#endif

#endif
