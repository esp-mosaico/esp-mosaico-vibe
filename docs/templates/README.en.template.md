| Supported Targets | ESP32-S31 |
| ----------------- | --------- |

# {{APP_NAME}}

* [中文版](./README_CN.md)

{{SUMMARY}}

## Compatibility and versions

| Item | Value |
| --- | --- |
| Hardware and board count | ESP-Mosaico (ESP32-S31, 16 MB Flash, 480×480 R60 touch display); {{SINGLE_BOARD_OR_MULTI_TILE_COUNT}} |
| App version | v{{VERSION}} |
| Vibe Mode dev/tested version | {{TESTED_VIBE_MODE_VERSION_AND_MINIMUM_RECOVERY_VERSION}} |
| Engine and component stack | {{ENGINE_AND_KEY_BSP_OR_ECOSYSTEM_COMPONENTS}} |
| In-app UI language | {{IN_APP_UI_LANGUAGE}} |

## Peripherals and hardware

| Category | Module or peripheral | Requirement | Connection and fallback |
| --- | --- | --- | --- |
| Onboard | {{ONBOARD_PERIPHERALS_OR_BASE_ONLY}} | {{REQUIRED_OR_OPTIONAL}} | {{NOTES}} |
| Expansion slot | {{EXPANSION_MODULES_OR_NONE}} | {{REQUIRED_OPTIONAL_OR_NONE}} | {{SLOT_AND_MISSING_MODULE_FALLBACK}} |
| External accessories | {{EXTERNAL_ACCESSORIES_OR_NONE}} | {{REQUIRED_OPTIONAL_OR_NONE}} | {{WIRING_POWER_OR_DEMO_FALLBACK}} |

## Required configuration and data

| Item | Requirement |
| --- | --- |
| Network and offline behavior | {{OFFLINE_READY_OR_WIFI_SETUP_AND_FALLBACK}} |
| Reused Vibe Mode settings | {{REUSED_VIBE_SETTINGS_OR_NONE}} |
| External services and keys | {{NONE_OR_SERVICE_API_KEY_COST_AND_DEMO_MODE}} |
| Data and privacy | {{LOCAL_ONLY_OR_EXTERNAL_DATA_FLOW_AND_NON_MEDICAL_NOTE}} |
| App and hardware settings | {{NONE_OR_CALIBRATION_NAND_FILES_AND_SETTINGS}} |
| USB transport behavior | {{STANDARD_ESP_IRIS_OR_USB_OTG_TAKEOVER_AND_EXIT}} |

## Quick start and controls

{{CONTROLS_AND_FIRST_LAUNCH_FLOW}}

**Return to Vibe Mode**: {{VERIFIED_RETURN_TO_VIBE_MODE}}

## Build and preview (developers)

<!-- If distributing a source archive, document the matching esp-mosaico-vibe and ESP-IDF revisions, target unpacked path, and keep dependency resolution/build, PC preview, and device install in working order using verified CLI commands. -->
- **Workspace placement**: {{Place or unpack this project under `<esp-mosaico-vibe>/projects/<app>/` using the matching esp-mosaico-vibe and pinned ESP-IDF versions}}
- **Resolve dependencies / build firmware**: source the pinned ESP-IDF environment (`source "$IDF_PATH/export.sh"`), then inside the project directory run `idf.py --preview set-target esp32s31 && idf.py --preview build` (for simulator-only first run, `idf.py --preview -D IDF_TARGET=esp32s31 reconfigure` resolves `espressif/esp-gsp`)
- **PC simulator preview** (after `reconfigure` or build): `python mosaico.py project sim --project projects/{{APP_DIR}} --interactive` (or `python mosaico.py game sim --project projects/{{APP_DIR}}` for Raylib games)
- **Device installation**: `python mosaico.py iris system-update --project projects/{{APP_DIR}}`

## Demo media

{{Identify device or native simulator, version, and actual UI language}}

<!-- Keep the same states as README_CN.md. Adapt action.png to the real state.
     Use authentic English captures when available. For a different UI language
     use the actual locale directory and identify the fallback in the caption. -->
![Home screen](preview/en/home.png)

![Main action](preview/en/action.png)

- Demo video: {{CURRENT_VERSION_SINGLE_LANGUAGE_16_9_MP4_NOTES}}

## Credits and permissions

<!-- Replace each marker using verified information. Remove inapplicable lines.
     Link only to files and repositories that exist. Keep private evidence offline. -->
- Original work and adaptation — {{ORIGINAL_AUTHOR_SOURCE_AND_CHANGES}}
- Code — {{CODE_OWNER_AND_ACTUAL_LICENSE_OR_USAGE_TERMS}}
- Artwork and screenshots — {{IMAGE_CREDITS_AND_TERMS}}
- Fonts — {{FONT_CREDITS_AND_TERMS}}
- Audio — {{AUDIO_CREDITS_AND_TERMS}}
- Third-party components — {{COMPONENT_NOTICES_OR_LINK}}
