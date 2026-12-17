/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef E850_ISP_SESSION_H
#define E850_ISP_SESSION_H
#include "e850-isp-frame.h"

/* Experimental VGA front path. The owner opens the seven verified nodes in
 * this order and keeps them alive until teardown. No implicit default profile.
 * Never call configure before validating firmware, calibration and recovery. */
enum e850_node_id { SS1, VC0, S31, P31, I0S, M0P, M0S, E850_NODES };
enum { E850_SLOTS = 4, E850_PIPE_DEPTH = E850_SLOTS, E850_RAW10 = 384000 };
struct e850_session {
    struct e850_trial *trial;
    int fatal;
    int fd[E850_NODES];
    struct e850_streams streams;
    unsigned attempted, configured, allocated, started, ended;
    int sensor_attempted, sensor_stop_error;
    unsigned meta_active;
    int meta_stop_error;
    unsigned failed_node;
    unsigned long failed_op;
    struct e850_ring *ring;
};
int e850_configure(struct e850_session *s, const int fd[E850_NODES]);
/* Caller owns all DMA-BUF mappings. One outstanding frame per trial.
 * A single trial uses index zero. The shot must be prepared with e850_31s.
 * VC0 is an OTF junction, not an additional RAW capture request. */
struct e850_trial {
    struct e850_pair ss1, p31, m0p;
    struct e850_isp_slot slot;
    struct e850_capture intermediate, output;
    unsigned request, returned;
    uint32_t leader_flags;
    const uint8_t *nv12;
    uint32_t frame;
};
/* Caller owns the six fresh mappings in SS1, 31P, M0P order. The returned
 * session and trial share one allocation. Free after all device fds close. */
int e850_new_setfile_preview(struct e850_session **session, struct e850_trial **trial,
                             const struct e850_pair pairs[3], uint32_t request,
                             const struct e850_color *color);
/* One independent set of SS1, 31P and M0P pairs per negotiated slot.
 * The first request is 1. Use e850_run_preview with count >= E850_PIPE_DEPTH.
 * The ISP still has only one outstanding M2M job. */
unsigned e850_preview_depth(void);
int e850_new_preview_ring(struct e850_session **session, struct e850_trial **trial,
                          const struct e850_pair pairs[3 * E850_PIPE_DEPTH],
                          uint32_t request, const struct e850_color *color);
void e850_free_preview(struct e850_session *session);
int e850_begin(struct e850_session *s, struct e850_trial *t, uint32_t request);
/* Caller enforces temperature, driver health and monotonic deadline on
 * every call. Only -EAGAIN means wait. Never poll after a fatal error. */
int e850_advance(struct e850_session *s, struct e850_trial *t);
/* Call on all exits after begin, including errors. Close devices before
 * releasing mappings. Check sensor_stop_error and streams.stop_error. */
int e850_end(struct e850_session *s);

/* One experimental request on a fresh configured session. check() must
 * monitor the kernel log and all protected zones and return the maximum
 * millidegrees C or a negative error. deadline_ns is absolute CLOCK_MONOTONIC.
 * The caller owns the private directory, device fds and DMA-BUF mappings
 * until return. Close devices before releasing buffers even on failure. */
struct e850_observation {
    int peak_mc, capture_error, stop_error, save_error;
    uint32_t request, frame;
    unsigned y_min, y_max, y_mean, u_mean, v_mean;
};
int e850_collect_one(struct e850_session *s, struct e850_trial *t,
                     uint32_t request, uint64_t deadline_ns,
                     int (*check)(void *), void *ctx, int dirfd,
                     struct e850_observation *result);

/* A single stream with one or E850_PIPE_DEPTH requests in flight. Both planes are
 * borrowed for the duration of publish() only. Copy the newest NV12 into
 * an independent display buffer. Return 1 for orderly close or <0 on error.
 * The optional BA81 pointer is for paired diagnostics after I0S DQBUF. */
typedef int (*e850_publish)(void *ctx, uint32_t request, uint32_t frame,
                            const uint8_t *nv12, const uint8_t *ba81);
int e850_run_preview(struct e850_session *s, struct e850_trial *t,
                     const struct e850_color *color, uint32_t count, uint64_t deadline_ns,
                     int (*check)(void *), e850_publish publish, void *ctx,
                     int paired, struct e850_observation *result);
#endif
