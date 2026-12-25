// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <stdint.h>

typedef int esp_err_t;
typedef int nvs_handle_t;
enum { ESP_OK, ESP_ERR_INVALID_ARG, ESP_ERR_NVS_NOT_FOUND, NVS_READONLY, NVS_READWRITE };

esp_err_t nvs_open(const char *, int, nvs_handle_t *);
esp_err_t nvs_open_from_partition(const char *, const char *, int, nvs_handle_t *);
esp_err_t nvs_get_u32(nvs_handle_t, const char *, uint32_t *);
esp_err_t nvs_set_u32(nvs_handle_t, const char *, uint32_t);
esp_err_t nvs_erase_key(nvs_handle_t, const char *);
esp_err_t nvs_commit(nvs_handle_t);
void nvs_close(nvs_handle_t);
