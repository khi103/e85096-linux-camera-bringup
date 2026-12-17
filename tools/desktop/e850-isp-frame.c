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
#include <linux/dma-buf.h>
#include <linux/videodev2.h>
#define EXYNOS_CAMERA_CONFIG_H__
#include "fimc-is-metadata_exynos3830.h"

typedef struct camera2_shot_ext Shot;
typedef struct camera2_stream Stream;
enum { V31S = 20 };
_Static_assert(SHOT_MAGIC_NUMBER == 0x92345678, "PABLO shot version");
_Static_assert(sizeof(Shot) == 51160 && sizeof(Stream) == 84, "PABLO sizes");
_Static_assert(offsetof(Shot, node_group) == 88 && offsetof(Shot, shot) == 2872,
               "PABLO groups");
_Static_assert(offsetof(Shot, shot.magicNumber) == 51152, "PABLO magic offset");
_Static_assert(offsetof(Shot, shot.ctl.aa.aeMode) == 2996 &&
               offsetof(Shot, shot.ctl.aa.mode) == 3096 &&
               offsetof(Shot, shot.ctl.aa.aeTargetFpsRange) == 3020 &&
               offsetof(Shot, shot.uctl.isModeUd.wdr_mode) == 25576 &&
               AA_AEMODE_OFF == 1 && AA_CONTROL_OFF == 1 &&
               CAMERA_WDR_ON == 2 && CAMERA_WDR_AUTO == 3 &&
               CAMERA_WDR_AUTO_LIKE == 4, "PABLO sensor control");
_Static_assert(offsetof(Shot, shot.ctl.color.transform) == 2876 &&
               offsetof(Shot, shot.ctl.color.gains) == 2948 &&
               offsetof(Shot, shot.dm.color.transform) == 12996 &&
               offsetof(Shot, shot.dm.color.gains) == 13068 &&
               offsetof(Shot, shot.dm.aa.awbMode) == 13192, "PABLO color");
_Static_assert(offsetof(Shot, shot.ctl.request.frameCount) == 3588 &&
               offsetof(Shot, shot.dm.request.frameCount) == 14136, "PABLO counters");
_Static_assert(TONEMAP_MODE_CONTRAST_CURVE == 1 && TONEMAP_MODE_FAST == 2 &&
               sizeof(struct e850_tonemap) == 256 &&
               offsetof(Shot, shot.ctl.tonemap.curveBlue) == 3980 &&
               offsetof(Shot, shot.ctl.tonemap.curveGreen) == 4236 &&
               offsetof(Shot, shot.ctl.tonemap.curveRed) == 4492 &&
               offsetof(Shot, shot.ctl.tonemap.mode) == 4752 &&
               offsetof(Shot, shot.dm.tonemap.curveBlue) == 22376 &&
               offsetof(Shot, shot.dm.tonemap.curveGreen) == 22632 &&
               offsetof(Shot, shot.dm.tonemap.curveRed) == 22888 &&
               offsetof(Shot, shot.dm.tonemap.mode) == 23148, "PABLO tone curve");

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

int e850_dma_sync(int fd, uint64_t flags)
{
    struct dma_buf_sync sync = {.flags = flags};
    if (ioctl(fd, DMA_BUF_IOCTL_SYNC, &sync) == 0)
        return 0;
    /* Only this interruptible sync may restart once. No camera operation
     * may be replayed or mistaken for a nonblocking DQBUF. */
    if (errno != EAGAIN && errno != EINTR)
        return -errno;
    if (ioctl(fd, DMA_BUF_IOCTL_SYNC, &sync) == 0)
        return 0;
    return errno == EAGAIN ? -EBUSY : -errno;
}

