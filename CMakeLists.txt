cmake_minimum_required(VERSION 3.20)
if(POLICY CMP0141)
    cmake_policy(SET CMP0141 NEW)
    set(CMAKE_MSVC_DEBUG_INFORMATION_FORMAT
        "$<$<C_COMPILER_ID:MSVC>:$<$<CONFIG:Debug,RelWithDebInfo>:Embedded>>"
        CACHE STRING "MSVC debug information format")
endif()
project(uni_usb_dongle VERSION 2.0.5 LANGUAGES C)

include(CTest)

option(DONGLE_ENABLE_SANITIZERS "Enable ASan + UBSan on host C11 targets (GCC/Clang)" OFF)

function(dongle_apply_sanitizers target)
    if(DONGLE_ENABLE_SANITIZERS AND CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(${target} PRIVATE -fsanitize=address,undefined -fno-omit-frame-pointer)
        target_link_options(${target} PRIVATE -fsanitize=address,undefined)
    endif()
endfunction()

add_library(dongle_core
    src/core/a2dp_packetizer.c
    src/core/a2dp_source.c
    src/core/audio_pacer.c
    src/core/audio_stream.c
    src/core/bt_peer_policy.c
    src/core/device_blocklist.c
    src/core/device_catalog.c
    src/core/dualsense.c
    src/core/dualsense_audio.c
    src/core/dualsense_haptics.c
    src/core/dualsense_mic.c
    src/core/gamepad_router.c
    src/core/hfp_ag.c
    src/core/hid_transport.c
    src/core/ldac_abr.c
    src/core/output_profile.c
    src/core/prefs_codec.c
    src/core/settings_codec.c
    src/core/usb_ota_protocol.c
)
target_include_directories(dongle_core PUBLIC include)
target_compile_features(dongle_core PUBLIC c_std_11)

if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
    target_compile_options(dongle_core PRIVATE -Wall -Wextra -Wpedantic -Werror)
elseif(MSVC)
    target_compile_options(dongle_core PUBLIC /experimental:c11atomics PRIVATE /W4)
endif()
dongle_apply_sanitizers(dongle_core)

set(DONGLE_VO_AACENC_SOURCES
    third_party/vo-aacenc/common/cmnMemory.c
    third_party/vo-aacenc/aacenc/basic_op/basicop2.c
    third_party/vo-aacenc/aacenc/basic_op/oper_32b.c
    third_party/vo-aacenc/aacenc/src/aac_rom.c
    third_party/vo-aacenc/aacenc/src/aacenc.c
    third_party/vo-aacenc/aacenc/src/aacenc_core.c
    third_party/vo-aacenc/aacenc/src/adj_thr.c
    third_party/vo-aacenc/aacenc/src/band_nrg.c
    third_party/vo-aacenc/aacenc/src/bit_cnt.c
    third_party/vo-aacenc/aacenc/src/bitbuffer.c
    third_party/vo-aacenc/aacenc/src/bitenc.c
    third_party/vo-aacenc/aacenc/src/block_switch.c
    third_party/vo-aacenc/aacenc/src/channel_map.c
    third_party/vo-aacenc/aacenc/src/dyn_bits.c
    third_party/vo-aacenc/aacenc/src/grp_data.c
    third_party/vo-aacenc/aacenc/src/interface.c
    third_party/vo-aacenc/aacenc/src/line_pe.c
    third_party/vo-aacenc/aacenc/src/memalign.c
    third_party/vo-aacenc/aacenc/src/ms_stereo.c
    third_party/vo-aacenc/aacenc/src/pre_echo_control.c
    third_party/vo-aacenc/aacenc/src/psy_configuration.c
    third_party/vo-aacenc/aacenc/src/psy_main.c
    third_party/vo-aacenc/aacenc/src/qc_main.c
    third_party/vo-aacenc/aacenc/src/quantize.c
    third_party/vo-aacenc/aacenc/src/sf_estim.c
    third_party/vo-aacenc/aacenc/src/spreading.c
    third_party/vo-aacenc/aacenc/src/stat_bits.c
    third_party/vo-aacenc/aacenc/src/tns.c
    third_party/vo-aacenc/aacenc/src/transform.c
)
if(BUILD_TESTING)
    add_library(dongle_codecs STATIC
        third_party/libldac/src/ldaclib.c
        third_party/libldac/src/ldacBT.c
        third_party/libopenaptx/openaptx.c
        ${DONGLE_VO_AACENC_SOURCES}
    )
    target_include_directories(dongle_codecs PUBLIC
        third_party/libldac/inc
        third_party/libopenaptx
        third_party/vo-aacenc/common/include
        third_party/vo-aacenc/aacenc/inc
        third_party/vo-aacenc/aacenc/basic_op
    )
    target_compile_definitions(dongle_codecs PRIVATE __unused= _32BIT_FIXED_POINT=1)
    if(MSVC)
        target_include_directories(dongle_codecs PRIVATE tests/codec_stubs/msvc)
        target_compile_definitions(dongle_codecs PRIVATE _CRT_SECURE_NO_WARNINGS)
        target_compile_options(dongle_codecs PRIVATE
            /W0 "/FI${CMAKE_CURRENT_SOURCE_DIR}/tests/codec_stubs/msvc_compat.h")
    elseif(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(dongle_codecs PRIVATE
            -O2 -Wno-unused-parameter -Wno-sign-compare -Wno-unused-variable
            -Wno-unused-but-set-variable -Wno-implicit-fallthrough)
        if(CMAKE_C_COMPILER_ID STREQUAL "GNU")
            target_compile_options(dongle_codecs PRIVATE -Wno-maybe-uninitialized)
        endif()
        if(DONGLE_ENABLE_SANITIZERS)
            target_compile_options(dongle_codecs PRIVATE -fsanitize=address -fno-omit-frame-pointer)
            target_link_options(dongle_codecs PRIVATE -fsanitize=address)
        endif()
    endif()
endif()

if(BUILD_TESTING)
    add_executable(dualsense_test tests/dualsense_test.c)
    target_link_libraries(dualsense_test PRIVATE dongle_core)
    add_test(NAME dualsense COMMAND dualsense_test)
    add_executable(dualsense_haptics_test tests/dualsense_haptics_test.c)
    target_link_libraries(dualsense_haptics_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(dualsense_haptics_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    elseif(MSVC)
        target_compile_options(dualsense_haptics_test PRIVATE /W4)
    endif()
    add_test(NAME dualsense_haptics COMMAND dualsense_haptics_test)
    add_executable(dualsense_audio_test tests/dualsense_audio_test.c)
    target_link_libraries(dualsense_audio_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(dualsense_audio_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    elseif(MSVC)
        target_compile_options(dualsense_audio_test PRIVATE /W4)
    endif()
    add_test(NAME dualsense_audio COMMAND dualsense_audio_test)
    add_executable(hid_transport_test tests/hid_transport_test.c)
    target_link_libraries(hid_transport_test PRIVATE dongle_core)
    add_test(NAME hid_transport COMMAND hid_transport_test)
    add_executable(usb_gamepad_backend_test tests/usb_gamepad_backend_test.c)
    target_include_directories(usb_gamepad_backend_test PRIVATE
        tests/usb_stubs firmware/include include)
    target_link_libraries(usb_gamepad_backend_test PRIVATE dongle_core)
    target_compile_features(usb_gamepad_backend_test PRIVATE c_std_11)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(usb_gamepad_backend_test PRIVATE
            -Wall -Wextra -Wpedantic -Werror)
    elseif(MSVC)
        target_compile_options(usb_gamepad_backend_test PRIVATE /W4)
    endif()
    add_test(NAME usb_gamepad_backend COMMAND usb_gamepad_backend_test)

    add_executable(usb_profiles_test tests/usb_profiles_test.c)
    target_include_directories(usb_profiles_test PRIVATE
        tests/usb_stubs firmware/include include)
    target_link_libraries(usb_profiles_test PRIVATE dongle_core)
    target_compile_features(usb_profiles_test PRIVATE c_std_11)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(usb_profiles_test PRIVATE
            -Wall -Wextra -Wpedantic -Werror)
    elseif(MSVC)
        target_compile_options(usb_profiles_test PRIVATE /W4)
    endif()
    add_test(NAME usb_profiles COMMAND usb_profiles_test)

    add_executable(output_profile_test tests/output_profile_test.c)
    target_link_libraries(output_profile_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(output_profile_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    elseif(MSVC)
        target_compile_options(output_profile_test PRIVATE /W4)
    endif()
    add_test(NAME output_profile COMMAND output_profile_test)

    add_executable(audio_stream_test tests/audio_stream_test.c)
    target_link_libraries(audio_stream_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(audio_stream_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    endif()
    add_test(NAME audio_stream COMMAND audio_stream_test)

    add_executable(audio_pacer_test tests/audio_pacer_test.c)
    target_link_libraries(audio_pacer_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(audio_pacer_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    endif()
    add_test(NAME audio_pacer COMMAND audio_pacer_test)

    add_executable(device_catalog_test tests/device_catalog_test.c)
    target_link_libraries(device_catalog_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(device_catalog_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    endif()
    add_test(NAME device_catalog COMMAND device_catalog_test)

    add_executable(gamepad_router_test tests/gamepad_router_test.c)
    target_link_libraries(gamepad_router_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(gamepad_router_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    endif()
    add_test(NAME gamepad_router COMMAND gamepad_router_test)

    add_executable(usb_ota_protocol_test tests/usb_ota_protocol_test.c)
    target_link_libraries(usb_ota_protocol_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(usb_ota_protocol_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    endif()
    add_test(NAME usb_ota_protocol COMMAND usb_ota_protocol_test)

    add_executable(settings_codec_test tests/settings_codec_test.c)
    target_link_libraries(settings_codec_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(settings_codec_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    endif()
    add_test(NAME settings_codec COMMAND settings_codec_test)

    add_executable(device_blocklist_test tests/device_blocklist_test.c)
    target_link_libraries(device_blocklist_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(device_blocklist_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    elseif(MSVC)
        target_compile_options(device_blocklist_test PRIVATE /W4)
    endif()
    add_test(NAME device_blocklist COMMAND device_blocklist_test)

    add_executable(prefs_codec_test tests/prefs_codec_test.c)
    target_link_libraries(prefs_codec_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(prefs_codec_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    elseif(MSVC)
        target_compile_options(prefs_codec_test PRIVATE /W4)
    endif()
    add_test(NAME prefs_codec COMMAND prefs_codec_test)

    add_executable(a2dp_packetizer_test tests/a2dp_packetizer_test.c)
    target_link_libraries(a2dp_packetizer_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(a2dp_packetizer_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    elseif(MSVC)
        target_compile_options(a2dp_packetizer_test PRIVATE /W4)
    endif()
    add_test(NAME a2dp_packetizer COMMAND a2dp_packetizer_test)

    add_executable(a2dp_source_test tests/a2dp_source_test.c)
    target_link_libraries(a2dp_source_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(a2dp_source_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    elseif(MSVC)
        target_compile_options(a2dp_source_test PRIVATE /W4)
    endif()
    add_test(NAME a2dp_source COMMAND a2dp_source_test)

    add_executable(hfp_ag_test tests/hfp_ag_test.c)
    target_link_libraries(hfp_ag_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(hfp_ag_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    elseif(MSVC)
        target_compile_options(hfp_ag_test PRIVATE /W4)
    endif()
    add_test(NAME hfp_ag COMMAND hfp_ag_test)

    add_executable(bt_peer_policy_test tests/bt_peer_policy_test.c)
    target_link_libraries(bt_peer_policy_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(bt_peer_policy_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    elseif(MSVC)
        target_compile_options(bt_peer_policy_test PRIVATE /W4)
    endif()
    add_test(NAME bt_peer_policy COMMAND bt_peer_policy_test)

    add_executable(ldac_abr_test tests/ldac_abr_test.c)
    target_link_libraries(ldac_abr_test PRIVATE dongle_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(ldac_abr_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    elseif(MSVC)
        target_compile_options(ldac_abr_test PRIVATE /W4)
    endif()
    add_test(NAME ldac_abr COMMAND ldac_abr_test)

    add_executable(a2dp_encoder_pipeline_test
        tests/a2dp_encoder_pipeline_test.c
        firmware/src/a2dp_encoder.c
    )
    target_include_directories(a2dp_encoder_pipeline_test PRIVATE
        tests/codec_stubs
        firmware/include
        include
        third_party/libldac/inc
        third_party/libopenaptx
        third_party/vo-aacenc/common/include
        third_party/vo-aacenc/aacenc/inc
        third_party/vo-aacenc/aacenc/basic_op
    )
    target_link_libraries(a2dp_encoder_pipeline_test PRIVATE dongle_core dongle_codecs)
    if(NOT MSVC)
        target_link_libraries(a2dp_encoder_pipeline_test PRIVATE m)
    else()
        target_compile_definitions(a2dp_encoder_pipeline_test PRIVATE _CRT_SECURE_NO_WARNINGS)
        target_compile_options(a2dp_encoder_pipeline_test PRIVATE /W3)
    endif()
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(a2dp_encoder_pipeline_test PRIVATE -Wall -Wextra)
    endif()
    add_test(NAME a2dp_encoder_pipeline COMMAND a2dp_encoder_pipeline_test)

    foreach(san_target
        dualsense_test dualsense_haptics_test dualsense_audio_test hid_transport_test
        usb_gamepad_backend_test usb_profiles_test output_profile_test audio_stream_test
        audio_pacer_test device_catalog_test gamepad_router_test usb_ota_protocol_test
        settings_codec_test device_blocklist_test prefs_codec_test a2dp_packetizer_test
        a2dp_source_test hfp_ag_test bt_peer_policy_test ldac_abr_test
        a2dp_encoder_pipeline_test)
        dongle_apply_sanitizers(${san_target})
    endforeach()
endif()
