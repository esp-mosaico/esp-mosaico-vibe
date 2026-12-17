# ESP-Mosaico Release 需求与文档规范

> 协议原文见 `reference/ideas-file-release-protocol.md`；Schema 原文见 `schemas/`；起步模板见 `templates/`。

---

## 1. 先区分两类 Release

| 类型 | 交付目标 | 使用的 Skill / 入口 | 核心产物 |
| --- | --- | --- | --- |
| **A. 对外 IDEA + 开源发布（默认）** | `mosaico.ai`（生成 6 位安装码）+ GitHub 开源仓库 | `mosaico-ideas-release`（底层调用 `mosaico.py`） | 规范化 Git 仓库 + 单个离线校验过的 `release.zip`（内含 `.irisfw`、展示页与双语设备资源）+ 可选 GitHub Releases 伴侣软件 |

**核心原则**：**离线打包 ≠ 保存草稿 ≠ 提交审核 ≠ 公开发布**；四个状态必须严格区分汇报，未经明确授权不得提交审核或公开推送。

---

## 2. 三层 Manifest 与标准目录结构

对外发布涉及三份**职责完全分离**的 JSON，**禁止互相重复拷贝字段**，也**禁止在上传包里填写账号、APP ID、6 位安装码或 `release_id`**（均由云端生成）：

| 文件 | Schema | 角色 |
| --- | --- | --- |
| 仓库根目录 `mosaico-ideas.json` | `mosaico-ideas/project-release/1` | 作者编写的打包输入配置（不自动打进 ZIP） |
| 发布 `release.zip` 根 `manifest.json` | `mosaico-ideas/release/1` | 工具生成的不可变上传清单（网站元数据 + `.irisfw` 引用 + 双语设备集） |
| `.irisfw` 内 `manifest.json` | `esp-iris-system-update/0.2` | 固件版本（`release`）、芯片、Flash、分区表与写入计划的**唯一来源** |

### 推荐开源仓库目录结构

```text
my-idea/
├── LICENSE                         # [必填] 开源许可证（如 Apache-2.0）
├── THIRD_PARTY_LICENSES.md         # [条件必填] 静态链接 LGPL（如 libusb）或第三方音频/字体署名
├── README.md                       # [必填] 严格纯英文（GitHub 入口，使用 docs/images/en/ 封面）
├── README_CN.md                    # [推荐] 严格纯简中（与 README.md 互链，使用 website/covers/ 封面）
├── CHANGELOG.md                    # 英文更新日志（若有中文文档则配 CHANGELOG_CN.md）
├── CMakeLists.txt                  # project(<name> VERSION 0.1.0)
├── sdkconfig.defaults              # CONFIG_APP_PROJECT_VER="0.1.0"（与 CMake 一致）
├── partitions.csv                  # 保留 Vibe Mode 前缀，应用位于 0x210000
├── mosaico-ideas.json              # 发布打包配置（模板见 templates/mosaico-ideas.json）
├── main/                           # 应用入口（含 CMakeLists.txt、idf_component.yml）
├── components/                     # 复用组件（每组件含 CMakeLists.txt / idf_component.yml / README.md / include/*.h）
│   ├── README.md                   # 多组件（≥2）时提供索引
│   └── README_CN.md
├── device/                         # 设备端展示资源（不直接复用作网站封面）
│   ├── icon.svg                    # 可编辑矢量源
│   ├── icon.png                    # 64×64、8-bit RGBA、非交错 PNG（≤64 KiB）
│   └── NotoSansSC-Idea.otf         # 由完整 SIL OFL 1.1 字体 subset 出的中文字体子集
├── website/                        # mosaico.ai 展示页资源
│   ├── README.md                   # 严格单语（默认纯简中，无英文切换链接）
│   ├── CHANGELOG.md                # 可选，空则不要在 JSON 中声明
│   └── covers/                     # 纯中文封面图（1280×720 16:9，最多 9 张，仅静态单帧；视频放 gitignored dist/）
│       └── cover-hero.png
└── docs/
    ├── images/en/                  # 纯英文封面图（仅供根 README.md 使用）
    │   └── cover-hero.png
    └── build_CN.md                 # 其他子文档若被 README_CN.md 链接，配成对 *_CN.md
```

> **常见路径坑**：`mosaico-ideas.json` 里的路径相对**仓库根目录**（如 `website/covers/cover-hero.png`）；而 `website/README.md` 里的 Markdown 图片链接相对**`website/` 目录**（如 `![总览](covers/cover-hero.png)`）。

---

## 3. `mosaico-ideas.json` 字段规范与硬性限制

完整模板见 `templates/mosaico-ideas.json`（已通过 `mosaico-ideas.schema.json` 校验）。

