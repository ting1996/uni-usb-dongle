#include "dongle/bt_peer_policy.h"

int dongle_bt_select_idle_peer(const dongle_bt_peer_slot_info_t *slots,
                               size_t count,
                               bool is_audio)
{
    if (slots == NULL || count == 0U) {
        return -1;
    }
    const uint8_t target_role = is_audio ? 1U : 0U;
    for (unsigned pass = 0U; pass < 3U; ++pass) {
        for (size_t i = 0U; i < count; ++i) {
            if (slots[i].busy) {
                continue;
            }
            if (pass == 0U && slots[i].saved) {
                continue;
            }
            if (pass == 1U && slots[i].role != target_role) {
                continue;
            }
            return (int)i;
        }
    }
    return -1;
}

uint32_t dongle_bt_next_retry_delay_ms(uint8_t *backoff_exp)
{
    if (backoff_exp == NULL) {
        return 10000U;
    }
    const uint8_t exp = (*backoff_exp < 3U) ? *backoff_exp : 3U;
    uint32_t delay_ms = 10000U << exp;
    if (delay_ms > 60000U) {
        delay_ms = 60000U;
    }
    if (*backoff_exp < 3U) {
        ++(*backoff_exp);
    }
    return delay_ms;
}

dongle_bt_role_action_t dongle_bt_role_step(uint8_t *stage,
                                            uint32_t *deadline_ticks,
                                            uint32_t now_ticks,
                                            uint32_t timeout_ticks,
                                            bool is_central,
                                            bool authenticated)
{
    if (stage == NULL || deadline_ticks == NULL || *stage == 0U) {
        return DONGLE_BT_ROLE_ACTION_NONE;
    }
    if (is_central) {
        *stage = 0U;
        return DONGLE_BT_ROLE_ACTION_BECAME_CENTRAL;
    }
    if ((int32_t)(now_ticks - *deadline_ticks) < 0) {
        return DONGLE_BT_ROLE_ACTION_NONE;
    }
    if (*stage == 1U || *stage == 3U) {
        if (*stage == 3U && !authenticated) {
            return DONGLE_BT_ROLE_ACTION_NONE;
        }
        *deadline_ticks = now_ticks + timeout_ticks;
        return DONGLE_BT_ROLE_ACTION_REQUEST_CENTRAL;
    }
    *stage = (*stage == 2U) ? 3U : 0U;
    return (*stage == 0U) ? DONGLE_BT_ROLE_ACTION_REMAINS_PERIPHERAL
                          : DONGLE_BT_ROLE_ACTION_NONE;
}

dongle_bt_role_action_t dongle_bt_role_on_request_result(uint8_t *stage,
                                                         int err)
{
    if (stage == NULL || *stage == 0U) {
        return DONGLE_BT_ROLE_ACTION_NONE;
    }
    if (err != 0) {
        *stage = (*stage == 1U) ? 3U : 0U;
        return (*stage == 0U) ? DONGLE_BT_ROLE_ACTION_REMAINS_PERIPHERAL
                              : DONGLE_BT_ROLE_ACTION_NONE;
    }
    ++(*stage);
    return DONGLE_BT_ROLE_ACTION_NONE;
}