int e850_set_format(int fd, enum e850_role role)
{
    if (fd < 0 || (role != E850_31P && role != E850_I0S && role != E850_M0P))
        return -EINVAL;
    const bool yuv = role == E850_M0P;
    const uint32_t fmt = yuv ? V4L2_PIX_FMT_NV12 : V4L2_PIX_FMT_SBGGR8;
    const uint32_t type = role == E850_I0S ? V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE
                                           : V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
    struct v4l2_format f = {.type = type};
    struct v4l2_pix_format_mplane *p = &f.fmt.pix_mp;
    p->width = E850_WIDTH;
    p->height = E850_HEIGHT;
    p->field = V4L2_FIELD_NONE;
    p->pixelformat = fmt;
    p->num_planes = 2; /* Single image plane plus PABLO metadata. */
    p->plane_fmt[0].bytesperline = E850_WIDTH;
    p->plane_fmt[0].sizeimage = yuv ? E850_NV12 : E850_BA81;
    p->plane_fmt[1].sizeimage = E850_META;
    if (yuv) {
        /* MCSC maps DEFAULT to narrow. Match e850-preview.py --range full. */
        p->colorspace = V4L2_COLORSPACE_SMPTE170M;
        p->ycbcr_enc = V4L2_YCBCR_ENC_601;
        p->quantization = V4L2_QUANTIZATION_FULL_RANGE;
    }
    if (ioctl(fd, VIDIOC_S_FMT, &f) < 0)
        return -errno;
    if (f.type != type || p->width != E850_WIDTH || p->height != E850_HEIGHT ||
        p->pixelformat != fmt || p->num_planes != 2 || p->field != V4L2_FIELD_NONE ||
        p->plane_fmt[0].bytesperline != E850_WIDTH ||
        p->plane_fmt[0].sizeimage != (yuv ? E850_NV12 : E850_BA81) ||
        p->plane_fmt[1].sizeimage != E850_META ||
        (yuv && (p->quantization != V4L2_QUANTIZATION_FULL_RANGE ||
                 p->colorspace != V4L2_COLORSPACE_SMPTE170M ||
                 p->ycbcr_enc != V4L2_YCBCR_ENC_601)))
        return -EPROTO;
    return 0;
}

int e850_capture_info(enum e850_role role, const struct v4l2_buffer *b,
                      const struct e850_pair *pairs, unsigned count,
                      struct e850_capture *capture)
{
    if (!capture)
        return -EINVAL;
    *capture = (struct e850_capture){0};
    if (!b || !pairs || count > VIDEO_MAX_FRAME || b->index >= count ||
        (role != E850_31P && role != E850_M0P) ||
        b->type != V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE ||
        b->memory != V4L2_MEMORY_DMABUF || b->length != 2 || !b->m.planes)
        return -EINVAL;
    if (b->flags & V4L2_BUF_FLAG_ERROR)
        return -EIO;
    const struct e850_pair *pair = &pairs[b->index];
    const struct v4l2_plane *p = b->m.planes;
    const uint32_t bytes = role == E850_31P ? E850_BA81 : E850_NV12;
    if (!pair->image || pair->image_capacity < bytes ||
        !plane(pair->meta, pair->meta_capacity) || pair->image_fd < 0 ||
        pair->meta_fd < 0 || pair->image_fd == pair->meta_fd ||
        p[0].m.fd != pair->image_fd || p[1].m.fd != pair->meta_fd ||
        p[0].length != bytes || p[1].length != E850_META ||
        p[0].data_offset || p[1].data_offset ||
        (p[0].bytesused && p[0].bytesused != bytes) ||
        (p[1].bytesused && (p[1].bytesused < sizeof(Stream) ||
                            p[1].bytesused > E850_META)))
        return -EPROTO;
    const Stream *m = pair->meta;
    if (m->fvalid != 1 || !m->fcount || !m->rcount ||
        memcmp(m->output_crop_region, vga, sizeof(vga)))
        return -EBADMSG;
    *capture = (struct e850_capture) {
        .meta = m, .meta_size = E850_META, .image = pair->image, .used = bytes,
        .format = role == E850_31P ? V4L2_PIX_FMT_SBGGR8 : V4L2_PIX_FMT_NV12,
        .stride = E850_WIDTH, .leader_index = m->findex,
        .flags = b->flags, .bytesused = p[0].bytesused
    };
    return 0;
}

