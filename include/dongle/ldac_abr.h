#ifndef DONGLE_LDAC_ABR_H
#define DONGLE_LDAC_ABR_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Ordered lowest-to-highest bitrate. */
typedef enum {
    DONGLE_LDAC_TIER_Q3 = 0, /* EQMID 6: 226/246 kbps, 8 frames/pkt */
    DONGLE_LDAC_TIER_Q2 = 1, /* EQMID 5: 259/282 kbps, 7 frames/pkt */
    DONGLE_LDAC_TIER_MQ = 2, /* EQMID 2: 303/330 kbps, 6 frames/pkt */
    DONGLE_LDAC_TIER_Q1 = 3, /* EQMID 4: 366/396 kbps, 5 frames/pkt */
    DONGLE_LDAC_TIER_Q0 = 4, /* EQMID 3: 454/492 kbps, 4 frames/pkt */
    DONGLE_LDAC_TIER_SQ = 5, /* EQMID 1: 606/660 kbps, 3 frames/pkt */
    DONGLE_LDAC_TIER_COUNT = 6,
} dongle_ldac_tier_t;

typedef struct {
    uint8_t current_tier;
    uint8_t ceiling_tier;
    uint8_t probe_fail_streak;
    bool controller_active;
    bool probing;
    uint8_t probe_from_tier;
    uint8_t consec_qdepth_hits;
    uint8_t steady_drop_count;
    uint8_t last_drop_from_tier;
    uint64_t state_since_us;
    uint64_t last_congestion_us;
    uint64_t last_drop_window_us;
    uint64_t ceiling_unlock_us;
    uint64_t step_up_interval_us;
} dongle_ldac_abr_t;

uint8_t dongle_ldac_tier_to_eqmid(dongle_ldac_tier_t tier);
dongle_ldac_tier_t dongle_ldac_eqmid_to_tier(uint8_t eqmid);

void dongle_ldac_abr_init(dongle_ldac_abr_t *abr,
                          uint64_t now_us,
                          bool controller_active);

uint8_t dongle_ldac_abr_eqmid(const dongle_ldac_abr_t *abr);

bool dongle_ldac_abr_set_controller_active(dongle_ldac_abr_t *abr,
                                           bool active,
                                           uint64_t now_us);

bool dongle_ldac_abr_force_stepdown(dongle_ldac_abr_t *abr,
                                    uint8_t steps,
                                    uint64_t now_us);

uint8_t dongle_ldac_abr_tx_qdepth(uint32_t free_ctrl_pkts,
                                  uint8_t *ctrl_pkts_max,
                                  uint32_t l2cap_qlen);

bool dongle_ldac_abr_on_packet(dongle_ldac_abr_t *abr,
                               uint64_t now_us,
                               uint8_t tx_qdepth,
                               unsigned retries,
                               uint32_t snd_dt_us,
                               bool pacer_congestion,
                               bool send_ok);

#ifdef __cplusplus
}
#endif

#endif
