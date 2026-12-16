/* SPDX-License-Identifier: GPL-2.0-only */
/* OV5647 front OTF -> 31P -> I0S -> M0P. Frame metadata only.
 * No device open, firmware request, sensor controls or stream transitions.
 * Build against the pinned Samsung N23 ABI, without Android HAL includes.
 */
#include "e850-isp-frame.h"
#include <errno.h>
#include <stdbool.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <linux/videodev2.h>
#define EXYNOS_CAMERA_CONFIG_H__
#include "fimc-is-metadata_exynos3830.h"

typedef struct camera2_shot_ext Shot;
typedef struct camera2_stream Stream;
enum { V31S = 20, V31P = 22, I0S = 30, M0P = 70 };
_Static_assert(SHOT_MAGIC_NUMBER == 0x92345678, "PABLO shot version");
_Static_assert(sizeof(Shot) == 51160 && sizeof(Stream) == 84, "PABLO sizes");
_Static_assert(offsetof(Shot, node_group) == 88 && offsetof(Shot, shot) == 2872,
               "PABLO groups");
_Static_assert(offsetof(Shot, shot.magicNumber) == 51152, "PABLO magic offset");
_Static_assert(offsetof(Shot, shot.ctl.request.frameCount) == 3588 &&
               offsetof(Shot, shot.dm.request.frameCount) == 14136, "PABLO counters");

static const uint32_t vga[] = {0, 0, E850_WIDTH, E850_HEIGHT};

static void node(struct camera2_node *n, uint32_t vid, uint32_t format)
{
    n->vid = vid;
    n->request = 1;
    n->pixelformat = format;
    memcpy(n->input.cropRegion, vga, sizeof(vga));
    memcpy(n->output.cropRegion, vga, sizeof(vga));
}

static void group(Shot *s, uint32_t leader, uint32_t fmt,
                  uint32_t capture, uint32_t pix)
{
    memset(&s->node_group, 0, sizeof(s->node_group));
    node(&s->node_group.leader, leader, fmt);
    node(&s->node_group.capture[0], capture, pix);
}

static bool plane(const void *p, size_t size)
{
    return p && size >= E850_META && (uintptr_t)p % _Alignof(Shot) == 0;
}

int e850_31s(void *shot, size_t size, uint32_t request, uint32_t leader_format)
{
    if (!plane(shot, size) || !request ||
        (leader_format != V4L2_PIX_FMT_SBGGR12 &&
         leader_format != V4L2_PIX_FMT_SBGGR16))
        return -EINVAL;
    Shot *s = shot;
    /* The caller supplies sensor controls and the selected setfile scenario.
     * Never assume a zero-filled control block is calibrated for this lens. */
    if (s->invalid || s->shot.dm.request.frameCount ||
        (s->shot.magicNumber && s->shot.magicNumber != SHOT_MAGIC_NUMBER))
        return -EPROTO;
    s->shot.magicNumber = SHOT_MAGIC_NUMBER;
    s->shot.ctl.request.frameCount = request;
    memcpy(s->shot.ctl.scaler.cropRegion, vga, sizeof(vga));
    s->fd_bypass = 1;
    s->shot.uctl.scalerUd.mcsc_sub_blk_port[INTERFACE_TYPE_DS] = MCSC_PORT_NONE;
    s->shot.uctl.scalerUd.mcsc_sub_blk_port[INTERFACE_TYPE_YSUM] = MCSC_PORT_NONE;
    group(s, V31S, leader_format, V31P, V4L2_PIX_FMT_SBGGR8);
    return 0;
}

static int completed(const Shot *s, const struct e850_capture *b,
                     uint32_t request, uint32_t frame, uint32_t flags,
                     uint32_t leader, uint32_t capture, uint32_t fmt, size_t bytes)
{
    if (!request || !frame || !b || !b->image || !plane(b->meta, b->meta_size) ||
        b->format != fmt || b->stride != E850_WIDTH || b->used != bytes ||
        (b->bytesused && b->bytesused != bytes))
        return -EINVAL;
    if ((flags | b->flags) & V4L2_BUF_FLAG_ERROR || s->invalid)
        return -EIO;
    const struct camera2_node *n = &s->node_group.capture[0];
    if (s->shot.magicNumber != SHOT_MAGIC_NUMBER ||
        s->node_group.leader.vid != leader || n->vid != capture ||
        !n->request || n->pixelformat != fmt)
        return -EPROTO;
    const Stream *m = b->meta;
    if (m->fvalid != 1 || m->findex != b->leader_index ||
        m->rcount != request || s->shot.ctl.request.frameCount != request ||
        m->fcount != frame || s->shot.dm.request.frameCount != frame ||
        memcmp(m->output_crop_region, vga, sizeof(vga)))
        return -EBADMSG;
    return 0;
}

