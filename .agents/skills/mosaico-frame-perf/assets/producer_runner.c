/* SPDX-License-Identifier: MIT
 * TEMPLATE: the FreeRTOS side of "build frames off the GSP render task"
 * (from fangya integration/play/hello_ui.c). Pairs with gsp_producer_adapter.c.
 *
 * Why these choices:
 *  - Created lazily from the first start() call, which runs on the GSP render task,
 *    so it can read that task's pinned core and priority instead of guessing.
 *  - Same core as the render task, one priority below it: a finished frame's draw
 *    callbacks and present always run first; the build fills the ~20+ ms the render
 *    task spends blocked in the TE-synced present. The other core stays free for the
 *    band worker.
 *  - Two binary semaphores give the happens-before edges for the job's arguments
 *    (written before give(go)) and results (written before give(done)).
 *  - finished(ms) blocks up to ms: the adapter's tick waits for the build instead of
 *    polling (a GSP timer cannot fire faster than a FreeRTOS tick, 10 ms at 100 Hz).
 *  - A task that cannot be created makes start() return false: the adapter builds on
 *    the render task, so the only cost is speed.
 */
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include <stdbool.h>
#include <stdint.h>

typedef void (*job_fn)(void *);   /* = fy_gsp_job_fn in the adapter */

static struct {
    SemaphoreHandle_t go, done;
    job_fn fn;
    void *arg;
    TaskHandle_t task;
    bool failed;
} s_prod;

static void producer_task(void *arg)
{
    (void)arg;
    for (;;) {
        if (xSemaphoreTake(s_prod.go, portMAX_DELAY) != pdTRUE) continue;
        s_prod.fn(s_prod.arg);
        {   /* Bounded diagnostics: stack headroom every 600 frames. */
            static unsigned jobs;
            if (++jobs % 600 == 0)
                ESP_LOGI("producer", "stack headroom %u B after %u frames",
                         (unsigned)uxTaskGetStackHighWaterMark(NULL), jobs);
        }
        xSemaphoreGive(s_prod.done);
    }
}

/* producer.start: runs on the render task. */
bool producer_start(void *user, job_fn fn, void *arg)
{
    (void)user;
    if (!s_prod.task) {
        if (s_prod.failed) return false;
        const UBaseType_t prio = uxTaskPriorityGet(NULL);
        const BaseType_t pinned = xTaskGetCoreID(NULL);
        const BaseType_t core = pinned == tskNO_AFFINITY ? xPortGetCoreID() : pinned;
        /* 12 KB internal stack: the build path (vector rasterizer, face, bands) used ~3 KB in
         * fangya; keep the margin and watch the headroom log. */
        if (xTaskCreatePinnedToCore(producer_task, "producer", 12288, NULL,
                                    prio > 1 ? prio - 1 : 1, &s_prod.task, core) != pdPASS) {
            s_prod.failed = true;
            ESP_LOGW("producer", "not created; frames build on the render task");
            return false;
        }
        ESP_LOGI("producer", "core %d prio %u (render task: core %d affinity %d prio %u); internal free %u B",
                 (int)core, (unsigned)(prio > 1 ? prio - 1 : 1), (int)xPortGetCoreID(), (int)pinned,
                 (unsigned)prio, (unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT));
    }
    s_prod.fn = fn;
    s_prod.arg = arg;
    return xSemaphoreGive(s_prod.go) == pdTRUE;
}

/* producer.finished: true once per started job; blocks up to ms. */
bool producer_finished(void *user, uint32_t ms)
{
    (void)user;
    return xSemaphoreTake(s_prod.done, pdMS_TO_TICKS(ms)) == pdTRUE;
}

/* At app init, before starting the GSP app adapter:
 *
 *   s_prod.go = xSemaphoreCreateBinary(); s_prod.done = xSemaphoreCreateBinary();
 *   if (s_prod.go && s_prod.done) {
 *       // poll every 8 ms, block up to 40 ms for a build in flight; the app still
 *       // steps at most every period_ms (33 in fangya)
 *       const fy_gsp_producer_t prod = {producer_start, producer_finished, NULL, 8, 40};
 *       err = fy_gsp_app_start_producer(&view, ui, bind, app, stage, clock, NULL, 33, &prod);
 *   } else {
 *       err = fy_gsp_app_start(&view, ui, bind, app, stage, clock, NULL, 33);
 *   }
 *
 * And the band worker: if a dispatch function creates it lazily with the caller's priority
 * and "the other core", check which task calls it first (in fangya: app_main during the
 * initial full prepare, priority 1, so the worker ran at priority 1 on core 1).
 */
