/* SPDX-License-Identifier: GPL-2.0-only */
#include "e850-isp-session.h"
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#include <linux/dma-buf.h>
#include <linux/videodev2.h>

enum { EOS = 58, HAL = 902, SENSOR_SIZE = 69, SETFILE = 51, SENSOR_STREAM = 14 };
static const char *const paths[E850_NODES] = {
    "/dev/video102", "/dev/video214", "/dev/video120", "/dev/video122",
    "/dev/video130", "/dev/video170", "/dev/video160"
};
static const unsigned sizes[E850_NODES] = {
    [SS1] = E850_RAW10, [VC0] = E850_RAW10, [P31] = E850_BA81,
    [I0S] = E850_BA81, [M0P] = E850_NV12
};

static unsigned kind(unsigned id)
{
    return id == SS1 || id == I0S ? V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE
                                  : V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
}

static int control(int fd, unsigned id, int value)
{
    struct v4l2_control c = { .id = (V4L2_CTRL_CLASS_CAMERA | 0x1000) + id,
                              .value = value };
    return ioctl(fd, VIDIOC_S_CTRL, &c) < 0 ? -errno : 0;
}

static int configure_format(int fd, unsigned id)
{
    if (id == P31 || id == I0S || id == M0P)
        return e850_set_format(fd, id == P31 ? E850_31P :
                                   id == I0S ? E850_I0S : E850_M0P);
    struct v4l2_format f = {.type = kind(id)};
    struct v4l2_pix_format_mplane *p = &f.fmt.pix_mp;
    p->width = E850_WIDTH;
    p->height = E850_HEIGHT;
    p->pixelformat = V4L2_PIX_FMT_SBGGR10;
    p->field = V4L2_FIELD_NONE;
    p->num_planes = 2;
    p->plane_fmt[0].sizeimage = E850_RAW10;
    p->plane_fmt[1].sizeimage = E850_META;
    if (ioctl(fd, VIDIOC_S_FMT, &f) < 0)
        return -errno;
    if (f.type != kind(id) || p->width != E850_WIDTH || p->height != E850_HEIGHT ||
        p->pixelformat != V4L2_PIX_FMT_SBGGR10 || p->num_planes != 2 ||
        p->field != V4L2_FIELD_NONE ||
        p->plane_fmt[0].sizeimage != E850_RAW10 ||
        p->plane_fmt[1].sizeimage != E850_META)
        return -EPROTO;
    return 0;
}

/* 31P and I0S have separate done queues. Their vendor poll wrappers log
 * a successful nonzero poll mask as an error. QUERYBUF inspects vb2 state
 * without taking a buffer from either queue. */
static int query_slot(struct e850_session *s, unsigned id, unsigned index, int pending)
{
    struct v4l2_plane planes[VIDEO_MAX_PLANES] = {0};
    struct v4l2_buffer b = {
        .type = kind(id), .memory = V4L2_MEMORY_DMABUF, .index = index,
        .m.planes = planes, .length = VIDEO_MAX_PLANES
    };
    s->failed_node = id;
    s->failed_op = VIDIOC_QUERYBUF;
    if (ioctl(s->fd[id], VIDIOC_QUERYBUF, &b) < 0)
        return -errno;
    if (b.index != index || b.type != kind(id) || b.memory != V4L2_MEMORY_DMABUF ||
        b.length != 2 || planes[0].length != sizes[id] ||
        planes[1].length != E850_META || (b.flags & V4L2_BUF_FLAG_ERROR))
        return -EPROTO;
    if (!pending)
        return 0;
    switch (b.flags & (V4L2_BUF_FLAG_DONE | V4L2_BUF_FLAG_QUEUED)) {
    case V4L2_BUF_FLAG_DONE:
        return 0;
    case V4L2_BUF_FLAG_QUEUED:
        return -EAGAIN;
    default:
        return -EPROTO;
    }
}

