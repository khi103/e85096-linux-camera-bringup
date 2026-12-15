// SPDX-License-Identifier: GPL-2.0-only
#include <linux/delay.h>
#include <linux/module.h>
#include <linux/init.h>
#include <linux/device.h>
#include <linux/platform_device.h>
#include <linux/of.h>
#include <linux/io.h>
#include <linux/ioport.h>
#include <linux/mutex.h>
#include <linux/thermal.h>
#include "exynos_tmu.h"

/* Read only the already-bound driver's verified resource and cached state.
 * Do not acquire a new MMIO mapping, change TMU control, or invoke IPC.
 * Offsets are from the pinned exynos_tmu_v2.c, not guessed addresses.
 */
static const char * const names[] = {
    "10070000.LITTLE0", "10070000.LITTLE1", "10070000.G3D"
};
static const char * const zones[] = { "LITTLE0", "LITTLE1", "G3D" };

enum lock_stage { LOCK_NONE, LOCK_DEVICE, LOCK_TMU };

static int inspect_zone(unsigned int i, enum lock_stage *busy)
{
    struct device *dev;
    struct platform_device *pdev;
    struct resource *res;
    struct exynos_tmu_data *d;
    u32 id, sensors, ctrl, ctrl1, status, raw0, raw1;
    int ret = -EINVAL;

    *busy = LOCK_NONE;
    dev = bus_find_device_by_name(&platform_bus_type, NULL, names[i]);
    if (!dev)
        return -ENODEV;
    if (!device_trylock(dev)) {
        *busy = LOCK_DEVICE;
        put_device(dev);
        return -EBUSY;
    }
    if (!dev->driver || strcmp(dev->driver->name, "exynos-tmu") ||
        !dev->of_node ||
        !of_device_is_compatible(dev->of_node, "samsung,exynos3830-tmu"))
        goto out;
    if (of_property_read_u32(dev->of_node, "id", &id) ||
        of_property_read_u32(dev->of_node, "sensors", &sensors) ||
        id != i || sensors != (1U << (i + 1)))
        goto out;
    pdev = to_platform_device(dev);
    res = platform_get_resource(pdev, IORESOURCE_MEM, 0);
    if (!res || res->start != 0x10070000ULL ||
        resource_size(res) != 0x800)
        goto out;
    d = dev_get_drvdata(dev);
    if (!d) {
        ret = -ENODEV;
        goto out;
    }
    if (!mutex_trylock(&d->lock)) {
        *busy = LOCK_TMU;
        ret = -EBUSY;
        goto out;
    }
    if (d->id != i || d->soc != SOC_ARCH_EXYNOS3830 ||
        d->sensors != sensors || !d->base || !d->pdata ||
        !d->enabled || atomic_read(&d->in_suspend) ||
        d->num_of_sensors != 1 || !d->sensor_info ||
        d->sensor_info[0].sensor_num != i + 1 ||
        strcmp(d->tmu_name, zones[i]))
        goto unlock;
    /* All three zones describe the same controller. Only defined,
     * non-destructive measurement/control/status reads, never writes.
     */
    ctrl = readl(d->base + 0x20);
    ctrl1 = readl(d->base + 0x24);
    status = readl(d->base + 0x28);
    raw0 = readl(d->base + 0x40);
    raw1 = readl(d->base + 0x44);
    pr_info("E850_TMU_INIT zone=%s id=%u mask=%x cached_probe=%d hw_probe=%u core=%u trip=%u status=%08x ctrl=%08x ctrl1=%08x raw0=%08x raw1=%08x trim_type=%u trim1=%u trim2=%u cached_temp=%d\n",
        zones[i], id, sensors, d->num_probe, (ctrl1 >> 16) & 15,
        ctrl & 1, (ctrl >> 12) & 1, status, ctrl, ctrl1, raw0, raw1,
        d->sensor_info[0].cal_type, d->sensor_info[0].temp_error1,
        d->sensor_info[0].temp_error2, d->temperature);
    ret = 0;
unlock:
    mutex_unlock(&d->lock);
out:
    device_unlock(dev);
    put_device(dev);
    return ret;
}
/* A governor can concurrently sample the same zone.  Never sleep with
 * either lock held. Only a confirmed trylock collision can enter this
 * bounded wait, before any register access for this zone.
 */
static int inspect_ready_zone(unsigned int i)
{
    enum lock_stage busy;
    unsigned int attempt;
    int ret;

    for (attempt = 0; attempt < 8; attempt++) {
        ret = inspect_zone(i, &busy);
        if (ret != -EBUSY || busy == LOCK_NONE)
            return ret;
        pr_info("E850_TMU_INIT busy zone=%s lock=%s attempt=%u\n",
                zones[i], busy == LOCK_DEVICE ? "device" : "tmu", attempt + 1);
        if (attempt < 7)
            usleep_range(2000, 3000);
    }
    return -EBUSY;
}

static int __init e850_tmu_init_read(void)
{
    unsigned int i;
    int ret;
    for (i = 0; i < ARRAY_SIZE(names); i++) {
        ret = inspect_ready_zone(i);
        if (ret) {
            pr_err("E850_TMU_INIT STOP zone=%s ret=%d\n", zones[i], ret);
            return ret;
        }
    }
    pr_info("E850_TMU_INIT COMPLETE read-only; no thermal state changed\n");
    return 0;
}
static void __exit e850_tmu_exit_read(void) { }
module_init(e850_tmu_init_read);
module_exit(e850_tmu_exit_read);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Bounded E850 existing TMU initialization snapshot");
