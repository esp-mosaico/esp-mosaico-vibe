// SPDX-License-Identifier: Apache-2.0
#include <assert.h>
#include <string.h>
#include "idea_prefs.h"

enum { APP = 1, SYSTEM, STORAGE_ERROR };
static uint32_t app, system_language;
static int writes;
static bool offline;

esp_err_t nvs_open(const char *name, int mode, nvs_handle_t *h)
{
    assert(!strcmp(name, "demo"));
    if (offline) return STORAGE_ERROR;
    *h = APP;
    return mode == NVS_READONLY && !app ? ESP_ERR_NVS_NOT_FOUND : ESP_OK;
}

esp_err_t nvs_open_from_partition(const char *part, const char *name, int mode, nvs_handle_t *h)
{
    assert(!strcmp(part, "sysmeta") && !strcmp(name, "vibe_prefs") && mode == NVS_READONLY);
    *h = SYSTEM;
    return ESP_OK;
}

esp_err_t nvs_get_u32(nvs_handle_t h, const char *key, uint32_t *value)
{
    assert(!strcmp(key, "lang"));
    *value = h == SYSTEM ? system_language : app;
    return *value ? ESP_OK : ESP_ERR_NVS_NOT_FOUND;
}

esp_err_t nvs_set_u32(nvs_handle_t h, const char *key, uint32_t value)
{
    assert(h == APP && !strcmp(key, "lang"));
    app = value;
    return ESP_OK;
}

esp_err_t nvs_erase_key(nvs_handle_t h, const char *key)
{
    return nvs_set_u32(h, key, 0);
}

esp_err_t nvs_commit(nvs_handle_t h)
{
    assert(h == APP);
    writes++;
    return ESP_OK;
}

void nvs_close(nvs_handle_t h) { assert(h == SYSTEM || h == APP); }

static bool save(void *ctx, idea_lang_t lang)
{
    return idea_language_write(ctx, lang) == ESP_OK;
}

int main(void)
{
    bool override;
    idea_lang_t lang;
    idea_locale_ops_t ops = {.save = save};
    assert(idea_language_read("demo", IDEA_EN, &lang, &override) == ESP_OK);
    assert(!override && lang == IDEA_EN);
    system_language = IDEA_ZH;
    assert(idea_language_read("demo", IDEA_EN, &lang, &override) == ESP_OK);
    assert(!override && lang == IDEA_ZH);
    assert(idea_choose(&lang, lang, override, &ops, "demo") == IDEA_UNCHANGED && !writes);
    assert(idea_language_write("demo", IDEA_EN) == ESP_OK);
    assert(idea_language_read("demo", IDEA_ZH, &lang, &override) == ESP_OK);
    assert(override && lang == IDEA_EN && system_language == IDEA_ZH);
    assert(idea_language_write("demo", IDEA_ZH) == ESP_OK && !app);
    offline = true;
    assert(idea_language_read("demo", IDEA_EN, &lang, &override) == STORAGE_ERROR);
    assert(!override && lang == IDEA_ZH);
}