static int configure_buffers(struct e850_session *s, unsigned id)
{
    int fd = s->fd[id];
    struct v4l2_requestbuffers r = {
        .type = kind(id), .memory = V4L2_MEMORY_DMABUF, .count = E850_SLOTS
    };
    s->failed_op = VIDIOC_REQBUFS;
    if (ioctl(fd, VIDIOC_REQBUFS, &r) < 0)
        return -errno;
    s->allocated |= 1u << id;
    if (r.count != E850_SLOTS || r.memory != V4L2_MEMORY_DMABUF || r.type != kind(id))
        return -EPROTO;
    for (unsigned i = 0; i < E850_SLOTS; ++i) {
        int rc = query_slot(s, id, i, 0);
        if (rc)
            return rc;
    }
    return 0;
}

int e850_configure(struct e850_session *s, const int fd[E850_NODES])
{
    if (!s || !fd)
        return -EINVAL;
    if (s->attempted || s->ended)
        return -EBUSY;
    s->attempted = 1;
    for (unsigned i = 0; i < E850_NODES; ++i) {
        s->failed_node = i;
        struct stat actual, expected;
        if (fstat(fd[i], &actual) || stat(paths[i], &expected))
            return -errno;
        if (!S_ISCHR(actual.st_mode) || !S_ISCHR(expected.st_mode) ||
            actual.st_rdev != expected.st_rdev)
            return -ENODEV;
        int flags = fcntl(fd[i], F_GETFL);
        if (flags < 0)
            return -errno;
        if ((flags & (O_ACCMODE | O_NONBLOCK)) != (O_RDWR | O_NONBLOCK))
            return -EINVAL;
        for (unsigned j = 0; j < i; ++j)
            if (fd[j] == fd[i])
                return -EINVAL;
        s->fd[i] = fd[i];
    }
    /* N23 SS1 leader, VC0 -> 31S (OTF), 31P -> I0S (M2M), I0S -> M0S
     * (OTF). Child capture nodes take the upstream leader index. */
    static const unsigned order[] = {SS1, VC0, P31, S31, I0S, M0P, M0S};
    static const unsigned upstream[] = {
        [SS1] = 2, [VC0] = 2, [S31] = 114, [P31] = 20,
        [I0S] = 22, [M0P] = 60, [M0S] = 30
    };
    for (unsigned i = 0; i < E850_NODES; ++i) {
        unsigned id = order[i];
        unsigned otf = id == S31 || id == P31 || id == M0S || id == M0P;
        unsigned input = (1u << 16) | (upstream[id] << 8) | (otf << 4) | (id == SS1);
        s->failed_node = id;
        s->failed_op = VIDIOC_S_INPUT;
        if (ioctl(fd[id], VIDIOC_S_INPUT, &input) < 0)
            return -errno;
        if (id == SS1) {
            /* IS_END_OF_STREAM finalizes opening the current group set. */
            s->failed_op = VIDIOC_S_CTRL;
            int rc = control(fd[id], EOS, 1);
            if (!rc)
                rc = control(fd[id], HAL, 1);
            if (!rc)
                rc = control(fd[id], SENSOR_SIZE, (E850_WIDTH << 16) | E850_HEIGHT);
            if (rc)
                return rc;
            /* The last group S_INPUT creates 3AA/ISP objects. Their sensor
             * callbacks read cfg->ex_mode, which SS1 S_FMT initializes
             * using SENSOR_SIZE. Do not defer it to the buffer loop. */
            s->failed_op = VIDIOC_S_FMT;
            rc = configure_format(fd[id], id);
            if (rc)
                return rc;
        }
    }
    s->failed_node = I0S;
    s->failed_op = VIDIOC_S_CTRL;
    int rc = control(fd[I0S], SETFILE, 0); /* N23 normal preview only */
    if (rc)
        return rc;
    for (unsigned i = 0; i < E850_NODES; ++i) {
        unsigned id = order[i];
        if (!sizes[id])
            continue;
        s->failed_node = id;
        if (id != SS1) {
            s->failed_op = VIDIOC_S_FMT;
            rc = configure_format(fd[id], id);
            if (rc)
                return rc;
        }
        rc = configure_buffers(s, id);
        if (rc)
            return rc;
    }
    s->failed_op = 0;
    s->failed_node = E850_NODES;
    s->configured = 1;
    return 0;
}

