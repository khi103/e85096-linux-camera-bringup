/* SPDX-License-Identifier: GPL-2.0-only */
#include "e850-isp-session.h"
#include <errno.h>
#include <fcntl.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <time.h>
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
        p->field != V4L2_FIELD_NONE)
        return -EPROTO;
    return 0;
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
    s->failed_op = VIDIOC_QUERYBUF;
    for (unsigned i = 0; i < E850_SLOTS; ++i) {
        struct v4l2_plane planes[VIDEO_MAX_PLANES] = {0};
        struct v4l2_buffer b = {
            .type = kind(id), .memory = V4L2_MEMORY_DMABUF, .index = i,
            .m.planes = planes, .length = VIDEO_MAX_PLANES
        };
        if (ioctl(fd, VIDIOC_QUERYBUF, &b) < 0)
            return -errno;
        if (b.index != i || b.type != kind(id) || b.memory != V4L2_MEMORY_DMABUF ||
            b.length != 2 || planes[0].length != sizes[id] ||
            planes[1].length != E850_META || (b.flags & V4L2_BUF_FLAG_ERROR))
            return -EPROTO;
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
        s->failed_op = VIDIOC_S_FMT;
        rc = configure_format(fd[id], id);
        if (!rc)
            rc = configure_buffers(s, id);
        if (rc)
            return rc;
    }
    s->failed_op = 0;
    s->failed_node = E850_NODES;
    s->configured = 1;
    return 0;
}

static int transfer(int fd, unsigned id, const struct e850_pair *pair,
                    unsigned long op, struct e850_capture *out, uint32_t *flags)
{
    struct v4l2_plane p[2] = {0};
    struct v4l2_buffer b = {
        .type = kind(id), .memory = V4L2_MEMORY_DMABUF, .m.planes = p, .length = 2
    };
    if (op == VIDIOC_QBUF) {
        p[0].m.fd = pair->image_fd;
        p[1].m.fd = pair->meta_fd;
        p[0].length = sizes[id];
        p[1].length = E850_META;
        if (id == SS1) {
            p[0].bytesused = sizes[id];
            p[1].bytesused = E850_META;
        }
    }
    if (ioctl(fd, op, &b) < 0)
        return -errno;
    if (op == VIDIOC_QBUF)
        return 0;
    if (b.flags & V4L2_BUF_FLAG_ERROR)
        return -EIO;
    if (b.index || b.type != kind(id) || b.memory != V4L2_MEMORY_DMABUF ||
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
    return e850_capture_info(id == P31 ? E850_31P : E850_M0P, &b, pair, 1, out);
}

static int check_trial(struct e850_session *s, struct e850_trial *t, uint32_t request)
{
    const struct e850_pair *pairs[] = {&t->ss1, &t->p31, &t->m0p};
    const unsigned lengths[] = {E850_RAW10, E850_BA81, E850_NV12};
    int fd[6];
    const void *ptr[6];
    if (t->returned || t->request || t->nv12)
        return -EBUSY;
    for (unsigned i = 0; i < 3; ++i) {
        const struct e850_pair *p = pairs[i];
        if (p->image_capacity < lengths[i] || p->meta_capacity < E850_META ||
            (uintptr_t)p->meta % 8)
            return -EINVAL;
        fd[2*i] = p->image_fd;
        fd[2*i+1] = p->meta_fd;
        ptr[2*i] = p->image;
        ptr[2*i+1] = p->meta;
    }
    for (unsigned i = 0; i < 6; ++i) {
        if (fd[i] < 0 || !ptr[i])
            return -EINVAL;
        for (unsigned j = 0; j < E850_NODES; ++j)
            if (s->fd[j] == fd[i])
                return -EINVAL;
        for (unsigned j = 0; j < i; ++j)
            if (fd[i] == fd[j] || ptr[i] == ptr[j])
                return -EINVAL;
    }
    return e850_validate_31s(t->ss1.meta, t->ss1.meta_capacity, request);
}

int e850_end(struct e850_session *s)
{
    if (!s || !s->started)
        return -EINVAL;
    if (!s->ended && s->sensor_attempted)
        s->sensor_stop_error = control(s->fd[SS1], SENSOR_STREAM, 0);
    s->ended = 1;
    int rc = e850_stop_queues(&s->streams);
    return s->sensor_stop_error ? s->sensor_stop_error : rc;
}

static int abort_trial(struct e850_session *s, int rc)
{
    s->fatal = rc;
    e850_end(s);
    /* A failed submission never means that a dequeue may be retried. */
    return rc == -EAGAIN ? -EIO : rc;
}

int e850_begin(struct e850_session *s, struct e850_trial *t, uint32_t request)
{
    if (!s || !t || !s->configured)
        return -EINVAL;
    if (s->started || s->ended)
        return -EBUSY;
    int rc = check_trial(s, t, request);
    if (rc)
        return rc;
    s->started = 1;
    s->trial = t;
    t->request = request;
    t->slot = (struct e850_isp_slot) {
        .image_fd = t->p31.image_fd, .shot_fd = t->ss1.meta_fd,
        .image = t->p31.image, .shot = (void *)t->ss1.meta, .shot_size = E850_META
    };
    s->failed_op = VIDIOC_STREAMON;
    rc = e850_start_queues(&s->streams, s->fd[SS1], s->fd[VC0],
                            s->fd[P31], s->fd[I0S], s->fd[M0P]);
    if (rc)
        return abort_trial(s, rc);
    const unsigned ids[] = {M0P, P31, SS1};
    const struct e850_pair *pairs[] = {&t->m0p, &t->p31, &t->ss1};
    s->failed_op = VIDIOC_QBUF;
    for (unsigned i = 0; i < 3; ++i) {
        s->failed_node = ids[i];
        rc = transfer(s->fd[ids[i]], ids[i], pairs[i], VIDIOC_QBUF, NULL, NULL);
        if (rc)
            return abort_trial(s, rc);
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
    const unsigned ids[] = {SS1, P31, M0P};
    const struct e850_pair *pairs[] = {&t->ss1, &t->p31, &t->m0p};
    for (unsigned i = 0; i < 3; ++i) {
        unsigned id = ids[i];
        if (t->returned & (1u << id))
            continue;
        if (id == M0P && !t->slot.request)
            break;
        s->failed_node = id;
        s->failed_op = VIDIOC_DQBUF;
        int rc = transfer(s->fd[id], id, pairs[i], VIDIOC_DQBUF,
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
    if (!t->slot.request) {
        unsigned both = (1u << SS1) | (1u << P31);
        if ((t->returned & both) != both)
            return -EAGAIN;
        s->failed_node = I0S;
        s->failed_op = VIDIOC_QBUF;
        int rc = e850_submit_isp(s->fd[I0S], &t->slot, 1, 0, &t->intermediate,
                                 t->request, t->leader_flags);
        return rc ? abort_trial(s, rc) : -EAGAIN;
    }
    s->failed_node = I0S;
    s->failed_op = VIDIOC_DQBUF;
    int rc = e850_finish_isp(s->fd[I0S], &t->slot, 1, &t->output, &t->nv12);
    if (rc == -EAGAIN)
        return rc;
    if (rc)
        return abort_trial(s, rc);
    s->failed_op = 0;
    s->failed_node = E850_NODES;
    return 0;
}
