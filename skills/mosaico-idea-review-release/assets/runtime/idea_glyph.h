// SPDX-License-Identifier: Apache-2.0
#pragma once
#include "raylib_lite_raylib.h"
#include "raylib_lite_2d.h"

typedef struct {
    uint32_t code;
    int size, advance, left, top;
    uint32_t frame;
} idea_glyph_t;

/* Pass one decoded Unicode scalar. Caller handles fallback and line layout.
 * Include assets_ids.h before including glyphs.inc inside an array initializer. */
static inline int idea_draw_glyph(raylib_lite_atlas_t atlas, const idea_glyph_t *table,
                                  int count, uint32_t code, int size, int x, int baseline,
                                  Color color, bool paint)
{
    for (int i = 0; i < count; i++) {
        const idea_glyph_t *g = table + i;
        if (g->code != code || g->size != size) continue;
        if (paint) {
            const raylib_lite_sprite_frame_t *f = raylib_lite_atlas_get_frame(atlas, g->frame);
            if (!f) return -1;
            Rectangle dst = {(float)(x + g->left), (float)(baseline + g->top),
                             f->source.width, f->source.height};
            DrawTexturePro(atlas.texture, f->source, dst, (Vector2){0, 0}, 0, color);
        }
        return g->advance;
    }
    return -1;
}

