/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef E850_ISP_SESSION_H
#define E850_ISP_SESSION_H
#include "e850-isp-frame.h"

/* Experimental VGA front path. The owner opens the seven verified nodes in
 * this order and keeps them alive until teardown. No implicit default profile.
 * Never call configure before validating firmware, calibration and recovery. */
enum e850_node_id { SS1, VC0, S31, P31, I0S, M0P, M0S, E850_NODES };
enum { E850_SLOTS = 4, E850_RAW10 = 384000 };
struct e850_session {
    struct e850_trial *trial;
    int fatal;
    int fd[E850_NODES];
    struct e850_streams streams;
    unsigned attempted, configured, allocated, started, ended;
    int sensor_attempted, sensor_stop_error;
    unsigned failed_node;
    unsigned long failed_op;
};
int e850_configure(struct e850_session *s, const int fd[E850_NODES]);
/* Caller owns all DMA-BUF mappings. One outstanding frame per trial.
 * All buffers use index zero. The shot must be prepared with e850_31s.
 * VC0 is an OTF junction, not an additional RAW capture request. */
struct e850_trial {
    struct e850_pair ss1, p31, m0p;
    struct e850_isp_slot slot;
    struct e850_capture intermediate, output;
    unsigned request, returned;
    uint32_t leader_flags;
    const uint8_t *nv12;
};
int e850_begin(struct e850_session *s, struct e850_trial *t, uint32_t request);
/* Caller enforces temperature, driver health and monotonic deadline on
 * every call. Only -EAGAIN means wait. Never poll after a fatal error. */
int e850_advance(struct e850_session *s, struct e850_trial *t);
/* Call on all exits after begin, including errors. Close devices before
 * releasing mappings. Check sensor_stop_error and streams.stop_error. */
int e850_end(struct e850_session *s);
#endif
