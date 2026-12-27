#include "dongle/ldac_abr.h"

#include <stdio.h>
#include <stdlib.h>

#define CHECK(expr)                                                                 \
    do {                                                                            \
        if (!(expr)) {                                                              \
            fprintf(stderr, "CHECK failed at line %d: %s\n", __LINE__, #expr);      \
            exit(1);                                                                \
        }                                                                           \
    } while (0)

static void test_tier_mapping_and_null_safety(void)
{
    CHECK(dongle_ldac_tier_to_eqmid(DONGLE_LDAC_TIER_Q3) == 6U);
    CHECK(dongle_ldac_tier_to_eqmid(DONGLE_LDAC_TIER_Q2) == 5U);
    CHECK(dongle_ldac_tier_to_eqmid(DONGLE_LDAC_TIER_MQ) == 2U);
    CHECK(dongle_ldac_tier_to_eqmid(DONGLE_LDAC_TIER_Q1) == 4U);
    CHECK(dongle_ldac_tier_to_eqmid(DONGLE_LDAC_TIER_Q0) == 3U);
    CHECK(dongle_ldac_tier_to_eqmid(DONGLE_LDAC_TIER_SQ) == 1U);

    CHECK(dongle_ldac_eqmid_to_tier(6U) == DONGLE_LDAC_TIER_Q3);
    CHECK(dongle_ldac_eqmid_to_tier(5U) == DONGLE_LDAC_TIER_Q2);
    CHECK(dongle_ldac_eqmid_to_tier(2U) == DONGLE_LDAC_TIER_MQ);
    CHECK(dongle_ldac_eqmid_to_tier(4U) == DONGLE_LDAC_TIER_Q1);
    CHECK(dongle_ldac_eqmid_to_tier(3U) == DONGLE_LDAC_TIER_Q0);
    CHECK(dongle_ldac_eqmid_to_tier(1U) == DONGLE_LDAC_TIER_SQ);
    CHECK(dongle_ldac_eqmid_to_tier(0U) == DONGLE_LDAC_TIER_SQ); /* never HQ */
    CHECK(dongle_ldac_eqmid_to_tier(99U) == DONGLE_LDAC_TIER_MQ);

    dongle_ldac_abr_init(NULL, 0ULL, false);
    CHECK(dongle_ldac_abr_eqmid(NULL) == 0xFFU);
    CHECK(!dongle_ldac_abr_set_controller_active(NULL, true, 0ULL));
    CHECK(!dongle_ldac_abr_force_stepdown(NULL, 1U, 0ULL));
    CHECK(!dongle_ldac_abr_on_packet(NULL, 0ULL, 0U, 0U, 0U, false, true));
}

static void test_fast_clean_link_climbs_to_sq(void)
{
    dongle_ldac_abr_t abr;
    dongle_ldac_abr_init(&abr, 0ULL, false);
    CHECK(dongle_ldac_abr_eqmid(&abr) == 2U); /* MQ */

    /* Before 1.5 s, stays at MQ. */
    CHECK(!dongle_ldac_abr_on_packet(&abr, 1400000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_MQ);

    /* At 1.5 s, probes MQ -> Q1. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 1500000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q1);
    CHECK(abr.probing);

    /* At 3.3 s (1.8 s hold), promotes Q1 and chains into Q0 probe. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 3300000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q0);
    CHECK(abr.probing);

    /* At 5.1 s (1.8 s hold), promotes Q0 and chains into SQ probe. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 5100000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_SQ);
    CHECK(abr.probing);

    /* At 6.9 s, promotes SQ and holds steady (never HQ). */
    CHECK(!dongle_ldac_abr_on_packet(&abr, 6900000ULL, 0U, 0U, 100U, false, true));
    CHECK(!abr.probing);
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_SQ);
    CHECK(dongle_ldac_abr_eqmid(&abr) == 1U);

    for (uint64_t t = 8000000ULL; t <= 40000000ULL; t += 1000000ULL) {
        CHECK(!dongle_ldac_abr_on_packet(&abr, t, 0U, 0U, 100U, false, true));
        CHECK(abr.current_tier == DONGLE_LDAC_TIER_SQ);
    }
}

static void test_constrained_link_reverts_and_latches(void)
{
    dongle_ldac_abr_t abr;
    dongle_ldac_abr_init(&abr, 0ULL, false);

    /* Probe MQ -> Q1 at 1.5 s. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 1500000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q1);
    CHECK(abr.probing);

    /* Transient controller jitter (tx_qdepth 2 and three 3s) must NOT abort probe. */
    CHECK(!dongle_ldac_abr_on_packet(&abr, 1550000ULL, 2U, 0U, 100U, false, true));
    CHECK(abr.probing);
    CHECK(!dongle_ldac_abr_on_packet(&abr, 1570000ULL, 3U, 0U, 100U, false, true));
    CHECK(abr.probing);
    CHECK(!dongle_ldac_abr_on_packet(&abr, 1590000ULL, 3U, 0U, 100U, false, true));
    CHECK(abr.probing);
    CHECK(!dongle_ldac_abr_on_packet(&abr, 1605000ULL, 3U, 0U, 100U, false, true));
    CHECK(abr.probing);

    /* Fourth consecutive tx_qdepth == 3 hit aborts probe, reverts to MQ, latches for 120 s. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 1620000ULL, 3U, 0U, 100U, false, true));
    CHECK(!abr.probing);
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_MQ);
    CHECK(abr.ceiling_tier == DONGLE_LDAC_TIER_MQ);
    CHECK(abr.probe_fail_streak == 1U);
    CHECK(abr.ceiling_unlock_us == 1620000ULL + 120000000ULL);

    /* Must NOT oscillate every 15-60 s during the 120 s latch window. */
    for (uint64_t t = 5000000ULL; t < 121620000ULL; t += 5000000ULL) {
        CHECK(!dongle_ldac_abr_on_packet(&abr, t, 0U, 0U, 100U, false, true));
        CHECK(abr.current_tier == DONGLE_LDAC_TIER_MQ);
    }

    /* After 120 s cooldown, retries Q1 once. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 121620000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q1);
    CHECK(abr.probing);

    /* Second failure (tx_qdepth == 4, controller 100% full) latches for 300 s. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 121700000ULL, 4U, 0U, 100U, false, true));
    CHECK(!abr.probing);
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_MQ);
    CHECK(abr.ceiling_unlock_us == 121700000ULL + 300000000ULL);

    /* Stays latched at MQ for 299 s. */
    CHECK(!dongle_ldac_abr_on_packet(&abr, 421600000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_MQ);

    /* Retries Q1 after the 300 s cooldown expires. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 421700000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q1);
    CHECK(abr.probing);
}

static void test_below_mq_never_latches_and_recovers_with_inflight_pkt(void)
{
    dongle_ldac_abr_t abr;
    dongle_ldac_abr_init(&abr, 0ULL, false);

    /* Force stepdown MQ -> Q2. */
    CHECK(dongle_ldac_abr_force_stepdown(&abr, 1U, 1000000ULL));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q2);

    /* Recovers Q2 -> MQ after backoff even with 1 packet in flight. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 9000000ULL, 1U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_MQ);
    CHECK(abr.probing);

    /* Fail Q2 -> MQ probe #1 (controller full + L2CAP spilling): ceiling must stay >= MQ (SQ). */
    CHECK(dongle_ldac_abr_on_packet(&abr, 9100000ULL, 5U, 0U, 100U, false, true));
    CHECK(!abr.probing);
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q2);
    CHECK(abr.ceiling_tier == DONGLE_LDAC_TIER_SQ);

    /* Retry after 15 s backoff with 1 packet in flight, then fail #2. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 24100000ULL, 1U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_MQ);
    CHECK(abr.probing);
    CHECK(dongle_ldac_abr_on_packet(&abr, 24200000ULL, 5U, 0U, 100U, false, true));
    CHECK(!abr.probing);
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q2);
    CHECK(abr.ceiling_tier == DONGLE_LDAC_TIER_SQ);

    /* Still recovers cleanly back to MQ after 30 s backoff with 1 pkt in flight. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 54200000ULL, 1U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_MQ);
    CHECK(abr.probing);
    CHECK(!dongle_ldac_abr_on_packet(&abr, 56000000ULL, 1U, 0U, 100U, false, true));
    CHECK(!abr.probing);
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_MQ);

    /* Once RF stays clean past the backoff window, climbs MQ -> Q1 -> Q0 -> SQ (1). */
    CHECK(dongle_ldac_abr_on_packet(&abr, 116000000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q1);
    CHECK(!dongle_ldac_abr_on_packet(&abr, 117800000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q1);
    CHECK(dongle_ldac_abr_on_packet(&abr, 147800000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q0);
    CHECK(!dongle_ldac_abr_on_packet(&abr, 149600000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q0);
    CHECK(dongle_ldac_abr_on_packet(&abr, 179600000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_SQ);
    CHECK(!dongle_ldac_abr_on_packet(&abr, 181400000ULL, 0U, 0U, 100U, false, true));
    CHECK(!abr.probing);
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_SQ);
}

static void test_transient_burst_and_repeated_steady_drops(void)
{
    dongle_ldac_abr_t abr;
    dongle_ldac_abr_init(&abr, 0ULL, false);

    /* Climb cleanly to steady SQ. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 1500000ULL, 0U, 0U, 100U, false, true));
    CHECK(dongle_ldac_abr_on_packet(&abr, 3300000ULL, 0U, 0U, 100U, false, true));
    CHECK(dongle_ldac_abr_on_packet(&abr, 5100000ULL, 0U, 0U, 100U, false, true));
    CHECK(!dongle_ldac_abr_on_packet(&abr, 6900000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_SQ);

    /* Transient RF burst at steady SQ -> stepdown to Q0, backoff 8 s. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 8000000ULL, 0U, 1U, 1000U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q0);
    CHECK(abr.step_up_interval_us == 8000000ULL);

    /* Cooldown suppresses back-to-back drop within 200 ms. */
    CHECK(!dongle_ldac_abr_on_packet(&abr, 8100000ULL, 0U, 1U, 1000U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q0);

    /* Recover back to SQ after 8 s. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 16000000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_SQ);
    CHECK(abr.probing);
    CHECK(!dongle_ldac_abr_on_packet(&abr, 17800000ULL, 0U, 0U, 100U, false, true));
    CHECK(!abr.probing);
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_SQ);

    /* Second steady drop from SQ within 30 s -> lowers ceiling to Q0 for 120 s. */
    CHECK(dongle_ldac_abr_on_packet(&abr, 20000000ULL, 0U, 1U, 1000U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q0);
    CHECK(abr.ceiling_tier == DONGLE_LDAC_TIER_Q0);
    CHECK(abr.ceiling_unlock_us == 20000000ULL + 120000000ULL);
}

static void test_controller_coex_clamp_and_force_stepdown(void)
{
    dongle_ldac_abr_t abr;
    dongle_ldac_abr_init(&abr, 0ULL, false);

    CHECK(dongle_ldac_abr_on_packet(&abr, 1500000ULL, 0U, 0U, 100U, false, true));
    CHECK(dongle_ldac_abr_on_packet(&abr, 3300000ULL, 0U, 0U, 100U, false, true));
    CHECK(dongle_ldac_abr_on_packet(&abr, 5100000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_SQ);

    /* Controller connect immediately clamps SQ -> MQ. */
    CHECK(dongle_ldac_abr_set_controller_active(&abr, true, 6000000ULL));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_MQ);
    CHECK(!abr.probing);

    /* While controller active, never climbs above MQ. */
    CHECK(!dongle_ldac_abr_on_packet(&abr, 20000000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_MQ);

    /* Force stepdown drops MQ -> Q3. */
    CHECK(dongle_ldac_abr_force_stepdown(&abr, 2U, 21000000ULL));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q3);

    /* Controller disconnects -> can recover back toward MQ -> SQ. */
    CHECK(!dongle_ldac_abr_set_controller_active(&abr, false, 22000000ULL));
    CHECK(dongle_ldac_abr_on_packet(&abr, 30000000ULL, 0U, 0U, 100U, false, true));
    CHECK(abr.current_tier == DONGLE_LDAC_TIER_Q2);
}

static void test_tx_qdepth_calculation_and_clamping(void)
{
    uint8_t max_pkts = 4U;
    CHECK(dongle_ldac_abr_tx_qdepth(4U, &max_pkts, 0U) == 0U);
    CHECK(dongle_ldac_abr_tx_qdepth(3U, &max_pkts, 0U) == 1U);
    CHECK(dongle_ldac_abr_tx_qdepth(0U, &max_pkts, 0U) == 4U);
    CHECK(dongle_ldac_abr_tx_qdepth(0U, &max_pkts, 3U) == 7U);

    /* Dynamic watermark growth when controller advertises > 4 buffers. */
    CHECK(dongle_ldac_abr_tx_qdepth(8U, &max_pkts, 0U) == 0U);
    CHECK(max_pkts == 8U);
    CHECK(dongle_ldac_abr_tx_qdepth(5U, &max_pkts, 2U) == 5U);

    /* Out-of-range free count (> 32) must not corrupt watermark. */
    CHECK(dongle_ldac_abr_tx_qdepth(100U, &max_pkts, 2U) == 2U);
    CHECK(max_pkts == 8U);

    /* Overflow-safe clamping to 255. */
    CHECK(dongle_ldac_abr_tx_qdepth(0U, &max_pkts, UINT32_MAX) == 255U);
    CHECK(dongle_ldac_abr_tx_qdepth(0U, &max_pkts, 254U) == 255U);

    /* NULL watermark defaults to 4. */
    CHECK(dongle_ldac_abr_tx_qdepth(2U, NULL, 1U) == 3U);
}

int main(void)
{
    test_tier_mapping_and_null_safety();
    test_tx_qdepth_calculation_and_clamping();
    test_fast_clean_link_climbs_to_sq();
    test_constrained_link_reverts_and_latches();
    test_below_mq_never_latches_and_recovers_with_inflight_pkt();
    test_transient_burst_and_repeated_steady_drops();
    test_controller_coex_clamp_and_force_stepdown();
    puts("ldac_abr tests passed");
    return 0;
}
