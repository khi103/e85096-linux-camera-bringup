/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef E850_ISP_FRAME_H
#define E850_ISP_FRAME_H

#include <stddef.h>
#include <stdint.h>

enum {
    E850_WIDTH = 640, E850_HEIGHT = 480,
    E850_BA81 = E850_WIDTH * E850_HEIGHT,
    E850_NV12 = E850_BA81 * 3 / 2,
    E850_META = 50 * 1024
};

/* Configure only these three negotiated queue roles after S_INPUT. The
 * caller must identify the device and handle cleanup on any failure. */
enum e850_role { E850_31P = 22, E850_I0S = 30, E850_M0P = 70 };
int e850_set_format(int fd, enum e850_role role);
/* One CPU access boundary. Never treat a failed DMA sync as DQBUF readiness. */
int e850_dma_sync(int fd, uint64_t flags);

/* N23 front preview. 31S and M0S use OTF, not additional DMA queues.
 * One zero-initialized state per set of configured, allocated, open fds.
 * Keep the fds valid through stop. Sensor control and QBUF are separate.
 * Stop the sensor and drain the outstanding work before normal teardown.
 * Any nonzero stop_error leaves ownership unresolved until device close. */
enum e850_queue_id { E850_Q_M0P, E850_Q_I0S, E850_Q_31P, E850_Q_VC0,
                     E850_Q_SS1, E850_Q_COUNT };
struct e850_streams {
    int fd[E850_Q_COUNT];
    int stop_error[E850_Q_COUNT];
    unsigned active, attempted, stopped;
};
int e850_start_queues(struct e850_streams *q, int ss1, int vc0, int p31,
                      int i0s, int m0p);
int e850_stop_queues(struct e850_streams *q);

/* Feed the result of DQBUF together with the original mapped CAPTURE pair.
 * The capture index and the paired leader index need not be identical.
 * Keep capture metadata in a CPU READ interval through its last consumer
 * (submit for 31P, finish for M0P). The slot manages its own shot sync. */
struct v4l2_buffer;
struct e850_pair {
    int image_fd, meta_fd;
    const uint8_t *image;
    const void *meta;
    size_t image_capacity, meta_capacity;
};

/* One descriptor per dequeued capture buffer. leader_index is the actual
 * paired OUTPUT queue index, not the index of this CAPTURE buffer.
 * used is the negotiated image extent within the mapping. This driver
 * does not fill CAPTURE bytesused. Keep the two measurements separate. */
struct e850_capture {
    const void *meta;
    size_t meta_size;
    const uint8_t *image;
    size_t used;
    uint32_t format, stride, leader_index, flags;
    uint32_t bytesused;
};
int e850_capture_info(enum e850_role role, const struct v4l2_buffer *buffer,
                      const struct e850_pair *pairs, unsigned count,
                      struct e850_capture *capture);

/* The caller owns the negotiated queues, control template and buffer lifetime.
 * SS1 passes its fresh shot to the OTF 31S child for each request. */
/* Row-major RGB matrix in millionths. Gains are R, G-even, G-odd, B. */
struct e850_color {
    int32_t matrix[9];
    float gains[4];
};

/* Caller supplies the negotiated, nonzero VGA FPS range. The sensor owns
 * exposure. Manual sensor requests and WDR return -EOPNOTSUPP. */
int e850_31s(void *shot, size_t size, uint32_t request, uint32_t leader_format);
int e850_validate_31s(const void *shot, size_t size, uint32_t request);
/* Optional manual color after 31S preparation. Does not supply a setfile. */
int e850_set_color(void *shot, size_t size, const struct e850_color *color);
/* Optional common R/G/B curve, 32 normalized (input, output) pairs.
 * Only frame metadata. Never substitute this for a 3AA/ISP setfile. */
struct e850_tonemap { float xy[64]; };
/* One explicit manual-color, sensor-auto VGA request. Caller holds a CPU
 * write interval for this fresh shot. These controls are not calibration. */
int e850_preview_shot(void *shot, size_t size, uint32_t request,
                       const struct e850_color *color, const struct e850_tonemap *curve);
int e850_set_tonemap(void *shot, size_t size, uint32_t request,
                     const struct e850_tonemap *curve);
int e850_check_tonemap(const void *shot, size_t size, uint32_t request,
                       uint32_t frame, const struct e850_tonemap *curve);
/* Compare the returned dynamic metadata against the original request.
 * A mismatch is evidence to inspect, not proof of a hardware fault. */
int e850_check_color(const void *shot, size_t size, uint32_t request,
                     uint32_t frame, const struct e850_color *expected);
int e850_i0s(void *shot, size_t size, const struct e850_capture *p31,
             uint32_t request, uint32_t leader_flags);
int e850_m0p(const void *shot, size_t size, const struct e850_capture *out,
             uint32_t request, uint32_t frame, uint32_t leader_flags,
             const uint8_t **nv12);

/* One slot per fixed pair of 31P image and SS1 shot DMA-BUFs. Initialize
 * the array once, with zero request/frame/returned, after negotiating I0S queues.
 * Both mappings stay owned by the slot until e850_finish_isp succeeds.
 * On a fatal error, stop the queues before releasing any mapping. */
struct e850_isp_slot {
    int image_fd, shot_fd;
    const uint8_t *image;
    void *shot;
    size_t shot_size;
    uint32_t request, frame, returned;
};

int e850_submit_isp(int fd, struct e850_isp_slot *slots, unsigned count,
                    unsigned index, const struct e850_capture *p31,
                    uint32_t request, uint32_t leader_flags);
/* Nonblocking I0S. Keep M0P dequeued while waiting for the matching I0S
 * leader. Only -EAGAIN means wait for readiness within the caller's deadline. */
int e850_finish_isp(int fd, struct e850_isp_slot *slots, unsigned count,
                    const struct e850_capture *out, const uint8_t **nv12);

#endif