### 3.1 `project`、`firmware`、`website`、`device` 字段

| 字段 | 必填 | 格式与限制 | 说明 |
| --- | --- | --- | --- |
| `schema` | 是 | 固定 `"mosaico-ideas/project-release/1"` | 不允许未知字段（`additionalProperties: false`） |
| `project.title` | 是 | 1–200 Unicode 字符 | **必须与主语言一致且纯单语**（如 `"USB 外设"`，禁止 `"USB 外设 · USB Device"`） |
| `project.content_type` | 否 | `"software"` / `"hardware"` | 缺省视为 `software` |
| `project.category_id` | 上传必填 | 正整数 | 从目标站 `GET /api/v1/categories?group=software`（或 `hardware`）实时查询，**严禁猜测**；PATCH 替换草稿时也必须带上 |
| `project.boards` | 否 | 0–2 个去重项：`camera` / `ethernet` / `battery` | 仅填网站展示用的扩展板类别 |
| `project.tags` | 否 | 0–20 个去重标签，每项 1–50 字符 | — |
| `project.external_links` | 否 | 0–10 项：`{label, url, platform}` | `label` 1–120 字符；`url` 1–2048 字符 `http(s)://`；`platform` 仅限 `github` / `oshwhub` / `makerworld` / `other` |
| `firmware` | 条件 | 相对 `.irisfw` 路径（也可由 `--bundle` 指定） | 例：`build/my_app-system-update.irisfw` |
| `website.readme` | 是 | 非空 UTF-8 Markdown，≤100,000 字符 / ≤400,000 字节 | — |
| `website.changelog` | 否 | 非空 UTF-8 Markdown，≤10,000 字符 / ≤40,000 字节 | **文件为空时省略该字段**，不可写内联文本 |
| `website.covers` | 否 | 0–9 张，每张 1 B–10 MiB，1–4096 px | 仅限**单帧静态** JPEG/PNG/GIF/WebP（禁 APNG/动图/视频）；数组顺序即展示顺序。演示视频不放此处，改走网页端图库上传 |
| `website.resources` | 否 | 0–100 项；图片 ≤10 MiB，其他 ≤20 MiB | 正文引用资源必须**显式声明**；已在 `covers`/`attachments` 声明的**不要重复**列入 |
| `website.attachments` | 否 | 0–20 项；图片 ≤10 MiB，其他 ≤20 MiB | 可下载附件，顺序即展示顺序；不可替代固件数据分区镜像 |
| `device.default_locale` | 是 | `"zh-CN"` 或 `"en"` | 缺省建议 `"zh-CN"` |
| `device.presentations` | 是 | **必须同时提供 `zh-CN` 和 `en`** | 不允许把中文直接标成 `en` 敷衍 |

> **已废弃字段**：**禁止**在 `mosaico-ideas.json` 中填写旧版 `categories` 或 `license`（但不要删除仓库根目录的 `LICENSE` 文件）。

### 3.2 设备端双语展示（`device.presentations.<locale>`）

支持两种互斥模式（同一语言**严禁混用**）：

- **`mode: "generate"`（默认推荐）**：
  - `name`（**必填**）：非空，≤128 UTF-8 字节，设备端排版区域 `328×84 px`（实际字形必须放得下）。
  - `font`（**必填**）：指向完整或覆盖全部字符的 SIL OFL 1.1 字体文件。
  - `description`（可选）：≤512 UTF-8 字节，设备端排版区域 `416×176 px`；唯一允许的控制字符是换行符。
  - `icon`（可选）：源图支持单帧 JPEG/PNG/GIF/WebP（≤10 MiB，≤4096 px）；打包器会等比缩放并居中垫透明底生成 `64×64` PNG。无图标可省略，不必放占位图。
- **`mode: "prebuilt"`（高级）**：
  - 仅填 `{"mode": "prebuilt", "display": "device/en/display.json"}`，同目录下放已生成的 MIFF/1 字体与可选 `icon.png`。工具原样校验，不做重排或修图。

### 3.3 路径、ZIP 与 `.irisfw` 硬性限制