int e850_i0s(void *shot, size_t size, const struct e850_capture *p31,
             uint32_t request, uint32_t leader_flags)
{
    if (!plane(shot, size))
        return -EINVAL;
    Shot *s = shot;
    int rc = completed(s, p31, request, s->shot.dm.request.frameCount,
                       leader_flags, V31S, V31P, V4L2_PIX_FMT_SBGGR8, E850_BA81);
    if (rc)
        return rc;
    /* Reuse returned 3AA controls and dynamic metadata with the same 31P
     * image as I0S input. The SS1 queue must not reclaim this shot yet. */
    group(s, I0S, V4L2_PIX_FMT_SBGGR8, M0P, V4L2_PIX_FMT_NV12);
    return 0;
}

static struct v4l2_buffer i0s_buffer(struct v4l2_plane *planes)
{
    return (struct v4l2_buffer) {
        .type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE,
        .memory = V4L2_MEMORY_DMABUF,
        .length = 2,
        .m.planes = planes
    };
}

int e850_submit_isp(int fd, struct e850_isp_slot *slots, unsigned count,
                    unsigned index, const struct e850_capture *p31,
                    uint32_t request, uint32_t leader_flags)
{
    if (fd < 0 || !slots || !p31 || count > VIDEO_MAX_FRAME || index >= count)
        return -EINVAL;
    struct e850_isp_slot *slot = &slots[index];
    if (slot->request || slot->frame || slot->returned)
        return -EBUSY;
    if (slot->image != p31->image || slot->shot == p31->meta ||
        slot->image_fd < 0 || slot->shot_fd < 0 ||
        slot->image_fd == slot->shot_fd || slot->image_fd == fd || slot->shot_fd == fd)
        return -EINVAL;
    for (unsigned i = 0; i < count; ++i) {
        if (i == index)
            continue;
        const struct e850_isp_slot *p = &slots[i];
        if (p->image_fd == slot->image_fd || p->shot_fd == slot->shot_fd ||
            p->image_fd == slot->shot_fd || p->shot_fd == slot->image_fd ||
            p->image == slot->image || p->shot == slot->shot ||
            (request && p->request == request))
            return -EINVAL;
    }
    int rc = e850_i0s(slot->shot, slot->shot_size, p31, request, leader_flags);
    if (rc)
        return rc;
    struct v4l2_plane planes[2] = {
        {.m.fd = slot->image_fd, .length = E850_BA81, .bytesused = E850_BA81},
        {.m.fd = slot->shot_fd, .length = E850_META, .bytesused = E850_META}
    };
    struct v4l2_buffer buf = i0s_buffer(planes);
    buf.index = index;
    slot->request = request;
    slot->frame = ((Shot *)slot->shot)->shot.dm.request.frameCount;
    /* An ambiguous failure leaves ownership pinned until STREAMOFF. */
    if (ioctl(fd, VIDIOC_QBUF, &buf) < 0)
        return -errno;
    return 0;
}

int e850_m0p(const void *shot, size_t size, const struct e850_capture *out,
             uint32_t request, uint32_t frame, uint32_t leader_flags,
             const uint8_t **nv12)
{
    if (!nv12)
        return -EINVAL;
    *nv12 = NULL;
    if (!plane(shot, size))
        return -EINVAL;
    int rc = completed(shot, out, request, frame, leader_flags, I0S, M0P,
                       V4L2_PIX_FMT_NV12, E850_NV12);
    if (!rc)
        *nv12 = out->image; /* Borrowed until the caller requeues M0P. */
    return rc;
}

int e850_finish_isp(int fd, struct e850_isp_slot *slots, unsigned count,
                    const struct e850_capture *out, const uint8_t **nv12)
{
    if (!nv12)
        return -EINVAL;
    *nv12 = NULL;
    if (fd < 0 || !slots || !out || count > VIDEO_MAX_FRAME ||
        out->leader_index >= count)
        return -EINVAL;
    struct e850_isp_slot *slot = &slots[out->leader_index];
    if (!slot->request || !slot->frame)
        return -EPROTO;
    if (out->flags & V4L2_BUF_FLAG_ERROR)
        return -EIO;
    /* Different queues can complete in different orders. Each successful
     * dequeue consumes a distinct in-flight slot, so the loop is bounded. */
    while (!slot->returned) {
        struct v4l2_plane planes[2] = {0};
        struct v4l2_buffer buf = i0s_buffer(planes);
        if (ioctl(fd, VIDIOC_DQBUF, &buf) < 0)
            return -errno;
        if (buf.flags & V4L2_BUF_FLAG_ERROR)
            return -EIO;
        if (buf.index >= count || buf.length != 2)
            return -EPROTO;
        struct e850_isp_slot *p = &slots[buf.index];
        if (!p->request || !p->frame || p->returned ||
            planes[0].m.fd != p->image_fd || planes[1].m.fd != p->shot_fd)
            return -EPROTO;
        p->returned = 1;
    }
    int rc = e850_m0p(slot->shot, slot->shot_size, out, slot->request,
                      slot->frame, 0, nv12);
    if (!rc)
        slot->request = slot->frame = slot->returned = 0;
    return rc;
}
