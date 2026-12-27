#include "dongle/ldac_abr.h"

#include <stddef.h>

#define LDAC_ABR_INITIAL_RAMP_WAIT_US  1500000ULL
#define LDAC_ABR_PROBE_HOLD_US         1800000ULL
#define LDAC_ABR_STEADY_DROP_COOLDN_US 200000ULL
#define LDAC_ABR_STEADY_DROP_WIN_US    30000000ULL
#define LDAC_ABR_CEILING_RETRY_US      120000000ULL
#define LDAC_ABR_CEILING_RETRY_LONG_US 300000000ULL
#define LDAC_ABR_MIN_STEP_UP_US        8000000ULL
#define LDAC_ABR_PROBE_FAIL_STEP_UP_US 15000000ULL
#define LDAC_ABR_MAX_STEP_UP_US        60000000ULL

uint8_t dongle_ldac_tier_to_eqmid(dongle_ldac_tier_t tier)
{
    switch (tier) {
        case DONGLE_LDAC_TIER_Q3: return 6U;
        case DONGLE_LDAC_TIER_Q2: return 5U;
        case DONGLE_LDAC_TIER_MQ: return 2U;
        case DONGLE_LDAC_TIER_Q1: return 4U;
        case DONGLE_LDAC_TIER_Q0: return 3U;
        case DONGLE_LDAC_TIER_SQ: return 1U;
        default:                  return 2U;
    }
}

dongle_ldac_tier_t dongle_ldac_eqmid_to_tier(uint8_t eqmid)
{
    switch (eqmid) {
        case 6U: return DONGLE_LDAC_TIER_Q3;
        case 5U: return DONGLE_LDAC_TIER_Q2;
        case 2U: return DONGLE_LDAC_TIER_MQ;
        case 4U: return DONGLE_LDAC_TIER_Q1;
        case 3U: return DONGLE_LDAC_TIER_Q0;
        case 1U: return DONGLE_LDAC_TIER_SQ;
        case 0U: return DONGLE_LDAC_TIER_SQ; /* Never enter HQ (0). */
        default: return DONGLE_LDAC_TIER_MQ;
    }
}

static uint8_t effective_max_tier(const dongle_ldac_abr_t *abr, uint64_t now_us)
{
    uint8_t max_tier = abr->ceiling_tier;
    if (max_tier >= (uint8_t)DONGLE_LDAC_TIER_COUNT) {
        max_tier = (uint8_t)DONGLE_LDAC_TIER_SQ;
    }
    if (!abr->controller_active &&
        max_tier < (uint8_t)DONGLE_LDAC_TIER_SQ &&
        abr->ceiling_unlock_us != UINT64_MAX &&
        now_us >= abr->ceiling_unlock_us) {
        ++max_tier;
    }
    if (abr->controller_active && max_tier > (uint8_t)DONGLE_LDAC_TIER_MQ) {
        max_tier = (uint8_t)DONGLE_LDAC_TIER_MQ;
    }
    return max_tier;
}

void dongle_ldac_abr_init(dongle_ldac_abr_t *abr,
                          uint64_t now_us,
                          bool controller_active)
{
    if (abr == NULL) {
        return;
    }
    abr->current_tier = (uint8_t)DONGLE_LDAC_TIER_MQ;
    abr->ceiling_tier = (uint8_t)DONGLE_LDAC_TIER_SQ;
    abr->probe_fail_streak = 0U;
    abr->controller_active = controller_active;
    abr->probing = false;
    abr->probe_from_tier = (uint8_t)DONGLE_LDAC_TIER_MQ;
    abr->consec_qdepth_hits = 0U;
    abr->steady_drop_count = 0U;
    abr->last_drop_from_tier = (uint8_t)DONGLE_LDAC_TIER_MQ;
    abr->state_since_us = now_us;
    abr->last_congestion_us = 0ULL;
    abr->last_drop_window_us = 0ULL;
    abr->ceiling_unlock_us = 0ULL;
    abr->step_up_interval_us = LDAC_ABR_INITIAL_RAMP_WAIT_US;
}

uint8_t dongle_ldac_abr_eqmid(const dongle_ldac_abr_t *abr)
{
    if (abr == NULL) {
        return 0xFFU;
    }
    return dongle_ldac_tier_to_eqmid((dongle_ldac_tier_t)abr->current_tier);
}

