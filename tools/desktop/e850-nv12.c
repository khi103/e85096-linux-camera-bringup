/* Display adapter for tightly packed 8-bit MCSC NV12, BT.601.
 * This only converts already processed Y'CbCr to RGB for the window.
 * The producer owns all camera buffers and strips padding and metadata.
 */
#include <stddef.h>
#include <stdint.h>

static uint8_t clip(int value)
{
    if (value <= 0)
        return 0;
    if (value >= 255 * 256)
        return 255;
    return (uint8_t)((value + 128) / 256);
}

int e850_nv12_rgb(const uint8_t *src, size_t length, uint8_t *dst,
                  size_t capacity, unsigned w, unsigned h, int narrow)
{
    if (!src || !dst || !w || !h || w > 4096 || h > 4096 ||
        (w & 1) || (h & 1) || (narrow != 0 && narrow != 1))
        return -1;
    const size_t pixels = (size_t)w * h;
    if (length != pixels + pixels / 2 || capacity < pixels * 3)
        return -1;

    const uint8_t *chroma = src + pixels;
    for (unsigned y = 0; y < h; ++y) {
        const uint8_t *uv = chroma + (y / 2) * w;
        for (unsigned x = 0; x < w; ++x) {
            const int u = uv[x & ~1u] - 128;
            const int v = uv[x | 1u] - 128;
            const int luma = narrow ? 298 * ((int)*src - 16) : 256 * *src;
            ++src;
            *dst++ = clip(luma + (narrow ? 409 : 359) * v);
            *dst++ = clip(luma - (narrow ? 100 : 88) * u - (narrow ? 208 : 183) * v);
            *dst++ = clip(luma + (narrow ? 516 : 454) * u);
        }
    }
    return 0;
}