| 检查项 | 硬性要求 |
| --- | --- |
| 路径规范 | 相对根目录 `/` 分隔，1–192 ASCII 字节，最多 4 段，每段 1–64 字节且匹配 `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`；禁止空格、`..`、反斜杠、`%` 编码、符号链接、ASCII 大小写冲突 |
| 外层 `release.zip` | 原始 ≤100 MiB；外层解压总计 ≤100 MiB；≤164 个普通文件（含根 `manifest.json`）；≤512 个 ZIP 条目；`manifest.json` 必须在 ZIP 根（**不能套 `release/` 顶层目录**）；仅 STORED/DEFLATED，禁加密/分卷/ZIP64 |
| ZIP 内固件文件名 | `ideas_release_tool.py package` **拒绝**裸 `firmware/app.irisfw`，自动改名为 `firmware/<slug>-v<version>.irisfw`（≤64 字符） |
| `.irisfw` 约束 | 单个 ≤32 MiB，解压总计 ≤32 MiB，≤16 个成员；**必须无签名**（无 `signature`/`manifest.sig`）；`ESP32-S31`（`chip_id=32`）；Flash 大小匹配真实硬件且为 4096 倍数（≤32 MiB） |
| 固件组件与分区 | 2–8 个组件，每个 ≤16 MiB，`flags` 为 0 或省略；第 1 个且唯一 `partition_table` 位于 `0x8000`（4096 B，ABI 2 / layout 5）；恰好 1 个 `application` 位于 `0x210000`；其余仅允许普通 `data` 分区。**严禁包含 bootloader、Vibe/recovery、sysmeta、identity、凭据或受保护 NVS**；建议保留模板默认 `nvs`（`0x200000` / `0x10000`）以兼容跨应用持久化（详见 `skills/mosaico-demo-port/references/storage-and-camera.md`） |
| 固件版本号 `release` | 1–64 ASCII 字符，首字符字母/数字，其余 `[A-Za-z0-9._+-]`；同应用**已发布**版本云端拒收（`409 VERSION_ALREADY_PUBLISHED`），必须改源码版本号重编，禁止手动篡改 ZIP manifest |
| 完整设备下载集 | 根清单 + 固件清单 + 中英双语资源总计 ≤32 MiB、≤32 个文件 |
| 单语展示资源集 | `display.json`（≤32 KiB）+ 1–2 个 MIFF/1 字体 + 可选图标，总计 ≤1 MiB（双语 ≤2 MiB） |
| 成品设备图标 | **精确 `64×64 px`**、**8-bit RGBA**（`color_type=6`）、**非交错**（`interlace=0`）、**非动画** PNG，1–65,536 字节（即 ≤64 KiB） |

---

## 4. ESP-IDF 开源仓库与文档语言纯度规范

遵循官方 `espressif/esp-idf` 约定，并由 `ideas_release_tool.py audit-repo` 自动拦截：

1. **严格单语分离（零混排）**：
   - 根 `README.md`：**纯英文**。顶部放 `| Supported Targets | ESP32-S31 |`，语言切换行用 `* [中文版](./README_CN.md)`；**除该切换链接外零中文字符**；配图使用 `docs/images/en/` 下的**纯英文封面**（禁止复用中文封面）。
   - 根 `README_CN.md`：**纯简体中文**。顶部放 `| 支持的芯片 | ESP32-S31 |`，语言切换行用 `* [English Version](./README.md)`；配图使用 `website/covers/` 下的**纯中文封面**；指向子文档时配套 `*_CN.md`（不要链到英文文档后加 `（英文）` 标签）。
   - 网站展示页（`mosaico-ideas.json` `project.title`、`website/README.md`、`website/CHANGELOG.md`）：保持主语言（通常 `zh-CN`）纯洁。**禁止**在中文 `website/README.md` 中放英文切换链接或第二份英文正文。
   - **禁止中英混排标题**：如 `# 复古打字机 · Typewriter`、`## 功能特性 (Features)`（允许常规技术专有名词与缩写，如 `ESP32-S31`、`USB-C`、`Wi-Fi`、`OLED`、`Vibe Mode`、`GitHub`）。
   - **禁止冗余英文括号注释**：如 `打字机（Typewriter）`、`设置（Settings）`（单篇中文文档 ≥3 处直接报 **ERROR**）。
   - **禁止装饰性 Emoji**：语言切换行禁用 `🌐`（**ERROR**），核心工程 Markdown 避免装饰性 Emoji（**WARNING**）。
2. **展示页正文必备内容**：
   - 首次发布：一句话简介、快速上手、核心功能、操控方式、硬件要求（**明确区分必需硬件与可选扩展板**）、许可证与素材署名、基于真实截图的图文说明、仅包含**实际执行过**的硬件/主机验证记录的更新日志。
   - 增量发布：说明用户可见变更与迁移路径；仅更新固件或源码链接时，复用已审核通过的文案、封面与配置。