bool dongle_ldac_abr_set_controller_active(dongle_ldac_abr_t *abr,
                                           bool active,
                                           uint64_t now_us)
{
    if (abr == NULL) {
        return false;
    }
    const bool changed_state = (abr->controller_active != active);
    abr->controller_active = active;
    if (active) {
        if (abr->probing) {
            abr->probing = false;
            abr->consec_qdepth_hits = 0U;
        }
        if (abr->current_tier > (uint8_t)DONGLE_LDAC_TIER_MQ) {
            abr->current_tier = (uint8_t)DONGLE_LDAC_TIER_MQ;
            abr->state_since_us = now_us;
            return true;
        }
        return false;
    }
    if (changed_state) {
        abr->state_since_us = now_us;
    }
    return false;
}

bool dongle_ldac_abr_force_stepdown(dongle_ldac_abr_t *abr,
                                    uint8_t steps,
                                    uint64_t now_us)
{
    if (abr == NULL) {
        return false;
    }
    abr->probing = false;
    abr->consec_qdepth_hits = 0U;
    abr->last_congestion_us = now_us;
    abr->state_since_us = now_us;
    if (abr->step_up_interval_us < LDAC_ABR_MIN_STEP_UP_US) {
        abr->step_up_interval_us = LDAC_ABR_MIN_STEP_UP_US;
    }
    const uint8_t prev = abr->current_tier;
    if (steps >= abr->current_tier) {
        abr->current_tier = (uint8_t)DONGLE_LDAC_TIER_Q3;
    } else {
        abr->current_tier = (uint8_t)(abr->current_tier - steps);
    }
    return abr->current_tier != prev;
}

uint8_t dongle_ldac_abr_tx_qdepth(uint32_t free_ctrl_pkts,
                                  uint8_t *ctrl_pkts_max,
                                  uint32_t l2cap_qlen)
{
    uint8_t max_pkts = (ctrl_pkts_max != NULL && *ctrl_pkts_max > 0U)
        ? *ctrl_pkts_max
        : 4U;
    if (free_ctrl_pkts > (uint32_t)max_pkts && free_ctrl_pkts <= 32U) {
        max_pkts = (uint8_t)free_ctrl_pkts;
        if (ctrl_pkts_max != NULL) {
            *ctrl_pkts_max = max_pkts;
        }
    }
    const uint32_t ctrl_inflight = (free_ctrl_pkts < (uint32_t)max_pkts)
        ? ((uint32_t)max_pkts - free_ctrl_pkts)
        : 0U;
    if (l2cap_qlen >= 255U || ctrl_inflight >= (255U - l2cap_qlen)) {
        return 255U;
    }
    return (uint8_t)(ctrl_inflight + l2cap_qlen);
}

