// SPDX-License-Identifier: Apache-2.0
#pragma once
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

/* Selecting the system language resumes following future system changes. */
static inline esp_err_t idea_language_write(const char *app_ns, idea_lang_t lang)
{
    if (!app_ns || !*app_ns || (lang != IDEA_EN && lang != IDEA_ZH)) return ESP_ERR_INVALID_ARG;
    idea_lang_t system_lang;
    esp_err_t err = idea_system_language(&system_lang);
    if (err != ESP_OK && err != ESP_ERR_NVS_NOT_FOUND) return err;
    const bool follow = err == ESP_OK && lang == system_lang;
    nvs_handle_t h;
    err = nvs_open(app_ns, NVS_READWRITE, &h);
    if (err != ESP_OK) return err;
    err = follow ? nvs_erase_key(h, "lang") : nvs_set_u32(h, "lang", (uint32_t)lang);
    if (err == ESP_OK) err = nvs_commit(h);
    else if (follow && err == ESP_ERR_NVS_NOT_FOUND) err = ESP_OK;
    nvs_close(h);
    return err;
}

/* Only call if the app uses device volume and no platform layer owns it.
 * On errors the caller may use the fallback while logging the failure. */
static inline esp_err_t idea_volume_read(uint32_t *volume)
{
    if (!volume) return ESP_ERR_INVALID_ARG;
    *volume = 80;
    nvs_handle_t h;
    esp_err_t err = nvs_open("device_prefs", NVS_READWRITE, &h);
    if (err != ESP_OK) return err;
    uint32_t raw = 0;
    err = nvs_get_u32(h, "volume", &raw);
    if (err == ESP_ERR_NVS_NOT_FOUND || (err == ESP_OK && raw > 100)) {
        err = nvs_set_u32(h, "volume", *volume);
        if (err == ESP_OK) err = nvs_commit(h);
    } else if (err == ESP_OK) {
        *volume = raw;
    }
    nvs_close(h);
    return err;
}