3. **ESP-IDF 组件完整性与 C++ 兼容**：
   - `components/<name>/` 必备：`CMakeLists.txt`（缺即 **ERROR**）、`idf_component.yml`（含 `version`、`description`、`license`、`url`/`repository`、`targets` 及锁定依赖）、`README.md`。
   - 所有含函数声明的公共头文件（`components/*/include/*.h`）**必须**带 `#ifdef __cplusplus extern "C"` 保护（缺即 **ERROR**）。
   - 自有 `.c`/`.h` 文件头建议带 `SPDX-License-Identifier`（如 `Apache-2.0`）。
   - 组件数 ≥2 时提供 `components/README.md` 与 `components/README_CN.md`。
   - 若 `partitions.csv` 含 `ui_apps` 且 `main/CMakeLists.txt` 使用 `mosaico_gsp_add_ui_bundle`，在根 `CMakeLists.txt` 注册 `esptool_py_flash_to_partition(flash "ui_apps" "${CMAKE_BINARY_DIR}/ui_apps.bin")`，保证原生 `idf.py flash` 写入列表完整（日常工作区刷机仍统一走 `mosaico.py iris system-update`）。
4. **版本号与干净的公开历史**：
   - `CMakeLists.txt` 的 `project(<name> VERSION x.y.z)` 与 `sdkconfig.defaults` 的 `CONFIG_APP_PROJECT_VER="x.y.z"` **必须一致**（首次开源建议 `0.1.0` / `v0.1.0`）。
   - 首次公开推送前清理内部实验日志（`evidence/`）、旧代号、本地缓存（`.gateway/`、`build-test/`、`.codex-runs/`）及内部 remote。
5. **应用 UI 仅中文时的双语提示**：
   - `audit-repo` 会扫描应用实际 UI/源码字符串（`ui/`、`main/`、`components/`、`native/`、`firmware/`、`app/`、`design/`，自动跳过注释、`ESP_LOG*` 与测试目录，独立于 `mosaico-ideas.json` 中的 `device.presentations.en`）。
   - 若检测到**应用界面仅包含中文且无双语切换信号**（`ui_i18n.status == "chinese_only"`），会输出 **WARNING**；此时必须**明确提示用户考虑补充英文界面**（读取 `sysmeta/vibe_prefs` 的 `lang`，参考 `skills/mosaico-demo-port/references/i18n.md`），仅在用户确认后才以纯中文应用发布。
   - **禁止**把中文直接填进 `device.presentations.en` 的 `name` / `description`（直接报 **ERROR**）。

---

## 5. IP、字体、音频与开源许可证合规（强制）

| 类别 | 合规要求 | 禁止项 |
| --- | --- | --- |
| **字体**（不信文件名） | 核查二进制 OpenType/TrueType `name` 表；使用 `Inter`、`Archivo`、`Doto`、`Noto Sans CJK SC`、`LXGW WenKai` 等 **SIL OFL 1.1** 或 Bitstream/DejaVu；**必须附带完整 OFL 1.1 协议全文**（≥2000 字节，不可只放 URL）。若对含 Reserved Font Name（如思源黑体 `'Source'`）的字体做裁剪/修改，必须改 family 名或改用 `Noto Sans CJK SC` | 伪装重命名的系统/商用字体：`PingFang`、`Heiti SC/TC`、`SinoType`、`Apple Inc`、`Microsoft Corp`、`Monotype`、`Founder/方正`、`Hanyi/汉仪`、`华康`、`STHeiti`、`Songti`、`YaHei`、`SimSun`、`SimHei` |
| **音频 / 音效** | 所有 `.wav/.mp3/.ogg/.opus/.flac/.aac/.m4a/.mid` 必须在 README 或 `THIRD_PARTY_LICENSES.md` 写明来源：原创合成/录制、`CC0`（如 Kenney.nl）或规范署名的 `CC-BY` | `CC-BY-NC`、`CC-BY-ND`、游戏拆包、版权音乐、禁止商用的 TTS 音频 |
| **代码许可与静态链接** | 静态链接 `LGPL-2.1`（如 `libusb-1.0.a`）的宿主工具须开源源码与构建脚本（允许用户重链接），并在仓库、`.app`、`.dmg` 及 Release Notes 中附 `THIRD_PARTY_LICENSES.md` | 在 Apache-2.0 固件中混入 `GPL` / `AGPL` 代码片段 |
| **商标与商业 IP** | 项目名、标题、美术、音频必须原创或获明确授权 | 未授权的 `LEGO`、`Nintendo`、`Mario`、`Pokemon`、`Disney`、`PVZ`、`QQ Pet`、`Travel Frog`、`Minecraft`、`Tetris`、`Sanrio` 等 |
| **二进制、视频与宿主配套软件** | 自研桌面端（`.dmg` / `.zip`）发到 **GitHub Releases**，附 `SHA256SUMS.txt` 与 `THIRD_PARTY_LICENSES.md`；第三方 Windows 签名驱动直接链官方 CDN（如 `dl.espressif.com`）；演示视频放 `.gitignore` 覆盖的 `dist/` 或 `build/` 并通过网页端上传。并在 `mosaico-ideas.json` `external_links` 和各 README 顶部露出下载链接 | **严禁向 Git 提交** `.exe`、`.dmg`、`.pkg`、`.irisfw`、`.p12` 及 `.mp4`/`.mov`/`.webm`/`.mkv`/`.avi`/`.m4v`；严禁在许可不明时镜像重传第三方 `.exe` |