bool dongle_ldac_abr_on_packet(dongle_ldac_abr_t *abr,
                               uint64_t now_us,
                               uint8_t tx_qdepth,
                               unsigned retries,
                               uint32_t snd_dt_us,
                               bool pacer_congestion,
                               bool send_ok)
{
    if (abr == NULL) {
        return false;
    }

    if (tx_qdepth >= 3U) {
        if (abr->consec_qdepth_hits < 255U) {
            ++abr->consec_qdepth_hits;
        }
    } else {
        abr->consec_qdepth_hits = 0U;
    }

    const bool hard_cong = (!send_ok) ||
                           pacer_congestion ||
                           (retries >= 1U) ||
                           (snd_dt_us >= 6000U) ||
                           (tx_qdepth >= 5U) ||
                           (tx_qdepth >= 4U && abr->consec_qdepth_hits >= 3U);

    const bool probe_cong = hard_cong ||
                            (abr->probing && (tx_qdepth >= 4U || abr->consec_qdepth_hits >= 4U));

    if (abr->probing) {
        if (probe_cong) {
            abr->current_tier = abr->probe_from_tier;
            abr->probing = false;
            abr->consec_qdepth_hits = 0U;
            if (abr->probe_from_tier >= (uint8_t)DONGLE_LDAC_TIER_MQ) {
                if (abr->probe_from_tier < abr->ceiling_tier) {
                    abr->ceiling_tier = abr->probe_from_tier;
                    abr->probe_fail_streak = 1U;
                } else if (abr->probe_fail_streak < 255U) {
                    ++abr->probe_fail_streak;
                }
                abr->ceiling_unlock_us = now_us +
                    ((abr->probe_fail_streak >= 2U)
                         ? LDAC_ABR_CEILING_RETRY_LONG_US
                         : LDAC_ABR_CEILING_RETRY_US);
            }
            abr->last_congestion_us = now_us;
            abr->state_since_us = now_us;
            if (abr->step_up_interval_us < LDAC_ABR_PROBE_FAIL_STEP_UP_US) {
                abr->step_up_interval_us = LDAC_ABR_PROBE_FAIL_STEP_UP_US;
            } else {
                abr->step_up_interval_us *= 2ULL;
                if (abr->step_up_interval_us > LDAC_ABR_MAX_STEP_UP_US) {
                    abr->step_up_interval_us = LDAC_ABR_MAX_STEP_UP_US;
                }
            }
            return true;
        }

        if (now_us >= abr->state_since_us &&
            (now_us - abr->state_since_us) >= LDAC_ABR_PROBE_HOLD_US) {
            abr->probing = false;
            abr->consec_qdepth_hits = 0U;
            abr->probe_fail_streak = 0U;
            if (abr->current_tier > abr->ceiling_tier) {
                abr->ceiling_tier = abr->current_tier;
            }
            abr->state_since_us = now_us;

            const uint8_t max_tier = effective_max_tier(abr, now_us);
            if (abr->last_congestion_us == 0ULL &&
                abr->current_tier < max_tier &&
                tx_qdepth <= 1U &&
                snd_dt_us < 4000U) {
                abr->probe_from_tier = abr->current_tier;
                ++abr->current_tier;
                abr->probing = true;
                abr->state_since_us = now_us;
                return true;
            }
        }
        return false;
    }

    if (hard_cong) {
        const bool cooldown_ok =
            (abr->last_congestion_us == 0ULL) ||
            (now_us >= abr->last_congestion_us &&
             (now_us - abr->last_congestion_us) >= LDAC_ABR_STEADY_DROP_COOLDN_US);
        if (!cooldown_ok) {
            return false;
        }
        abr->last_congestion_us = now_us;
        abr->state_since_us = now_us;
        if (abr->current_tier > (uint8_t)DONGLE_LDAC_TIER_Q3) {
            if (abr->last_drop_from_tier == abr->current_tier &&
                now_us >= abr->last_drop_window_us &&
                (now_us - abr->last_drop_window_us) <= LDAC_ABR_STEADY_DROP_WIN_US) {
                if (abr->steady_drop_count < 255U) {
                    ++abr->steady_drop_count;
                }
            } else {
                abr->last_drop_from_tier = abr->current_tier;
                abr->last_drop_window_us = now_us;
                abr->steady_drop_count = 1U;
            }
            --abr->current_tier;
            if (abr->steady_drop_count >= 2U &&
                abr->current_tier >= (uint8_t)DONGLE_LDAC_TIER_MQ) {
                abr->ceiling_tier = abr->current_tier;
                abr->ceiling_unlock_us = now_us + LDAC_ABR_CEILING_RETRY_US;
                abr->steady_drop_count = 0U;
            }
            if (abr->step_up_interval_us < LDAC_ABR_MIN_STEP_UP_US) {
                abr->step_up_interval_us = LDAC_ABR_MIN_STEP_UP_US;
            } else {
                abr->step_up_interval_us *= 2ULL;
                if (abr->step_up_interval_us > LDAC_ABR_MAX_STEP_UP_US) {
                    abr->step_up_interval_us = LDAC_ABR_MAX_STEP_UP_US;
                }
            }
            return true;
        }
        return false;
    }

    if (tx_qdepth <= 1U && snd_dt_us < 4000U) {
        if (abr->last_congestion_us != 0ULL &&
            now_us >= abr->last_congestion_us &&
            (now_us - abr->last_congestion_us) >= 60000000ULL &&
            abr->step_up_interval_us > LDAC_ABR_MIN_STEP_UP_US) {
            abr->step_up_interval_us /= 2ULL;
            if (abr->step_up_interval_us < LDAC_ABR_MIN_STEP_UP_US) {
                abr->step_up_interval_us = LDAC_ABR_MIN_STEP_UP_US;
            }
        }
        const uint8_t max_tier = effective_max_tier(abr, now_us);
        const uint64_t wait_us = (abr->last_congestion_us == 0ULL)
            ? LDAC_ABR_INITIAL_RAMP_WAIT_US
            : abr->step_up_interval_us;
        const bool state_ok =
            (now_us >= abr->state_since_us) &&
            ((now_us - abr->state_since_us) >= wait_us);
        const bool cong_ok =
            (abr->last_congestion_us == 0ULL) ||
            (now_us >= abr->last_congestion_us &&
             (now_us - abr->last_congestion_us) >= wait_us);
        if (abr->current_tier < max_tier && state_ok && cong_ok) {
            abr->probe_from_tier = abr->current_tier;
            ++abr->current_tier;
            abr->probing = true;
            abr->consec_qdepth_hits = 0U;
            abr->state_since_us = now_us;
            return true;
        }
    }

    return false;
}