struct e850_ring {
    struct e850_trial trials[E850_PIPE_DEPTH];
    struct e850_isp_slot slots[E850_PIPE_DEPTH];
};

unsigned e850_preview_depth(void)
{
    return E850_PIPE_DEPTH;
}

static unsigned depth(const struct e850_session *s)
{
    return s->ring ? E850_PIPE_DEPTH : 1;
}

static unsigned slot_index(const struct e850_session *s, const struct e850_trial *t)
{
    return s->ring ? (unsigned)(t - s->ring->trials) : 0;
}

static struct e850_isp_slot *isp_slots(struct e850_session *s, struct e850_trial *t)
{
    return s->ring ? s->ring->slots : &t->slot;
}

static int transfer(struct e850_session *s, unsigned id, unsigned index,
                    const struct e850_pair *pair,
                    unsigned long op, struct e850_capture *out, uint32_t *flags)
{
    struct v4l2_plane p[2] = {0};
    struct v4l2_buffer b = {
        .type = kind(id), .memory = V4L2_MEMORY_DMABUF, .m.planes = p, .length = 2
    };
    if (op == VIDIOC_QBUF) {
        b.index = index;
        p[0].m.fd = pair->image_fd;
        p[1].m.fd = pair->meta_fd;
        p[0].length = sizes[id];
        p[1].length = E850_META;
        if (id == SS1) {
            p[0].bytesused = sizes[id];
            p[1].bytesused = E850_META;
        }
    }
    if (ioctl(s->fd[id], op, &b) < 0)
        return -errno;
    if (op == VIDIOC_QBUF)
        return 0;
    if (b.flags & V4L2_BUF_FLAG_ERROR)
        return -EIO;
    if (b.index != index || b.type != kind(id) || b.memory != V4L2_MEMORY_DMABUF ||
        b.length != 2 || p[0].m.fd != pair->image_fd || p[1].m.fd != pair->meta_fd ||
        p[0].length != sizes[id] || p[1].length != E850_META ||
        p[0].data_offset || p[1].data_offset)
        return -EPROTO;
    if (id == SS1) {
        if (p[0].bytesused != sizes[id] || p[1].bytesused != E850_META)
            return -EPROTO;
        *flags = b.flags;
        return 0;
    }
    int rc = e850_dma_sync(pair->meta_fd, DMA_BUF_SYNC_READ | DMA_BUF_SYNC_START);
    if (rc)
        return rc;
    s->meta_active |= 1u << id;
    struct e850_pair pairs[E850_PIPE_DEPTH] = {0};
    pairs[index] = *pair;
    rc = e850_capture_info(id == P31 ? E850_31P : E850_M0P, &b, pairs, depth(s), out);
    if (!rc && out->leader_index != index)
        return -EPROTO;
    return rc;
}

static int release_meta(struct e850_session *s, unsigned id)
{
    if (!(s->meta_active & (1u << id)))
        return 0;
    int fd = id == P31 ? s->trial->p31.meta_fd : s->trial->m0p.meta_fd;
    s->meta_active &= ~(1u << id);
    int rc = e850_dma_sync(fd, DMA_BUF_SYNC_READ | DMA_BUF_SYNC_END);
    if (rc && !s->meta_stop_error)
        s->meta_stop_error = rc;
    return rc;
}