static int stream_queue(int fd, enum e850_queue_id id, unsigned long op)
{
    enum v4l2_buf_type type = id == E850_Q_SS1 || id == E850_Q_I0S
        ? V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE : V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
    return ioctl(fd, op, &type) < 0 ? -errno : 0;
}

int e850_stop_queues(struct e850_streams *q)
{
    if (!q || !q->attempted)
        return -EINVAL;
    int first = 0;
    for (int i = E850_Q_COUNT - 1; i >= 0; --i) {
        unsigned bit = 1u << i;
        if (!(q->active & bit))
            continue;
        /* Preserve every failure. Never retry a transition on an unknown fd. */
        if (!q->stopped)
            q->stop_error[i] = stream_queue(q->fd[i], i, VIDIOC_STREAMOFF);
        if (!q->stop_error[i])
            q->active &= ~bit;
        else if (!first)
            first = q->stop_error[i];
    }
    q->stopped = 1;
    return first;
}

int e850_start_queues(struct e850_streams *q, int ss1, int vc0, int p31,
                      int i0s, int m0p)
{
    const int fds[E850_Q_COUNT] = {m0p, i0s, p31, vc0, ss1};
    if (!q)
        return -EINVAL;
    if (q->attempted || q->active || q->stopped)
        return -EBUSY;
    for (int i = 0; i < E850_Q_COUNT; ++i) {
        if (fds[i] < 0)
            return -EBADF;
        for (int j = 0; j < i; ++j)
            if (fds[i] == fds[j])
                return -EINVAL;
    }
    memcpy(q->fd, fds, sizeof(fds));
    q->attempted = 1;
    for (int i = 0; i < E850_Q_COUNT; ++i) {
        int rc = stream_queue(q->fd[i], i, VIDIOC_STREAMON);
        if (rc) {
            /* Report the original failure even when rollback also fails. */
            e850_stop_queues(q);
            return rc;
        }
        q->active |= 1u << i;
    }
    return 0;
}

/* Match Samsung copy_sensor_ctl(). OFF selects a manual sensor request,
 * even with zero exposureTime. This OV5647 profile has no host AE setters
 * or multiple-exposure mode. Do not silently rewrite the caller's shot. */
static bool unsupported_sensor_request(const Shot *s)
{
    const struct camera2_aa_ctl *aa = &s->shot.ctl.aa;
    const unsigned wdr = s->shot.uctl.isModeUd.wdr_mode;
    return aa->aeMode == AA_AEMODE_OFF || aa->mode == AA_CONTROL_OFF ||
           wdr == CAMERA_WDR_ON || wdr == CAMERA_WDR_AUTO ||
           wdr == CAMERA_WDR_AUTO_LIKE;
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
    /* is_hw_3aa_shot derives microseconds by dividing by the minimum. */
    const uint32_t *fps = s->shot.ctl.aa.aeTargetFpsRange;
    if (!fps[0] || fps[0] > fps[1] || fps[1] > 60)
        return -ERANGE;
    if (unsupported_sensor_request(s))
        return -EOPNOTSUPP;
    s->shot.magicNumber = SHOT_MAGIC_NUMBER;
    s->shot.ctl.request.frameCount = request;
    memcpy(s->shot.ctl.scaler.cropRegion, vga, sizeof(vga));
    s->fd_bypass = 1;
    s->shot.uctl.scalerUd.mcsc_sub_blk_port[INTERFACE_TYPE_DS] = MCSC_PORT_NONE;
    s->shot.uctl.scalerUd.mcsc_sub_blk_port[INTERFACE_TYPE_YSUM] = MCSC_PORT_NONE;
    group(s, V31S, leader_format, E850_31P, V4L2_PIX_FMT_SBGGR8);
    return 0;
}

