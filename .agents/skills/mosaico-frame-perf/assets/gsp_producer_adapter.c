/* SPDX-License-Identifier: MIT
 * TEMPLATE: the GSP-adapter side of "build frames off the render task".
 * Everything here runs on the GSP render task except build_job(), which runs on the
 * producer task (producer_runner.c). Adapt the app_* / stage_* calls to your app.
 *
 * Contract with the stage (see references/pipeline.md §2):
 *   app_stage_build()  touches nothing app_stage_render_region() (the draw callback) reads;
 *   app_stage_commit() rewrites exactly that, so it runs here, between draws;
 *   build / commit / abort never overlap (build_busy + the producer's semaphores).
 *
 * Sleep / power-management contract (see docs/hardware-integration.md):
 *   valid_sleep_serial is published ONLY after the frame has been committed and queued for
 *   present (never before an async build finishes). Before entering Light Sleep, the power
 *   owner must still verify: app allows sleep + !build_busy + last frame presented +
 *   LCD DMA drained + peripherals ready for sleep.
 */
#include "esp_gsp.h"
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>

typedef void (*app_gsp_job_fn)(void *);
typedef struct {
    bool (*start)(void *user, app_gsp_job_fn fn, void *arg);  /* false = build inline      */
    bool (*finished)(void *user, uint32_t timeout_ms);       /* true once per started job */
    void *user;
    uint32_t poll_ms;  /* GSP timer period while producing, 8..period_ms              */
    uint32_t wait_ms;  /* a tick blocks this long for the build in flight (40)        */
} app_gsp_producer_t;

/* Fields added to the adapter struct (app_gsp_app_t):
 *   app_gsp_producer_t producer; app_view_t building; int build_result; bool build_busy;
 *   uint64_t step_us; uint32_t frames;
 */

static void build_job(void *arg)                         /* producer task */
{
    app_gsp_app_t *v = arg;
    v->build_result = (int)app_stage_build(v->stage, &v->building, false);
}

/* Render task only. Implement retry() in the app to return true only when
 * every pending dirty region is accepted, including the no-damage case.
 * Retain rejected regions for retry. Acceptance is not DMA completion. */
static void queue_frame(app_gsp_app_t *v, const app_view_t *view)
{
    app_damage_merge(&v->pending, app_stage_damage(v->stage));
    if (!retry(v)) {
        atomic_store(&v->valid_sleep_serial, 0);
        v->errors++;
        return;
    }
    atomic_store(&v->valid_sleep_serial, view->device.ready_serial);
}

/* Render task, once the build of v->building has returned. */
static void collect(app_gsp_app_t *v)
{
    const app_stage_build_t r = (app_stage_build_t)v->build_result;
    if (r == APP_STAGE_BUILD_READY) {
        app_stage_commit(v->stage, &v->building);
    } else if (r != APP_STAGE_BUILD_UNCHANGED) {
        /* Like a failed synchronous prepare: invalidate nothing until a later frame is
         * valid, and withdraw what was published with this view (e.g. sleep-ready). */
        if (r == APP_STAGE_BUILD_FAILED) app_stage_abort(v->stage);
        atomic_store(&v->valid_sleep_serial, 0);
        v->errors++;
        app_damage_all(&v->pending);
        return;
    }
    v->frames++;
    queue_frame(v, &v->building);
}

static void tick(esp_gsp_handle_t ui, void *ctx)
{
    (void)ui;
    app_gsp_app_t *v = ctx;
    if (!v || atomic_load(&v->stopping)) return;
    if (v->producer.start) {
        if (v->build_busy) {
            /* Block rather than poll: wakes the moment the build ends. Returning lets the
             * render loop poll input and do GSP work; the next tick waits again. */
            if (!v->producer.finished(v->producer.user, v->producer.wait_ms)) return;
            v->build_busy = false;
            collect(v);
            /* device builds: print the 5 s perf window here (producer idle) */
        }
        /* The timer now polls faster than the app should step; keep the authored period. */
        const uint64_t t = v->clock(v->clock_ctx);
        if (t >= v->last_us && t - v->last_us < v->step_us) return;
    }

    /* ---- step the app exactly as the synchronous tick did ---- */
    atomic_store(&v->valid_sleep_serial, 0);
    uint64_t now = v->clock(v->clock_ctx);
    uint64_t us = now - v->last_us;
    v->last_us = now;
    if (us > 250000) { /* resynchronise, cancel a held touch -- unchanged */ us = 250000; }
    app_device_clock(v->app, now);
    consume_commands(v);                                  /* queued commands, IMU, device events */
    app_view_t state;
    if (!app_advance(v->app, (uint32_t)us) || !app_view(v->app, &state)) {
        v->errors++; app_damage_all(&v->pending); return;
    }

    if (v->producer.start) {
        if (!app_stage_view_valid(&state)) { v->errors++; app_damage_all(&v->pending); publish_effects(v); return; }
        /* Do NOT publish valid_sleep_serial before the async frame finishes and commits in collect(). */
        publish_effects(v);
        v->ticks++;
        v->building = state;                              /* a COPY: no pointers into app memory */
        if (v->producer.start(v->producer.user, build_job, v)) v->build_busy = true;
        else { build_job(v); collect(v); }                /* no producer: same result, inline */
        return;
    }

    /* ---- synchronous path, unchanged (host tests and the fallback use it) ---- */
    if (!app_stage_prepare(v->stage, &state, false)) { v->errors++; app_damage_all(&v->pending); publish_effects(v); return; }
    queue_frame(v, &state);
    publish_effects(v);
    v->ticks++;
}

esp_gsp_err_t app_gsp_app_start_producer(app_gsp_app_t *v, esp_gsp_handle_t ui, uint16_t bind, app_t *app,
                                        stage_t *stage, clock_fn clock, void *clock_ctx,
                                        uint32_t period_ms, const app_gsp_producer_t *producer)
{
    if (producer && (!producer->start || !producer->finished || producer->poll_ms < 8 ||
                     producer->poll_ms > period_ms || producer->wait_ms > 1000))
        return ESP_GSP_ERR_INVALID_ARG;
    /* ... the original start: first full prepare, memset, queues, clock ... */
    if (producer) {
        v->producer = *producer;
        /* A poll tick lands up to poll_ms after the period ends; aim half a poll early. */
        v->step_us = (uint64_t)period_ms * 1000 - (uint64_t)producer->poll_ms * 500;
    }
    /* ... draw callback, pointer observer ... */
    v->timer = esp_gsp_timer_create(ui, producer ? producer->poll_ms : period_ms, tick, v);
    /* ... */
    return ESP_GSP_OK;
}

esp_gsp_err_t app_gsp_app_stop(app_gsp_app_t *v, uint32_t ms)
{
    /* stopping -> timer delete -> observers -> canvas stop -> flush (retires the timer) */
    /* ... original steps; each returns its error for the caller to retry ... */
    /* A build still running uses the stage the caller is about to release. */
    if (v->build_busy) {
        if (!v->producer.finished(v->producer.user, ms)) return ESP_GSP_ERR_TIMEOUT;
        v->build_busy = false;
    }
    atomic_store(&v->valid_sleep_serial, 0);
    /* ... cancel a held touch, mark not live ... */
    return ESP_GSP_OK;
}