static int check_layout(const struct e850_session *s, const struct e850_trial *t,
                        unsigned count)
{
    const unsigned lengths[] = {E850_RAW10, E850_BA81, E850_NV12};
    int fd[6 * E850_PIPE_DEPTH];
    uintptr_t ptr[6 * E850_PIPE_DEPTH];
    size_t len[6 * E850_PIPE_DEPTH];
    if (!count || count > E850_PIPE_DEPTH)
        return -EINVAL;
    for (unsigned i = 0; i < 3 * count; ++i) {
        const struct e850_trial *item = &t[i / 3];
        if (item->returned || item->request || item->nv12 || item->frame)
            return -EBUSY;
        const struct e850_pair *pairs[] = {&item->ss1, &item->p31, &item->m0p};
        const struct e850_pair *p = pairs[i % 3];
        if (p->image_capacity < lengths[i % 3] || p->meta_capacity < E850_META ||
            (uintptr_t)p->meta % 8)
            return -EINVAL;
        fd[2*i] = p->image_fd;
        fd[2*i+1] = p->meta_fd;
        ptr[2*i] = (uintptr_t)p->image;
        ptr[2*i+1] = (uintptr_t)p->meta;
        len[2*i] = p->image_capacity;
        len[2*i+1] = p->meta_capacity;
    }
    for (unsigned i = 0; i < 6 * count; ++i) {
        if (fd[i] < 0 || !ptr[i] || ptr[i] > UINTPTR_MAX - len[i])
            return -EINVAL;
        for (unsigned j = 0; s && j < E850_NODES; ++j)
            if (s->fd[j] == fd[i])
                return -EINVAL;
        for (unsigned j = 0; j < i; ++j)
            if (fd[i] == fd[j] ||
                (ptr[i] < ptr[j] + len[j] && ptr[j] < ptr[i] + len[i]))
                return -EINVAL;
    }
    return 0;
}

static int prepare_shot(const struct e850_pair *pair, uint32_t request,
                        const struct e850_color *color)
{
    int rc = e850_dma_sync(pair->meta_fd, DMA_BUF_SYNC_RW | DMA_BUF_SYNC_START);
    if (rc)
        return rc;
    rc = e850_setfile_preview_shot((void *)pair->meta, pair->meta_capacity, request, color);
    int end = e850_dma_sync(pair->meta_fd, DMA_BUF_SYNC_RW | DMA_BUF_SYNC_END);
    return rc ? rc : end;
}

int e850_new_setfile_preview(struct e850_session **session, struct e850_trial **trial,
                             const struct e850_pair pairs[3], uint32_t request,
                             const struct e850_color *color)
{
    if (!session || !trial || !pairs || !request || !color)
        return -EINVAL;
    *session = NULL;
    *trial = NULL;
    struct preview {
        struct e850_session session;
        struct e850_trial trial;
    } *p = calloc(1, sizeof(*p));
    if (!p)
        return -ENOMEM;
    p->trial.ss1 = pairs[0];
    p->trial.p31 = pairs[1];
    p->trial.m0p = pairs[2];
    int rc = check_layout(NULL, &p->trial, 1);
    if (!rc)
        rc = prepare_shot(&pairs[0], request, color);
    if (rc) {
        free(p);
        return rc;
    }
    *session = &p->session;
    *trial = &p->trial;
    return 0;
}

int e850_new_preview_ring(struct e850_session **session, struct e850_trial **trial,
                          const struct e850_pair pairs[3 * E850_PIPE_DEPTH],
                          uint32_t request, const struct e850_color *color)
{
    if (!session || !trial || !pairs || request != 1 || !color)
        return -EINVAL;
    *session = NULL;
    *trial = NULL;
    struct pipeline {
        struct e850_session session;
        struct e850_ring ring;
    } *p = calloc(1, sizeof(*p));
    if (!p)
        return -ENOMEM;
    for (unsigned i = 0; i < E850_PIPE_DEPTH; ++i) {
        p->ring.trials[i].ss1 = pairs[3*i];
        p->ring.trials[i].p31 = pairs[3*i+1];
        p->ring.trials[i].m0p = pairs[3*i+2];
    }
    int rc = check_layout(NULL, p->ring.trials, E850_PIPE_DEPTH);
    for (unsigned i = 0; !rc && i < E850_PIPE_DEPTH; ++i)
        rc = prepare_shot(&p->ring.trials[i].ss1, request + i, color);
    if (rc) {
        free(p);
        return rc;
    }
    p->session.ring = &p->ring;
    *session = &p->session;
    *trial = p->ring.trials;
    return 0;
}

void e850_free_preview(struct e850_session *session)
{
    free(session); /* First member of the preview allocation. */
}

