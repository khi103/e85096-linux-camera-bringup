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
 * paired OUTPUT queue index, not the index of this CAPTURE buffer. */
struct e850_capture {
    const void *meta;
    size_t meta_size;
    const uint8_t *image;
    size_t used;
    uint32_t format, stride, leader_index, flags;
};

/* The caller owns the negotiated queues, control template and buffer lifetime.
 * A fresh 31S shot is required per request. No addresses enter public logs. */
int e850_31s(void *shot, size_t size, uint32_t request, uint32_t leader_format);
int e850_i0s(void *shot, size_t size, const struct e850_capture *p31,
             uint32_t request, uint32_t leader_flags);
int e850_m0p(const void *shot, size_t size, const struct e850_capture *out,
             uint32_t request, uint32_t frame, uint32_t leader_flags,
             const uint8_t **nv12);

#endif
