// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <stdbool.h>
#include <stdint.h>

/* Call once per input tick, after board-specific polarity conversion.
 * Suppress a key held at startup. One event on a debounced short release.
 * Timestamps are monotonic milliseconds. Intervals must be below 2^31. */
typedef struct {
    uint32_t changed, pressed;
    bool seen, raw, stable, armed, expired;
} idea_key_t;

static inline bool idea_short_press(idea_key_t *key, bool down, uint32_t now,
                                    uint32_t debounce, uint32_t minimum, uint32_t maximum)
{
    if (!key->seen) {
        key->seen = true;
        key->stable = key->raw = down;
        key->changed = now;
        return false;
    }
    if (key->raw != down) {
        key->raw = down;
        key->changed = now;
    }
    if (key->stable && down && now - key->pressed > maximum) key->expired = true;
    if (now - key->changed < debounce) return false;
    if (key->stable == down) {
        if (!down) key->armed = true;
        return false;
    }
    key->stable = down;
    if (down) {
        key->expired = false;
        key->pressed = key->changed;
        return false;
    }
    uint32_t duration = key->changed - key->pressed;
    bool fire = key->armed && !key->expired && duration >= minimum && duration <= maximum;
    key->armed = true;
    return fire;
}

typedef enum { IDEA_EN = 1, IDEA_ZH = 2 } idea_lang_t;
typedef enum { IDEA_INVALID, IDEA_RETRY, IDEA_UNCHANGED, IDEA_APPLIED } idea_choice_t;

/* The application owns its scene, clocks and inputs. Call on the UI thread.
 * Stage must leave the old UI recoverable. Discard handles partial staging.
 * Publish must not allocate or fail. Save reports success only after commit. */
typedef struct {
    bool (*stage)(void *, idea_lang_t);
    bool (*save)(void *, idea_lang_t);
    void (*discard)(void *);
    void (*publish)(void *, idea_lang_t);
} idea_locale_ops_t;

static inline idea_choice_t idea_choose(idea_lang_t *current, idea_lang_t next,
                                        bool persisted, const idea_locale_ops_t *ops, void *ctx)
{
    if (!current || !ops || !ops->save || (next != IDEA_EN && next != IDEA_ZH))
        return IDEA_INVALID;
    if (*current == next)
        return !persisted || ops->save(ctx, next) ? IDEA_UNCHANGED : IDEA_RETRY;
    if (!ops->stage || !ops->discard || !ops->publish) return IDEA_INVALID;
    if (!ops->stage(ctx, next) || !ops->save(ctx, next)) {
        ops->discard(ctx);
        return IDEA_RETRY;
    }
    *current = next;
    ops->publish(ctx, next);
    return IDEA_APPLIED;
}