**macOS 伴侣应用补充**：编译 Universal（`arm64` + `x86_64`，autoconf 交叉编译加 `--disable-dependency-tracking`），静态链接第三方库（零 Homebrew 运行时 dylib；`otool -L` 校验用 `awk '/^\t/ {print $1}'` 而非 `tail -n +2`），打包 `.dmg`（含 `/Applications` 软链）+ `.zip`。无签名社区版需在文档写明 `xattr -dr com.apple.quarantine` 与录屏/辅助功能权限说明。GitHub Actions macOS runner 使用 `macos-latest`（`macos-14` 已退役）。

---

## 6. 封面、图标与字体视觉 QA 规范

1. **封面尺寸与来源**：推荐 16:9 `1280×720`，必须使用本版本**真实设备或模拟器原生 480×480 帧**，不得复用其他项目截图。
2. **中英封面严格分套**：
   - 中文封面放 `website/covers/`（中文屏幕 + 纯中文标题/标签，供 `website/README.md` 和 `README_CN.md`）。
   - 英文封面放 `docs/images/en/`（英文屏幕 + 纯英文文案，零中文字符，供根 `README.md`）。
   - **禁止**在一张封面上中英混拼。
3. **视觉与事实检查**：
   - 零文字裁切、零重叠、零缺字豆腐块、列右边缘对齐、边框留白均衡。
   - 所有胶囊标签/徽章文字对比度 **WCAG ≥ 4.5:1**。
   - **Pillow 踩坑**：`ImageDraw.Draw(rgba_img).rounded_rectangle(..., fill=(r,g,b,40))` 会直接覆盖 Alpha 而不混合；必须先画到透明 `RGBA` 图层再 `canvas.alpha_composite(overlay)`。
   - **图文事实一致**：覆盖文案中的数字/能力必须与截图画面像素一致（例如画面写 `64.0 MiB` 时，标签不能写 `32 MiB`）。
4. **字体子集化**：
   - `subset-font` 和封面渲染**必须**使用**完整的** SIL OFL 1.1 源字体（如完整 `NotoSansCJKsc-Medium.otf`），**禁止**拿 `ui/fonts/` 下已预裁剪的应用字体做二次裁剪。
   - 生成设备端展示字体：
     ```bash
     python3 "$TOOL" subset-font --project "$PROJECT" \
       --source-font "$OFL_FONT" --output "$PROJECT/device/NotoSansSC-Idea.otf"
     ```