int e850_validate_31s(const void *shot, size_t size, uint32_t request)
{
    if (!plane(shot, size) || !request)
        return -EINVAL;
    const Shot *s = shot;
    const struct camera2_node *l = &s->node_group.leader;
    const struct camera2_node *p = &s->node_group.capture[0];
    const uint32_t *fps = s->shot.ctl.aa.aeTargetFpsRange;
    if (s->invalid || s->setfile || s->shot.magicNumber != SHOT_MAGIC_NUMBER ||
        s->shot.ctl.request.frameCount != request || s->shot.dm.request.frameCount ||
        !fps[0] || fps[0] > fps[1] || fps[1] > 60 ||
        l->vid != V31S || l->request != 1 || l->pixelformat != V4L2_PIX_FMT_SBGGR12 ||
        p->vid != E850_31P || p->request != 1 || p->pixelformat != V4L2_PIX_FMT_SBGGR8 ||
        memcmp(l->input.cropRegion, vga, sizeof(vga)) ||
        memcmp(l->output.cropRegion, vga, sizeof(vga)) ||
        memcmp(p->input.cropRegion, vga, sizeof(vga)) ||
        memcmp(p->output.cropRegion, vga, sizeof(vga)))
        return -EPROTO;
    for (size_t i = 1; i < sizeof(s->node_group.capture) / sizeof(*p); ++i)
        if (p[i].request || p[i].vid)
            return -EPROTO;
    return unsupported_sensor_request(s) ? -EOPNOTSUPP : 0;
}

int e850_set_color(void *shot, size_t size, const struct e850_color *color)
{
    if (!plane(shot, size) || !color)
        return -EINVAL;
    Shot *s = shot;
    if (s->invalid || s->shot.magicNumber != SHOT_MAGIC_NUMBER ||
        !s->shot.ctl.request.frameCount || s->shot.dm.request.frameCount ||
        s->node_group.leader.vid != V31S)
        return -EPROTO;
    /* Bounds of this reference profile, not generic DDK limits. */
    for (int i = 0; i < 4; i++)
        if (!(color->gains[i] >= 1.0f && color->gains[i] <= 2.0f))
            return -ERANGE;
    for (int row = 0; row < 3; row++) {
        int64_t sum = 0;
        for (int col = 0; col < 3; col++) {
            int32_t v = color->matrix[row * 3 + col];
            if (v < -1500000 || v > 2500000)
                return -ERANGE;
            sum += v;
        }
        if (sum < 999988 || sum > 1000012)
            return -ERANGE;
    }
    struct camera2_colorcorrection_ctl *c = &s->shot.ctl.color;
    c->mode = COLORCORRECTION_MODE_TRANSFORM_MATRIX;
    for (int i = 0; i < 9; i++) {
        c->transform[i].num = color->matrix[i];
        c->transform[i].den = 1000000;
    }
    memcpy(c->gains, color->gains, sizeof(c->gains));
    s->shot.ctl.aa.awbLock = AA_AWB_LOCK_OFF;
    s->shot.ctl.aa.awbMode = AA_AWBMODE_OFF;
    return 0;
}