static int check_trial(struct e850_session *s, struct e850_trial *t, uint32_t request)
{
    int rc = check_layout(s, t, 1);
    if (rc)
        return rc;
    rc = e850_dma_sync(t->ss1.meta_fd, DMA_BUF_SYNC_READ | DMA_BUF_SYNC_START);
    if (rc)
        return rc;
    rc = e850_validate_31s(t->ss1.meta, t->ss1.meta_capacity, request);
    int end = e850_dma_sync(t->ss1.meta_fd, DMA_BUF_SYNC_READ | DMA_BUF_SYNC_END);
    return rc ? rc : end;
}

int e850_end(struct e850_session *s)
{
    if (!s || !s->started)
        return -EINVAL;
    if (!s->ended && s->sensor_attempted)
        s->sensor_stop_error = control(s->fd[SS1], SENSOR_STREAM, 0);
    release_meta(s, M0P);
    release_meta(s, P31);
    s->ended = 1;
    int rc = e850_stop_queues(&s->streams);
    return s->sensor_stop_error ? s->sensor_stop_error : rc ? rc : s->meta_stop_error;
}

static int abort_trial(struct e850_session *s, int rc)
{
    s->fatal = rc;
    e850_end(s);
    /* A failed submission never means that a dequeue may be retried. */
    return rc == -EAGAIN ? -EIO : rc;
}

static int queue_request(struct e850_session *s, struct e850_trial *t, uint32_t request)
{
    unsigned index = slot_index(s, t);
    struct e850_isp_slot *slot = &isp_slots(s, t)[index];
    if (slot->request || slot->frame || slot->returned)
        return abort_trial(s, -EBUSY);
    t->request = request;
    *slot = (struct e850_isp_slot) {
        .image_fd = t->p31.image_fd, .shot_fd = t->ss1.meta_fd,
        .image = t->p31.image, .shot = (void *)t->ss1.meta, .shot_size = E850_META
    };
    const unsigned ids[] = {M0P, P31, SS1};
    const struct e850_pair *pairs[] = {&t->m0p, &t->p31, &t->ss1};
    s->failed_op = VIDIOC_QBUF;
    for (unsigned i = 0; i < 3; ++i) {
        s->failed_node = ids[i];
        int rc = transfer(s, ids[i], index, pairs[i], VIDIOC_QBUF, NULL, NULL);
        if (rc)
            return abort_trial(s, rc);
    }
    s->failed_op = 0;
    return 0;
}

int e850_begin(struct e850_session *s, struct e850_trial *t, uint32_t request)
{
    if (!s || !t || !s->configured)
        return -EINVAL;
    if (s->started || s->ended)
        return -EBUSY;
    if (s->ring && (t != s->ring->trials || request != 1))
        return -EINVAL;
    int rc = check_layout(s, t, depth(s));
    for (unsigned i = 0; !rc && i < depth(s); ++i)
        rc = check_trial(s, t + i, request + i);
    if (rc)
        return rc;
    s->started = 1;
    s->trial = t;
    s->failed_op = VIDIOC_STREAMON;
    rc = e850_start_queues(&s->streams, s->fd[SS1], s->fd[VC0],
                            s->fd[P31], s->fd[I0S], s->fd[M0P]);
    if (rc)
        return abort_trial(s, rc);
    for (unsigned i = 0; i < depth(s); ++i) {
        rc = queue_request(s, t + i, request + i);
        if (rc)
            return rc;
    }
    s->failed_op = VIDIOC_S_CTRL;
    s->sensor_attempted = 1;
    rc = control(s->fd[SS1], SENSOR_STREAM, 1);
    if (rc)
        return abort_trial(s, rc);
    s->failed_op = 0;
    return 0;
}

