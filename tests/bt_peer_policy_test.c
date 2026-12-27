#include "dongle/bt_peer_policy.h"

#include <stdio.h>
#include <stdlib.h>

#define CHECK(expr)                                                                 \
    do {                                                                            \
        if (!(expr)) {                                                              \
            fprintf(stderr, "CHECK failed at line %d: %s\n", __LINE__, #expr);      \
            exit(1);                                                                \
        }                                                                           \
    } while (0)

static void test_select_idle_peer(void)
{
    CHECK(dongle_bt_select_idle_peer(NULL, 3U, true) == -1);
    CHECK(dongle_bt_select_idle_peer((const dongle_bt_peer_slot_info_t[1]){{false, false, 0U}}, 0U, true) == -1);

    /* Pass 0 prefers unsaved idle slots even if role differs. */
    const dongle_bt_peer_slot_info_t unsaved_case[3] = {
        { .busy = true,  .saved = false, .role = 1U },
        { .busy = false, .saved = true,  .role = 1U },
        { .busy = false, .saved = false, .role = 0U },
    };
    CHECK(dongle_bt_select_idle_peer(unsaved_case, 3U, true) == 2);

    /* Pass 1 prefers matching role when all idle slots are saved. */
    const dongle_bt_peer_slot_info_t saved_role_case[3] = {
        { .busy = false, .saved = true, .role = 0U },
        { .busy = false, .saved = true, .role = 1U },
        { .busy = true,  .saved = true, .role = 1U },
    };
    CHECK(dongle_bt_select_idle_peer(saved_role_case, 3U, true) == 1);
    CHECK(dongle_bt_select_idle_peer(saved_role_case, 3U, false) == 0);

    /* Pass 2 reuses cross-role saved idle slot if needed. */
    const dongle_bt_peer_slot_info_t fallback_case[3] = {
        { .busy = true,  .saved = true, .role = 1U },
        { .busy = false, .saved = true, .role = 0U },
        { .busy = true,  .saved = true, .role = 1U },
    };
    CHECK(dongle_bt_select_idle_peer(fallback_case, 3U, true) == 1);

    /* All busy returns -1. */
    const dongle_bt_peer_slot_info_t full_case[3] = {
        { .busy = true, .saved = false, .role = 0U },
        { .busy = true, .saved = true,  .role = 0U },
        { .busy = true, .saved = true,  .role = 1U },
    };
    CHECK(dongle_bt_select_idle_peer(full_case, 3U, false) == -1);
}

static void test_retry_backoff(void)
{
    uint8_t exp = 0U;
    CHECK(dongle_bt_next_retry_delay_ms(NULL) == 10000U);
    CHECK(dongle_bt_next_retry_delay_ms(&exp) == 10000U && exp == 1U);
    CHECK(dongle_bt_next_retry_delay_ms(&exp) == 20000U && exp == 2U);
    CHECK(dongle_bt_next_retry_delay_ms(&exp) == 40000U && exp == 3U);
    CHECK(dongle_bt_next_retry_delay_ms(&exp) == 60000U && exp == 3U);
    CHECK(dongle_bt_next_retry_delay_ms(&exp) == 60000U && exp == 3U);
}

static void test_role_switch_fsm(void)
{
    /* Immediate central link. */
    uint8_t stage = 1U;
    uint32_t deadline = 100U;
    CHECK(dongle_bt_role_step(&stage, &deadline, 100U, 1000U, true, false) ==
          DONGLE_BT_ROLE_ACTION_BECAME_CENTRAL);
    CHECK(stage == 0U);
    CHECK(dongle_bt_role_step(&stage, &deadline, 200U, 1000U, false, true) ==
          DONGLE_BT_ROLE_ACTION_NONE);

    /* Stage 1 error -> stage 3 waits for auth -> stage 3 ok -> stage 4 central. */
    stage = 1U;
    deadline = 500U;
    CHECK(dongle_bt_role_step(&stage, &deadline, 499U, 1000U, false, false) ==
          DONGLE_BT_ROLE_ACTION_NONE);
    CHECK(dongle_bt_role_step(&stage, &deadline, 500U, 1000U, false, false) ==
          DONGLE_BT_ROLE_ACTION_REQUEST_CENTRAL);
    CHECK(deadline == 1500U);
    CHECK(dongle_bt_role_on_request_result(&stage, -13) == DONGLE_BT_ROLE_ACTION_NONE);
    CHECK(stage == 3U);
    /* Still unauthenticated at deadline -> wait. */
    CHECK(dongle_bt_role_step(&stage, &deadline, 1600U, 1000U, false, false) ==
          DONGLE_BT_ROLE_ACTION_NONE);
    CHECK(stage == 3U);
    /* Once authenticated -> retry request. */
    CHECK(dongle_bt_role_step(&stage, &deadline, 1700U, 1000U, false, true) ==
          DONGLE_BT_ROLE_ACTION_REQUEST_CENTRAL);
    CHECK(deadline == 2700U);
    CHECK(dongle_bt_role_on_request_result(&stage, 0) == DONGLE_BT_ROLE_ACTION_NONE);
    CHECK(stage == 4U);
    CHECK(dongle_bt_role_step(&stage, &deadline, 1800U, 1000U, true, true) ==
          DONGLE_BT_ROLE_ACTION_BECAME_CENTRAL);
    CHECK(stage == 0U);

    /* Stage 2 timeout -> stage 3 -> stage 4 timeout -> REMAINS_PERIPHERAL. */
    stage = 2U;
    deadline = 1000U;
    CHECK(dongle_bt_role_step(&stage, &deadline, 1000U, 1000U, false, true) ==
          DONGLE_BT_ROLE_ACTION_NONE);
    CHECK(stage == 3U);
    CHECK(dongle_bt_role_step(&stage, &deadline, 1100U, 1000U, false, true) ==
          DONGLE_BT_ROLE_ACTION_REQUEST_CENTRAL);
    CHECK(dongle_bt_role_on_request_result(&stage, 0) == DONGLE_BT_ROLE_ACTION_NONE);
    CHECK(stage == 4U);
    CHECK(dongle_bt_role_step(&stage, &deadline, 2100U, 1000U, false, true) ==
          DONGLE_BT_ROLE_ACTION_REMAINS_PERIPHERAL);
    CHECK(stage == 0U);

    /* uint32_t tick wraparound check: 0xFFFFFFF0 -> 0x00000020. */
    stage = 1U;
    deadline = 0xFFFFFFF0U;
    CHECK(dongle_bt_role_step(&stage, &deadline, 0xFFFFFFEFU, 1000U, false, false) ==
          DONGLE_BT_ROLE_ACTION_NONE);
    CHECK(dongle_bt_role_step(&stage, &deadline, 0x00000020U, 1000U, false, false) ==
          DONGLE_BT_ROLE_ACTION_REQUEST_CENTRAL);
    CHECK(deadline == (uint32_t)(0x00000020U + 1000U));
}

int main(void)
{
    test_select_idle_peer();
    test_retry_backoff();
    test_role_switch_fsm();
    puts("bt_peer_policy tests passed");
    return 0;
}
