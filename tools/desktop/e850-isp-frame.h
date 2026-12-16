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

/* The caller owns the negotiated queues, control template and buffer lifetime.
 * SS1 passes its fresh shot to the OTF 31S child for each request. */
int e850_31s(void *shot, size_t size, uint32_t request, uint32_t leader_format);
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