5. **启动器图标**：保留矢量源 `device/icon.svg` 与 `64×64` 8-bit RGBA 非交错 PNG `device/icon.png`；若按 Vibe 图标语言绘制，使用 `mosaico-idea-icons` Skill 并执行 `render_icon.py idea.json --out ./out --sizes 64,108`，把 `<id>-64.png` 复制为 `device/icon.png`（`#202326` 底板、`#F0F2F1` 主体、橙/冰蓝/砂金单强调色）。
6. **演示视频规范（PC 模拟器动态录制，提交 IDEA 时提示用户）**：
   - **何时提示**：新建 IDEA 或发布重大 UI/功能更新（且尚无最新演示视频）时，提交前**必须提示用户通过 PC 模拟器录制动态演示视频**；仅固件小补丁或用户明确拒绝/确认旧视频仍准确时跳过。
   - **语言要求（有英文界面就尽量录英文）**：**只要该 IDEA 支持英文界面（纯英文或中英双语），提交的演示视频应尽可能全英文**——录制前先将应用切换到英文界面（如 `--lang en`、`sysmeta/vibe_prefs` `lang = 1` 或应用内切换），并让**屏幕 UI 与外部标题/副标题/事件胶囊全部保持纯英文**；**即使** `mosaico.ai` 展示页的 `default_locale` 是 `zh-CN`、静态封面是中文，也不应默认录中文视频。仅当**应用确实没有英文界面**（且用户确认暂不补充）或**用户明确要求中文视频**时，才录制纯中文视频；**禁止单帧内中英混排**（双语应用的英文视频中，允许用 1–2 秒短暂演示 `English ↔ 简体中文 → English` 实时切换）。
   - **必须体现真实动态与核心卖点（禁止静态截屏幻灯片）**：规划 4–8 个单焦点章节（典型时长 **20–50 秒**，1.0× 实时速率，等待路由与动画稳定后再触发下一步），展示真实交互动效与应用优势（如 3D 变形、滚动、实时曲线、相机前后翻折镜像、移动/色块识别、模块热插拔、低功耗切换等）；注意事件顺序（例如先做 RGB 色块识别再开补光，避免过曝洗淡蓝色）。优先用 **PC 模拟器**运行真实生产代码（`sim_bridge` RPC 或宿主 `.dylib` 定步长 `step_rgb24`，通过 mock/事件钩子注入翻折、色块、热插拔、IMU、按键等），避免实拍反光与人物意外入镜隐私风险。
   - **画幅与编码**：`1280×720`（16:9，匹配 `mosaico.ai` 播放器比例，避免黑边）@ `30 fps`，左/主区嵌 1:1 `480×480` 圆角边框画面（可配触控涟漪、实体键发光、硬件事件胶囊、分段进度条与 WCAG ≥ 4.5:1 纯单语文案）；**MP4（H.264 `libx264`，`-pix_fmt yuv420p`，`-crf 20`–`21`，`-movflags +faststart`）**，默认**无音轨**（若加配乐须确保原创/CC0/规范署名 CC-BY 或经确认的 AI 生成/授权音频）。
   - **平台限制与上传通道（严禁进 Git 或 ZIP）**：实测 `mosaico.ai` **客户端直接拒绝 `.gif`**（仅支持 `JPG / PNG / WebP` 图片与 `MP4 / WebM / MOV` 视频），且 CLI ZIP 的 `website.covers` 仅允许单帧静态图；MP4 体积通常比 GIF 小 4–5 倍且更清晰。成品保存在 `.gitignore` 覆盖的 `dist/<slug>-v<version>-demo.mp4`（或 `build/`），通过网页端编辑页「**图片**」图库（**添加图片/视频**）上传并拖至 **2 号位**（**1 号位保留静态封面**），保存草稿并刷新 Preview 核验 `16:9` 播放、时长、HTTP 206 拖动与 `.irisfw` 附件完好；**未经授权不得勾选合规声明或提交审核**。
   - **上传前关键帧视觉 QA**：导出抽帧拼图（如每章 3 帧或全片 24–32 帧），核对零超时/错点、无静止卡死章节、无裁切/缺字/低对比度、文案与画面像素事实一致、无隐私泄露。完整录制命令与流程见 `skills/mosaico-ideas-release/references/demo-video-guide.md`。

---

## 7. 特殊场景：接管 USB-C OTG 的应用

若应用在运行时占用板载高速 USB-C OTG（USB Device / USB Host），ESP-Iris 会在运行期间失效：

1. **文档强提示**：在 `README.md`、`README_CN.md` 和 `website/README.md` **顶部醒目位置**放置「返回 Vibe Mode」提示块，同时给出**应用内设置入口**与**硬件兜底**（关机/复位后**按住 AI 键开机**）。
2. **刷机验收**：`mosaico.py iris system-update` 写完 100% 重启后，因主机端无法看到 ESP-Iris，45 秒后退出并报 `outcome_unknown` 属**预期现象**。验收方式为：确认设备超过 45 秒健康窗口仍稳定枚举为目标 USB 类（未回滚 Vibe Mode），并通过实测功能验证。

---

## 8. 标准发布命令流与 `audit-repo` 速查

### 8.0 提交后、发布前：检查并更新 `esp-mosaico-vibe`（含 BSP）

提交应用代码后、执行打包与发布前，必须先检查 `esp-mosaico-vibe` 是否为上游最新，确保 `esp-mosaico-bsp`、`esp-mosaico-utils` 等依赖处于最新版本：

```bash
TOOL="$HOME/.agents/skills/mosaico-ideas-release/scripts/ideas_release_tool.py"
PROJECT="/path/to/my-idea"
VIBE="/path/to/esp-mosaico-vibe"

# 只读检查：默认 git fetch origin，校验 HEAD、所有已初始化 submodule 状态以及 AGENTS.md 固定 IDF SHA
python3 "$TOOL" check-vibe --project "$PROJECT" --workspace "$VIBE"
```

若 `check-vibe` 返回非零（退出码 `2`，落后上游或 submodule 漂移）：
1. 拉取最新 `esp-mosaico-vibe` 与子模块（若共享工作区正在被其他会话使用或有未提交改动，改用独立 `git worktree` / 新克隆；若项目用 `deps/esp-mosaico-vibe` 子模块锁定，则同步提交更新后的子模块指针）：
   ```bash
   git -C "$VIBE" pull --ff-only origin main
   git -C "$VIBE" submodule sync --recursive && git -C "$VIBE" submodule update --recursive
   ```