int e850_setfile_preview_shot(void *shot, size_t size, uint32_t request,
                              const struct e850_color *color)
{
    if (!plane(shot, size) || !request || !color)
        return -EINVAL;
    /* N23 ExynosCameraMetadataConverter, adapted for DT mode 0, fixed
     * focus and no flash. OV5647 keeps its own AEC/AGC, no manual writes. */
    memset(shot, 0, E850_META);
    Shot *s = shot;
    struct camera2_aa_ctl *aa = &s->shot.ctl.aa;
    aa->captureIntent = AA_CAPTURE_INTENT_PREVIEW;
    aa->mode = AA_CONTROL_AUTO;
    aa->sceneMode = AA_SCENE_MODE_DISABLED;
    aa->effectMode = AA_EFFECT_OFF;
    aa->aeMode = AA_AEMODE_CENTER;
    aa->aeLock = AA_AE_LOCK_OFF;
    aa->aeRegions[4] = 1000;
    aa->aeAntibandingMode = AA_AE_ANTIBANDING_AUTO;
    /* Match the ISP-only VGA mode (HTS 1852, VTS 1050). The sensor-only
     * RAW application uses its own controls and the original VTS 504. */
    aa->aeTargetFpsRange[0] = aa->aeTargetFpsRange[1] = 30;
    aa->afMode = AA_AFMODE_OFF;
    aa->afTrigger = AA_AF_TRIGGER_IDLE;
    aa->vendor_isoMode = AA_ISOMODE_AUTO;
    aa->vendor_aeflashMode = AA_FLASHMODE_OFF;
    s->shot.ctl.request.metadataMode = METADATA_MODE_FULL;
    s->shot.ctl.sensor.frameDuration = 1000000000u / 30;
    s->shot.ctl.flash.flashMode = CAM2_FLASH_MODE_OFF;
    s->shot.uctl.flashMode = CAMERA_FLASH_MODE_OFF;
    s->shot.uctl.isModeUd.wdr_mode = CAMERA_WDR_OFF;
    s->shot.ctl.noise.mode = s->shot.ctl.edge.mode = PROCESSING_MODE_FAST;
    s->shot.ctl.noise.strength = s->shot.ctl.edge.strength = 5;
    s->shot.ctl.color.vendor_saturation = 3;
    int rc = e850_31s(s, size, request, V4L2_PIX_FMT_SBGGR12);
    if (!rc)
        rc = e850_set_color(s, size, color);
    /* N23 manual curves replace the setfile grid and violate the SIRC
     * endpoint condition at 31/32. Let the DDK select its tuned grid. */
    s->shot.ctl.tonemap.mode = TONEMAP_MODE_FAST;
    return rc ? rc : e850_validate_31s(s, size, request);
}

static int check_reference_curve(const struct e850_tonemap *curve)
{
    if (!curve)
        return -EINVAL;
    const float *xy = curve->xy;
    if (xy[0] != 0 || xy[1] != 0 || xy[62] != 1 || xy[63] != 1)
        return -ERANGE;
    for (unsigned i = 2; i < 64; i += 2)
        if (!(xy[i] > xy[i - 2] && xy[i + 1] >= xy[i - 1]))
            return -ERANGE;
    return 0;
}

int e850_set_tonemap(void *shot, size_t size, uint32_t request,
                     const struct e850_tonemap *curve)
{
    int rc = e850_validate_31s(shot, size, request);
    if (rc)
        return rc;
    rc = check_reference_curve(curve);
    if (rc)
        return rc;
    Shot *s = shot;
    struct camera2_tonemap_ctl *t = &s->shot.ctl.tonemap;
    memcpy(t->curveBlue, curve->xy, sizeof(curve->xy));
    memcpy(t->curveGreen, curve->xy, sizeof(curve->xy));
    memcpy(t->curveRed, curve->xy, sizeof(curve->xy));
    t->mode = TONEMAP_MODE_CONTRAST_CURVE;
    return 0;
}

int e850_check_tonemap(const void *shot, size_t size, uint32_t request,
                       uint32_t frame, const struct e850_tonemap *curve)
{
    if (!plane(shot, size) || !request || !frame)
        return -EINVAL;
    int rc = check_reference_curve(curve);
    if (rc)
        return rc;
    const Shot *s = shot;
    if (s->invalid || s->shot.magicNumber != SHOT_MAGIC_NUMBER ||
        s->shot.ctl.request.frameCount != request ||
        s->shot.dm.request.frameCount != frame)
        return -EBADMSG;
    const struct camera2_tonemap_dm *t = &s->shot.dm.tonemap;
    if (t->mode != TONEMAP_MODE_CONTRAST_CURVE)
        return -ENODATA;
    if (memcmp(t->curveRed, curve->xy, sizeof(curve->xy)) ||
        memcmp(t->curveGreen, curve->xy, sizeof(curve->xy)) ||
        memcmp(t->curveBlue, curve->xy, sizeof(curve->xy)))
        return -ERANGE;
    return 0;
}