int e850_advance(struct e850_session *s, struct e850_trial *t)
{
    if (!s || !t || !s->started || s->trial != t || s->ended || t->nv12)
        return -EINVAL;
    unsigned index = slot_index(s, t);
    struct e850_isp_slot *slots = isp_slots(s, t);
    struct e850_isp_slot *slot = &slots[index];
    const unsigned ids[] = {SS1, P31, M0P};
    const struct e850_pair *pairs[] = {&t->ss1, &t->p31, &t->m0p};
    for (unsigned i = 0; i < 3; ++i) {
        unsigned id = ids[i];
        if (t->returned & (1u << id))
            continue;
        if (id == M0P && !slot->request)
            break;
        if (id == P31) {
            int ready = query_slot(s, id, index, 1);
            if (ready)
                return ready == -EAGAIN ? ready : abort_trial(s, ready);
        }
        s->failed_node = id;
        s->failed_op = VIDIOC_DQBUF;
        int rc = transfer(s, id, index, pairs[i], VIDIOC_DQBUF,
                          id == M0P ? &t->output : &t->intermediate, &t->leader_flags);
        if (rc == -EAGAIN) {
            if (id == M0P)
                return rc;
            continue;
        }
        if (rc)
            return abort_trial(s, rc);
        t->returned |= 1u << id;
    }
    if (!slot->request) {
        unsigned both = (1u << SS1) | (1u << P31);
        if ((t->returned & both) != both)
            return -EAGAIN;
        s->failed_node = I0S;
        s->failed_op = VIDIOC_QBUF;
        int rc = e850_submit_isp(s->fd[I0S], slots, depth(s), index, &t->intermediate,
                                 t->request, t->leader_flags);
        int end = release_meta(s, P31);
        return rc || end ? abort_trial(s, rc ? rc : end) : -EAGAIN;
    }
    int ready = query_slot(s, I0S, index, 1);
    if (ready)
        return ready == -EAGAIN ? ready : abort_trial(s, ready);
    s->failed_node = I0S;
    s->failed_op = VIDIOC_DQBUF;
    uint32_t frame = slot->frame; /* finish clears the matched slot */
    int rc = e850_finish_isp(s->fd[I0S], slots, depth(s), &t->output, &t->nv12);
    if (rc == -EAGAIN)
        return rc;
    int end = release_meta(s, M0P);
    if (rc || end) {
        t->nv12 = NULL;
        return abort_trial(s, rc ? rc : end);
    }
    s->failed_op = 0;
    s->failed_node = E850_NODES;
    t->frame = frame;
    return 0;
}

static int observe(int (*check)(void *), void *ctx, uint64_t deadline,
                   struct e850_observation *r)
{
    int mc = check(ctx);
    if (mc < 0)
        return mc;
    if (mc > r->peak_mc)
        r->peak_mc = mc;
    if (mc < 5000 || mc == 10000)
        return -ENODATA;
    if (mc >= 76000)
        return -ERANGE;
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC, &now))
        return -errno;
    uint64_t ns = (uint64_t)now.tv_sec * 1000000000 + now.tv_nsec;
    return ns >= deadline ? -ETIMEDOUT : 0;
}

static int await_frame(struct e850_session *s, struct e850_trial *t,
                       int (*check)(void *), void *ctx, uint64_t deadline,
                       struct e850_observation *r)
{
    for (;;) {
        int rc = observe(check, ctx, deadline, r);
        if (rc)
            return rc;
        /* vb2 signals the SS1 OUTPUT leader after the 31P input, and
         * M0P CAPTURE after I0S submission. An empty nonblocking DQBUF
         * prints an error through the vendor console on this kernel.
         * Neither readiness nor a wakeup substitutes for checking DQBUF. */
        struct e850_isp_slot *slot = &isp_slots(s, t)[slot_index(s, t)];
        unsigned id = slot->request ? M0P : SS1;
        if (!(t->returned & (1u << id))) {
            struct pollfd p = { .fd = s->fd[id], .events = id == SS1 ? POLLOUT : POLLIN };
            s->failed_node = id;
            s->failed_op = 0;
            int ready = poll(&p, 1, 5);
            if (ready < 0)
                return -errno;
            if (!ready)
                continue;
            if ((p.revents & (POLLERR | POLLHUP | POLLNVAL)) ||
                !(p.revents & p.events))
                return -EIO;
        }
        rc = e850_advance(s, t);
        if (rc != -EAGAIN)
            return rc;
        if (slot->request && !(t->returned & (1u << M0P)))
            continue;
        const struct timespec wait = { .tv_nsec = 1000000 };
        if (nanosleep(&wait, NULL))
            return -errno;
    }
}

