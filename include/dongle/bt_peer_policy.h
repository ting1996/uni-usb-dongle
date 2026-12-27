#ifndef DONGLE_BT_PEER_POLICY_H
#define DONGLE_BT_PEER_POLICY_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
    bool busy;
    bool saved;
    uint8_t role; /* 0 controller; 1 A2DP headphone */
} dongle_bt_peer_slot_info_t;

typedef enum {
    DONGLE_BT_ROLE_ACTION_NONE = 0,
    DONGLE_BT_ROLE_ACTION_BECAME_CENTRAL = 1,
    DONGLE_BT_ROLE_ACTION_REQUEST_CENTRAL = 2,
    DONGLE_BT_ROLE_ACTION_REMAINS_PERIPHERAL = 3,
} dongle_bt_role_action_t;

int dongle_bt_select_idle_peer(const dongle_bt_peer_slot_info_t *slots,
                               size_t count,
                               bool is_audio);

uint32_t dongle_bt_next_retry_delay_ms(uint8_t *backoff_exp);

dongle_bt_role_action_t dongle_bt_role_step(uint8_t *stage,
                                            uint32_t *deadline_ticks,
                                            uint32_t now_ticks,
                                            uint32_t timeout_ticks,
                                            bool is_central,
                                            bool authenticated);

dongle_bt_role_action_t dongle_bt_role_on_request_result(uint8_t *stage,
                                                         int err);

#endif