int e850_check_color(const void *shot, size_t size, uint32_t request,
                     uint32_t frame, const struct e850_color *expected)
{
    if (!plane(shot, size) || !expected || !frame || !request)
        return -EINVAL;
    const Shot *s = shot;
    if (s->invalid || s->shot.magicNumber != SHOT_MAGIC_NUMBER ||
        s->shot.ctl.request.frameCount != request ||
        s->shot.dm.request.frameCount != frame)
        return -EBADMSG;
    const struct camera2_colorcorrection_dm *c = &s->shot.dm.color;
    if (s->shot.dm.aa.awbMode != AA_AWBMODE_OFF ||
        c->mode != COLORCORRECTION_MODE_TRANSFORM_MATRIX)
        return -ENODATA;
    for (int i = 0; i < 9; i++) {
        const struct rational r = c->transform[i];
        if (!r.den)
            return -ENODATA;
        if ((int64_t)r.num * 1000000 != (int64_t)expected->matrix[i] * r.den)
            return -ERANGE;
    }
    return memcmp(c->gains, expected->gains, sizeof(c->gains)) ? -ERANGE : 0;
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
                       leader_flags, V31S, E850_31P, V4L2_PIX_FMT_SBGGR8, E850_BA81);
    if (rc)
        return rc;
    /* Reuse returned 3AA controls and dynamic metadata with the same 31P
     * image as I0S input. The SS1 queue must not reclaim this shot yet. */
    group(s, E850_I0S, V4L2_PIX_FMT_SBGGR8, E850_M0P, V4L2_PIX_FMT_NV12);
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
    int rc = e850_dma_sync(slot->shot_fd, DMA_BUF_SYNC_RW | DMA_BUF_SYNC_START);
    if (rc)
        return rc;
    rc = e850_i0s(slot->shot, slot->shot_size, p31, request, leader_flags);
    uint32_t frame = rc ? 0 : ((Shot *)slot->shot)->shot.dm.request.frameCount;
    int end = e850_dma_sync(slot->shot_fd, DMA_BUF_SYNC_RW | DMA_BUF_SYNC_END);
    if (rc || end)
        return rc ? rc : end;
    struct v4l2_plane planes[2] = {
        {.m.fd = slot->image_fd, .length = E850_BA81, .bytesused = E850_BA81},
        {.m.fd = slot->shot_fd, .length = E850_META, .bytesused = E850_META}
    };
    struct v4l2_buffer buf = i0s_buffer(planes);
    buf.index = index;
    slot->request = request;
    slot->frame = frame;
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
    int rc = completed(shot, out, request, frame, leader_flags, E850_I0S, E850_M0P,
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
        if (buf.index >= count || buf.length != 2 ||
            buf.type != V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE ||
            buf.memory != V4L2_MEMORY_DMABUF ||
            planes[0].length != E850_BA81 || planes[1].length != E850_META ||
            planes[0].data_offset || planes[1].data_offset ||
            planes[0].bytesused != E850_BA81 || planes[1].bytesused != E850_META)
            return -EPROTO;
        struct e850_isp_slot *p = &slots[buf.index];
        if (!p->request || !p->frame || p->returned ||
            planes[0].m.fd != p->image_fd || planes[1].m.fd != p->shot_fd)
            return -EPROTO;
        p->returned = 1;
    }
    int rc = e850_dma_sync(slot->shot_fd, DMA_BUF_SYNC_READ | DMA_BUF_SYNC_START);
    if (rc)
        return rc;
    rc = e850_m0p(slot->shot, slot->shot_size, out, slot->request,
                  slot->frame, 0, nv12);
    int end = e850_dma_sync(slot->shot_fd, DMA_BUF_SYNC_READ | DMA_BUF_SYNC_END);
    if (rc || end)
        *nv12 = NULL;
    else
        slot->request = slot->frame = slot->returned = 0;
    return rc ? rc : end;
}
