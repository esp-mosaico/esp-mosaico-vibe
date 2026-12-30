// SPDX-License-Identifier: Apache-2.0
#include <assert.h>
#include <string.h>
#include "idea_prefs.h"

enum { APP = 1, SYSTEM, STORAGE_ERROR };
static uint32_t app_lang, app_volume, system_language;
static bool has_app_volume;
static int writes;
static bool offline, sys_offline;

esp_err_t nvs_open(const char *name, int mode, nvs_handle_t *h)
{
    assert(!strcmp(name, "demo"));
    if (offline) return STORAGE_ERROR;
    *h = APP;
    return mode == NVS_READONLY && !app_lang && !has_app_volume ? ESP_ERR_NVS_NOT_FOUND : ESP_OK;
}

esp_err_t nvs_open_from_partition(const char *part, const char *name, int mode, nvs_handle_t *h)
{
    assert(!strcmp(part, "sysmeta") && !strcmp(name, "vibe_prefs") && mode == NVS_READONLY);
    if (sys_offline) return STORAGE_ERROR;
    *h = SYSTEM;
    return ESP_OK;
}

esp_err_t nvs_get_u32(nvs_handle_t h, const char *key, uint32_t *value)
{
    if (!strcmp(key, "lang")) {
        *value = h == SYSTEM ? system_language : app_lang;
        return *value ? ESP_OK : ESP_ERR_NVS_NOT_FOUND;
    }
    if (!strcmp(key, "volume")) {
        assert(h == APP);
        if (!has_app_volume) return ESP_ERR_NVS_NOT_FOUND;
        *value = app_volume;
        return ESP_OK;
    }
    assert(0 && "unexpected key");
    return ESP_ERR_NVS_NOT_FOUND;
}

esp_err_t nvs_set_u32(nvs_handle_t h, const char *key, uint32_t value)
{
    assert(h == APP);
    if (!strcmp(key, "lang")) {
        app_lang = value;
        return ESP_OK;
    }
    if (!strcmp(key, "volume")) {
        app_volume = value;
        has_app_volume = true;
        return ESP_OK;
    }
    assert(0 && "unexpected key");
    return ESP_ERR_INVALID_ARG;
}

esp_err_t nvs_erase_key(nvs_handle_t h, const char *key)
{
    assert(h == APP && !strcmp(key, "lang"));
    app_lang = 0;
    return ESP_OK;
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
    uint32_t vol = 0;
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
    assert(idea_language_write("demo", IDEA_ZH) == ESP_OK && !app_lang);
    /* sysmeta unreadable must not block explicit app language save into healthy default NVS. */
    sys_offline = true;
    assert(idea_language_write("demo", IDEA_EN) == ESP_OK && app_lang == IDEA_EN);
    assert(idea_language_read("demo", IDEA_ZH, &lang, &override) == ESP_OK);
    assert(override && lang == IDEA_EN);
    sys_offline = false;
    assert(idea_language_write("demo", IDEA_ZH) == ESP_OK && !app_lang);
    /* Volume read is strictly read-only and app-namespaced; persistence requires idea_volume_write. */
    int writes_before = writes;
    assert(idea_volume_read("demo", 80, &vol) == ESP_OK && vol == 80 && writes == writes_before);
    assert(idea_volume_write("demo", 65) == ESP_OK && writes == writes_before + 1);
    assert(idea_volume_read("demo", 80, &vol) == ESP_OK && vol == 65);
    assert(idea_volume_write("demo", 101) == ESP_ERR_INVALID_ARG);
    /* Default NVS offline still falls back cleanly to system language while reporting STORAGE_ERROR. */
    offline = true;
    assert(idea_language_read("demo", IDEA_EN, &lang, &override) == STORAGE_ERROR);
    assert(!override && lang == IDEA_ZH);
}