static int publish_frame(struct e850_trial *t, e850_publish publish, void *ctx, int paired)
{
    if (t->nv12 != t->m0p.image || t->output.used != E850_NV12 ||
        t->intermediate.image != t->p31.image || t->intermediate.used != E850_BA81)
        return -EPROTO;
    int rc = e850_dma_sync(t->m0p.image_fd, DMA_BUF_SYNC_READ | DMA_BUF_SYNC_START);
    if (rc)
        return rc;
    if (paired)
        rc = e850_dma_sync(t->p31.image_fd, DMA_BUF_SYNC_READ | DMA_BUF_SYNC_START);
    if (!rc) {
        rc = publish(ctx, t->request, t->frame, t->nv12, paired ? t->p31.image : NULL);
        if (rc > 1)
            rc = -EPROTO;
        if (paired) {
            int end = e850_dma_sync(t->p31.image_fd, DMA_BUF_SYNC_READ | DMA_BUF_SYNC_END);
            if (end && rc >= 0)
                rc = end;
        }
    }
    int end = e850_dma_sync(t->m0p.image_fd, DMA_BUF_SYNC_READ | DMA_BUF_SYNC_END);
    return end && rc >= 0 ? end : rc;
}

int e850_run_preview(struct e850_session *s, struct e850_trial *t,
                     const struct e850_color *color, uint32_t count, uint64_t deadline_ns,
                     int (*check)(void *), e850_publish publish, void *ctx,
                     int paired, struct e850_observation *r)
{
    if (!r)
        return -EINVAL;
    *r = (struct e850_observation){0};
    if (!s || !t || !color || !check || !publish || count < depth(s) || !deadline_ns ||
        !s->configured || (paired != 0 && paired != 1))
        return r->capture_error = -EINVAL;
    if (s->started || s->ended)
        return r->capture_error = -EBUSY;

    int rc = observe(check, ctx, deadline_ns, r);
    uint32_t issued = depth(s);
    int draining = 0;
    if (!rc)
        rc = e850_begin(s, t, 1);
    while (!rc) {
        if (s->ring)
            t = &s->ring->trials[r->request % depth(s)];
        s->trial = t;
        struct e850_isp_slot *slot = &isp_slots(s, t)[slot_index(s, t)];
        rc = await_frame(s, t, check, ctx, deadline_ns, r);
        if (rc)
            break;
        /* A sensor may run additional internal shots between our requests.
         * Its frame count must advance, but need not equal the request. */
        if (t->request != r->request + 1 || t->frame <= r->frame ||
            t->returned != ((1u << SS1) | (1u << P31) | (1u << M0P)) ||
            slot->request || slot->frame || slot->returned || s->meta_active ||
            s->fatal || s->ended || s->meta_stop_error) {
            rc = -EPROTO;
            break;
        }
        rc = observe(check, ctx, deadline_ns, r);
        if (rc)
            break;
        if (!draining)
            rc = publish_frame(t, publish, ctx, paired);
        if (rc < 0)
            break;
        r->request = t->request;
        r->frame = t->frame;
        if (rc == 1) {
            /* A viewer close drains only the already queued sensor frames. */
            draining = 1;
            count = issued;
            rc = 0;
        }
        if (r->request == count)
            break;
        if (issued == count)
            continue;
        /* All four buffers have returned. Only the DMA mappings survive
         * into the next shot. No stale dynamic metadata or request ids. */
        *t = (struct e850_trial){ .ss1 = t->ss1, .p31 = t->p31, .m0p = t->m0p };
        uint32_t next = ++issued;
        rc = prepare_shot(&t->ss1, next, color);
        if (!rc)
            rc = check_trial(s, t, next);
        if (!rc)
            rc = observe(check, ctx, deadline_ns, r);
        if (!rc)
            rc = queue_request(s, t, next);
    }
    if (s->started)
        r->stop_error = e850_end(s);
    if (!rc)
        rc = observe(check, ctx, deadline_ns, r);
    r->capture_error = rc;
    return rc ? rc : r->stop_error;
}