2. 核对新版 `vibe/AGENTS.md` 中的固定 `ESP-IDF` SHA；如有变更，先切换 `IDF_PATH`。
3. 如 `dependencies.lock` 锁定了旧路径/旧版本，先备份再重解依赖并 diff；删除 `build/sdkconfig`（**不要** `fullclean`）使新默认值生效；若 `ESP-GSP`/`GSPC` 升级，同步清理旧 `pc/` 缓存。
4. **重新完整编译固件并重新生成 `.irisfw`**（`system-update-bundle`），然后重跑 `inspect-fw`、`audit-repo` 与受影响的 Host/模拟器/实机验证（**严禁复用更新前编出的旧 `.irisfw`**）。
5. 仅在用户明确豁免（例如重发已冻结的历史版本）时才可跳过更新，并在发布说明中写明豁免原因及 `vibe` / `esp-mosaico-bsp` / `esp-mosaico-utils` / `ESP-IDF` 四个实际 SHA。

### 8.1 前置检查与打包

```bash
TOOL="$HOME/.agents/skills/mosaico-ideas-release/scripts/ideas_release_tool.py"
PROJECT="/path/to/my-idea"
VIBE="/path/to/esp-mosaico-vibe"
FIRMWARE="build/my_app-system-update.irisfw"

# 1. 检测兼容 Agent API（v0.3.0+）的 mosaico.py（若项目锁定的旧 CLI 不支持，不改动子模块）
python3 "$TOOL" detect-cli --project "$PROJECT" --workspace "$VIBE"

# 2. 审计开源仓库规范、语言纯度、版权/字体/音频、断链与外链可达性
python3 "$TOOL" audit-repo --project "$PROJECT" --check-urls

# 3. 校验已测 .irisfw（记录输出的 sha256 与 partition_table_sha256）
python3 "$TOOL" inspect-fw --project "$PROJECT" --bundle "$FIRMWARE"

# 4. 查询线上有效分类 ID，填入 mosaico-ideas.json 的 project.category_id
python3 "$TOOL" categories --server https://mosaico.ai --group software

# 5. 离线打包并校验（自动重命名 firmware/<slug>-v<version>.irisfw 并核对字节一致）
TESTED_SHA256="<步骤3记录的sha256>"
RELEASE_ZIP="$PROJECT/build/my-idea-v0.1.0-ideas.zip"
python3 "$TOOL" package --project "$PROJECT" --workspace "$VIBE" \
  --bundle "$FIRMWARE" --expect-sha256 "$TESTED_SHA256" --output "$RELEASE_ZIP"
```

### 8.2 核验账号并上传草稿

```bash
# 务必先核对 user_id，防止缓存 token 属于测试账号
python3 "$TOOL" account-status --project "$PROJECT" --workspace "$VIBE" --server https://mosaico.ai

# 如账号不对，先注销再登录（在 https://mosaico.ai/device 完成设备码授权）
# python3 "$VIBE/mosaico.py" account logout --server https://mosaico.ai
# python3 "$VIBE/mosaico.py" account login --server https://mosaico.ai

# 新建草稿（POST /api/v1/agent/projects）
python3 "$TOOL" upload --project "$PROJECT" --workspace "$VIBE" \
  --server https://mosaico.ai --package "$RELEASE_ZIP" --create --yes

# 或替换未提交审核的草稿（PATCH，使用 public_id，不是 6 位安装码）
# python3 "$TOOL" upload --project "$PROJECT" --workspace "$VIBE" \
#   --server https://mosaico.ai --package "$RELEASE_ZIP" --update "<PUBLIC_ID>" --yes
```

> **上传纪律**：`POST`/`PATCH` **无幂等性且不自动重试**。若网络超时或响应丢失，**先去网页查看是否已创建草稿**，严禁盲目重复 `--create`。

### 8.3 更新已发布的 IDEA & 发布后验收

- **编辑已发布项目**：不要走 Agent API 覆盖，在 `mosaico.ai` **My projects** 中以所有者/授权编辑者打开 **Edit**；上传已核对 SHA-256 的 `.irisfw` 并删除旧附件；在 **GitHub project link** 填入仓库地址；先保存草稿并重新打开核对，获授权后再点 **Submit for review**。
- **审核状态注意**：编辑页显示「更新审核中」时，列表页仍可能显示 `Published`，此时公开页与设备端仍下发旧版。
- **上线后验收**：确认公开页链接与 GitHub 链接有效；比对直接下载 `.irisfw` 的 SHA-256；验证设备端 6 位安装码对应 manifest 的版本、分区表与组件哈希。

