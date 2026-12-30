// SPDX-License-Identifier: Apache-2.0
#pragma once
/* Legacy app-local overrides for maintenance only. New device controls use
 * the supported system adapter, never these private persistence helpers. */
#include "idea_ui.h"
#include "nvs.h"

/* Initialize both partitions independently. Never erase either on failure. */
static inline esp_err_t idea_system_language(idea_lang_t *lang)
{
    nvs_handle_t h;
    esp_err_t err = nvs_open_from_partition("sysmeta", "vibe_prefs", NVS_READONLY, &h);
    if (err != ESP_OK) return err;
    uint32_t raw;
    err = nvs_get_u32(h, "lang", &raw);
    nvs_close(h);
    if (err != ESP_OK) return err;
    if (raw != IDEA_EN && raw != IDEA_ZH) return ESP_ERR_NVS_NOT_FOUND;
    *lang = (idea_lang_t)raw;
    return ESP_OK;
}

/* On a storage error the caller can still render *lang and report the error. */
static inline esp_err_t idea_language_read(const char *app_ns, idea_lang_t fallback,
                                           idea_lang_t *lang, bool *overridden)
{
    if (!app_ns || !*app_ns || !lang || !overridden ||
        (fallback != IDEA_EN && fallback != IDEA_ZH)) return ESP_ERR_INVALID_ARG;
    *lang = fallback;
    *overridden = false;
    nvs_handle_t h;
    esp_err_t err = nvs_open(app_ns, NVS_READONLY, &h);
    if (err == ESP_OK) {
        uint32_t raw;
        err = nvs_get_u32(h, "lang", &raw);
        nvs_close(h);
        if (err == ESP_OK && (raw == IDEA_EN || raw == IDEA_ZH)) {
            *lang = (idea_lang_t)raw;
            *overridden = true;
            return ESP_OK;
        }
    }
    esp_err_t system_err = idea_system_language(lang);
    if (err != ESP_OK && err != ESP_ERR_NVS_NOT_FOUND) return err;
    return system_err == ESP_ERR_NVS_NOT_FOUND ? ESP_OK : system_err;
}

/* Selecting the system language resumes following future system changes.
 * If sysmeta is missing or unreadable, never erase sysmeta; persist the user's
 * explicit app override into the healthy default NVS partition instead. */
static inline esp_err_t idea_language_write(const char *app_ns, idea_lang_t lang)
{
    if (!app_ns || !*app_ns || (lang != IDEA_EN && lang != IDEA_ZH)) return ESP_ERR_INVALID_ARG;
    idea_lang_t system_lang = lang;
    esp_err_t sys_err = idea_system_language(&system_lang);
    const bool follow = (sys_err == ESP_OK) && (lang == system_lang);
    nvs_handle_t h;
    esp_err_t err = nvs_open(app_ns, NVS_READWRITE, &h);
    if (err != ESP_OK) return err;
    err = follow ? nvs_erase_key(h, "lang") : nvs_set_u32(h, "lang", (uint32_t)lang);
    if (err == ESP_OK) err = nvs_commit(h);
    else if (follow && err == ESP_ERR_NVS_NOT_FOUND) err = ESP_OK;
    nvs_close(h);
    return err;
}

/* Read app-owned volume (0..100) from the app's own default NVS namespace.
 * Strictly read-only: missing or out-of-range keys return fallback without writing NVS. */
static inline esp_err_t idea_volume_read(const char *app_ns, uint32_t fallback, uint32_t *volume)
{
    if (!app_ns || !*app_ns || !volume || fallback > 100) return ESP_ERR_INVALID_ARG;
    *volume = fallback;
    nvs_handle_t h;
    esp_err_t err = nvs_open(app_ns, NVS_READONLY, &h);
    if (err == ESP_ERR_NVS_NOT_FOUND) return ESP_OK;
    if (err != ESP_OK) return err;
    uint32_t raw = 0;
    err = nvs_get_u32(h, "volume", &raw);
    nvs_close(h);
    if (err == ESP_ERR_NVS_NOT_FOUND) return ESP_OK;
    if (err != ESP_OK) return err;
    if (raw <= 100) *volume = raw;
    return ESP_OK;
}

/* Persist an explicit user volume selection (0..100) into the app's own NVS namespace. */
static inline esp_err_t idea_volume_write(const char *app_ns, uint32_t volume)
{
    if (!app_ns || !*app_ns || volume > 100) return ESP_ERR_INVALID_ARG;
    nvs_handle_t h;
    esp_err_t err = nvs_open(app_ns, NVS_READWRITE, &h);
    if (err != ESP_OK) return err;
    err = nvs_set_u32(h, "volume", volume);
    if (err == ESP_OK) err = nvs_commit(h);
    nvs_close(h);
    return err;
}
