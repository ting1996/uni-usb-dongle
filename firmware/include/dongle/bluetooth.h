#ifndef DONGLE_BLUETOOTH_H
#define DONGLE_BLUETOOTH_H
#include "dongle/device_blocklist.h"
#include "dongle/settings_store.h"
#include "dongle/usb_ota_protocol.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
/* All catalog access uses the same mutex as the USB protocol service. */
int dongle_bluetooth_start(dongle_device_catalog_t *catalog,
    dongle_settings_store_t *store, SemaphoreHandle_t catalog_mutex);
void dongle_bluetooth_bind_blocklist(dongle_device_blocklist_t *blocklist);
size_t dongle_bluetooth_command(uint8_t command, const uint8_t *data,
    size_t size, uint8_t response[44]);
uint8_t dongle_bluetooth_connected(void);
/* Bits 0/1: controller slots; bit 2: authenticated headphone ACL. */
uint8_t dongle_bluetooth_connected_devices(void);
bool dongle_bluetooth_ready(void);
void dongle_bluetooth_removed(const uint8_t address[6]);
uint8_t dongle_bluetooth_remove_audio(void);
void dongle_bluetooth_disconnect_address(const uint8_t address[6]);
void dongle_bluetooth_storage_bind(dongle_settings_store_t *store);
void dongle_bluetooth_audio_metrics(uint8_t out[14]);
void dongle_bluetooth_local_address(uint8_t out[6]);
size_t dongle_bluetooth_dualsense_feature(
    uint8_t slot, uint8_t report_id, uint8_t *out, size_t capacity);
void dongle_bluetooth_send_dualsense_output(
    uint8_t slot, const uint8_t *usb_report, size_t size);
void dongle_bluetooth_send_dualsense_output_ex(
    uint8_t slot, const uint8_t *usb_report, size_t size, uint8_t path_flags);
void dongle_bluetooth_send_dualsense_audio_haptics(
    uint8_t slot, uint8_t motor_left, uint8_t motor_right);
int dongle_bluetooth_send_dualsense_audio_report(
    uint8_t slot, const uint8_t report[547]);
bool dongle_bluetooth_dualsense_headset_plugged(uint8_t slot);
bool dongle_bluetooth_dualsense_mic_active(uint8_t slot);
void dongle_bluetooth_set_dualsense_audio_volume(
    uint8_t slot, uint8_t spk_vol, uint8_t hp_vol);
void dongle_bluetooth_set_dualsense_audio_mute(uint8_t slot, bool mute);
void dongle_bluetooth_set_rumble_gain(uint16_t gain_pct);
bool dongle_bluetooth_send_dualsense_feature(
    uint8_t slot, const uint8_t *usb_report, size_t size);
bool dongle_bluetooth_dualsense_metrics(
    uint8_t slot, uint8_t out[DONGLE_DUALSENSE_METRICS_PAYLOAD_SIZE]);
int dongle_bluetooth_send_a2dp_media(const uint8_t *pdu, size_t len);
uint8_t dongle_bluetooth_a2dp_tx_queue_depth(void);
void dongle_bluetooth_set_audio_codec(uint8_t codec);
void dongle_bluetooth_set_usb_sample_rate(uint32_t sample_rate_hz);
uint8_t dongle_bluetooth_active_audio_codec(void);
void dongle_bluetooth_set_ota_suspended(bool suspended);
bool dongle_bluetooth_ota_is_suspended(void);
#endif
