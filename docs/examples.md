# Application examples

[简体中文](examples_CN.md) · [Pinned references](README.md#upstream-references)

| Goal | Start here |
| --- | --- |
| A minimal GSP app with device configuration | [Create Hello World](project-init.md) with `python mosaico.py project init my_app` |
| A full application with sensors, display and sleep | [Hello Mosaico](README.md#upstream-references), maintained as a separate Idea |
| A game using a native host preview | [Game guide](game-development.md) |
| Peripheral wiring and NAND storage | [BSP examples](README.md#upstream-references) |

For Hello Mosaico, check its own README and dependency revisions before building.
From the root of that separate repository, trace the sleep transition in `components/mosaico_power/factory_power.c` together with
`components/app_display/`. Compare display output under load and during idle before
reusing power settings. For connected apps, [reuse Vibe Mode Wi-Fi](vibe-settings.md).
Keep example assets and build outputs in the application's own repository.