### 8.4 `audit-repo` 阻断级别速查

- **ERROR（退出码 2，必须修复）**：缺 `README.md` / `LICENSE`；`README.md` 含多余中文或复用中文封面；`README`/`README_CN` 含 `🌐`；中文 `website/README.md` 含英文切换；`project.title` 或中文 H1–H3 标题中英混排；中文正文冗余英文括号 ≥3 处；`device.presentations.en` 含中文字符；`website.covers` 引用视频文件；组件缺 `CMakeLists.txt`；公共 `.h`（含 `include/` 子目录）有函数声明缺 `__cplusplus`；`CMakeLists.txt` 与 `sdkconfig.defaults` 版本不一致；相对链接或 `#anchor` 断链（已自动跳过代码块）；个人路径/内网域名/私钥泄露；Git 含 `.exe/.dmg/.pkg/.irisfw/.p12` 或 `.mp4/.mov/.webm/.mkv/.avi/.m4v`；商用/受限字体；`GPL`/`AGPL`/`CC-BY-NC`/`CC-BY-ND`；第三方商标命中；图标缺失、超 64 KiB、非 `64×64` 8-bit RGBA 非交错 PNG 或为 APNG 动图；`--check-urls` 外链不可达。
- **WARNING（建议修复）**：缺 `README_CN.md` 或双向互链；`README.md` 前 15 行缺 `Supported Targets` 表；`README_CN.md` 链英文子文档标 `（英文）`；中文正文冗余英文括号 1–2 处；核心文档含装饰性 Emoji；**应用 UI 仅中文且无双语切换信号**（`ui_i18n.status == "chinese_only"`，需提示用户考虑补充英文）；组件缺 `idf_component.yml` 必填字段或 `README.md`；自有 `.c/.h` 缺 `SPDX-License-Identifier`；`ui_apps` 未注册 `esptool_py_flash_to_partition`；字体许可不明 / RFN `'Source'` / 缺完整 OFL 文本；音频缺来源声明；静态 `libusb-1.0.a` 缺 `THIRD_PARTY_LICENSES.md`。
- **REMINDER（JSON `reminders` 字段，不阻断）**：当项目含 `mosaico-ideas.json` 或执行 `package` / `upload` 时，输出提醒 Agent 提示用户用 PC 模拟器录制动态 MP4 演示视频并通过网页端图库 2 号位上传。

---

## 9. 发布前 Checklist

- [ ] 已在提交代码后执行 `ideas_release_tool.py check-vibe` 确认 `esp-mosaico-vibe` 与子模块（含 `esp-mosaico-bsp`、`esp-mosaico-utils`）为最新并基于其重新编译（或已记录用户明确豁免）；已记录 `vibe`/`bsp`/`utils`/`IDF` SHA
- [ ] `CMakeLists.txt` 与 `sdkconfig.defaults` 版本号一致（公开首版 `0.1.0`），`build/sdkconfig` 已同步
- [ ] `README.md` 纯英文 + `docs/images/en/` 封面；`README_CN.md` 纯简中 + `website/covers/` 封面；互链无 `🌐`
- [ ] `website/README.md` 与 `project.title` 纯单语、无英文切换、无中英混排标题与冗余括号；图片相对路径正确
- [ ] 如接管 USB-C OTG，三份 README 顶部均有「返回 Vibe Mode」说明
- [ ] `mosaico-ideas.json` 填入了目标站真实 `category_id`、无旧版 `categories`/`license`、中英双语 `name`/`font` 齐全
- [ ] 所有封面与图标通过视觉 QA（WCAG ≥ 4.5:1、无截断/豆腐块、图文数据与像素一致、图标 `64×64` 8-bit RGBA 非交错 PNG ≤64 KiB）
- [ ] `ideas_release_tool.py audit-repo --check-urls` 零 `errors`（字体/音频/许可/商标/链接/泄露全部通过）；若提示应用 UI 仅中文，已向用户确认是否补充英文界面
- [ ] 新建 IDEA 或重大 UI/功能更新时，已提示用户通过 PC 模拟器录制动态 MP4 演示视频（**若应用有英文界面，已切到英文界面并尽量录成全英文视频**；`1280×720@30fps` H.264 `yuv420p` + `faststart`、已过关键帧 QA、未进 Git/ZIP，并通过网页端「图片」图库上传至 2 号位，1 号位保留静态封面）
- [ ] `ideas_release_tool.py inspect-fw` 通过（ESP32-S31、无签名、无遗漏已构建数据分区）
- [ ] `ideas_release_tool.py package --expect-sha256 ...` 输出 `status: valid`
- [ ] `account-status` 核对 `user_id` 正确；上传后仅在明确授权下提交审核

---