static int copy_output(const struct e850_trial *t, uint8_t *dst)
{
    if (!t->frame || t->nv12 != t->m0p.image || t->output.used != E850_NV12)
        return -EPROTO;
    int rc = e850_dma_sync(t->m0p.image_fd, DMA_BUF_SYNC_READ | DMA_BUF_SYNC_START);
    if (rc)
        return rc;
    memcpy(dst, t->nv12, E850_NV12);
    return e850_dma_sync(t->m0p.image_fd, DMA_BUF_SYNC_READ | DMA_BUF_SYNC_END);
}

static void measure(const uint8_t *p, struct e850_observation *r)
{
    unsigned y = 0, u = 0, v = 0;
    r->y_min = 255;
    for (unsigned i = 0; i < E850_BA81; ++i) {
        if (p[i] < r->y_min)
            r->y_min = p[i];
        if (p[i] > r->y_max)
            r->y_max = p[i];
        y += p[i];
    }
    for (unsigned i = E850_BA81; i < E850_NV12; i += 2) {
        u += p[i];
        v += p[i + 1];
    }
    r->y_mean = y / E850_BA81;
    r->u_mean = u / (E850_BA81 / 4);
    r->v_mean = v / (E850_BA81 / 4);
}

/* Never overwrite a prior observation. A partial write has no final name. */
static int save_output(int dirfd, const uint8_t *p)
{
    const char *tmp = ".m0p.part";
    int fd = openat(dirfd, tmp, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600);
    if (fd < 0)
        return -errno;
    ssize_t n = write(fd, p, E850_NV12);
    int rc = n < 0 ? -errno : n == E850_NV12 ? 0 : -EIO;
    if (!rc && fsync(fd))
        rc = -errno;
    if (close(fd) && !rc)
        rc = -errno;
    if (!rc && linkat(dirfd, tmp, dirfd, "m0p.nv12", 0))
        rc = -errno;
    if (unlinkat(dirfd, tmp, 0) && !rc)
        rc = -errno;
    return rc;
}

int e850_collect_one(struct e850_session *s, struct e850_trial *t,
                     uint32_t request, uint64_t deadline_ns,
                     int (*check)(void *), void *ctx, int dirfd,
                     struct e850_observation *r)
{
    if (!r)
        return -EINVAL;
    *r = (struct e850_observation){ .request = request };
    if (!s || !t || s->ring || !check || !deadline_ns || dirfd < 0 || !s->configured)
        return r->capture_error = -EINVAL;
    if (s->started || s->ended)
        return r->capture_error = -EBUSY;
    struct stat st;
    if (fstat(dirfd, &st))
        return r->save_error = -errno;
    if (!S_ISDIR(st.st_mode) || st.st_uid != geteuid() || (st.st_mode & 0777) != 0700)
        return r->save_error = -EACCES;
    const char *names[] = {"m0p.nv12", ".m0p.part"};
    for (unsigned i = 0; i < 2; ++i) {
        if (!fstatat(dirfd, names[i], &st, AT_SYMLINK_NOFOLLOW))
            return r->save_error = -EEXIST;
        if (errno != ENOENT)
            return r->save_error = -errno;
    }
    uint8_t *copy = malloc(E850_NV12);
    if (!copy)
        return r->capture_error = -ENOMEM;
    int rc = observe(check, ctx, deadline_ns, r);
    if (!rc)
        rc = e850_begin(s, t, request);
    if (!rc)
        rc = await_frame(s, t, check, ctx, deadline_ns, r);
    if (!rc)
        rc = copy_output(t, copy);
    if (s->started)
        r->stop_error = e850_end(s);
    if (!rc)
        rc = observe(check, ctx, deadline_ns, r);
    r->capture_error = rc;
    if (!rc && !r->stop_error) {
        r->frame = t->frame;
        measure(copy, r);
        r->save_error = save_output(dirfd, copy);
    }
    free(copy);
    return rc ? rc : r->stop_error ? r->stop_error : r->save_error;
}
