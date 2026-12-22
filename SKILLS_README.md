# ESP-Mosaico 编程与发布 Skill 及 Idea 示例

> 更新日期：2026-12-22 ｜ 适用目标：ESP-Mosaico（ESP32-S31 / 480×480 / `esp-mosaico-vibe` 0.2）
> 兼容客户端：Antigravity / Claude Code / Codex / Cursor（Agent Skills 标准目录格式）

本仓库提供 **6 个 Skill 和 9 个可独立还原的 Idea 示例**。新增的 [mosaico-idea-review-release](skills/mosaico-idea-review-release/SKILL.md) 用于把已有 Idea 整理成独立仓库，核对板级依赖与双语资源，并生成可离线校验的发布包。原有 5 个专项 Skill、[发布规范](docs/RELEASE_SPEC.md)、[Schema](docs/schemas/) 和[模板](docs/templates/) 继续保留。

| 想做什么 | 从哪里开始 |
| --- | --- |
| 整理已有项目 | [验收流程](skills/mosaico-idea-review-release/SKILL.md) · [本地命令](skills/mosaico-idea-review-release/references/automation.md) |
| 核对驱动迁移 | [外设核对与回归](skills/mosaico-idea-review-release/references/peripherals.md) |
| 开发或优化新项目 | [Demo 移植](skills/mosaico-demo-port/SKILL.md) · [性能优化](skills/mosaico-frame-perf/SKILL.md) · [图标制作](skills/mosaico-idea-icons/SKILL.md) |

## 快速上手

在仓库根目录先预览安装操作，再按需要安装。普通 Idea 开发使用 `--vibe-only` 即可。

```sh
bash install_skills.sh --dry-run
bash install_skills.sh --vibe-only
```

新建对话后，可用下列提示处理项目。把占位符换成已有 Idea 的目录。

> 使用 $mosaico-idea-review-release 处理 <Idea 目录>，保留原项目，核对设备输入与输出，补齐中英文，生成独立仓库和本地发布包。


```sh
```

## 验收与交付

`mosaico-idea-review-release` 的默认终点是**本地验证的 `release.zip`**，默认不上传、不刷机。它先区分图片内文字与运行时文字：原带字中文图片保持不动并补对应英文图；动态文字按实际 UI 引擎检查字体和字符集。成果统一放在本目录 `deliverables/<idea-slug>/`，目录不存在时先创建；`deliverables/` 不随 skill 安装或 Git 提交。

`deliverables/<idea-slug>/repo/` 是最终独立 Idea 仓库；`firmware/`、验收报告和 `release.zip` 与它同级。仓库内部依原版 Release 规范整理 `mosaico-ideas.json`、`main/`、`components/`、`device/`、`website/` 和所需 `docs/`，具体必需项与条件项见 [独立仓库与离线包结构](skills/mosaico-idea-review-release/references/repository-and-release.md)。

新任务按[合并入口](skills/mosaico-idea-review-release/SKILL.md)和[交付命令](skills/mosaico-idea-review-release/references/automation.md)预检环境、按清单建仓、检查文档、清理缓存并汇总证据。最终运行 `python skills/mosaico-idea-review-release/scripts/verify_deliverables.py --slug <idea-slug> --strict`，核实成果确实在本目录的 `deliverables/`，且固件副本与 ZIP 内固件一致。运行环境自带的 `outputs/` 不能替代这个交付位置。

新交付在正式构建前做[外设核对](skills/mosaico-idea-review-release/references/peripherals.md)。硬件路径未受影响时记录依据，涉及迁移时比较板级配置、信号映射和功能行为。报告分别说明静态核对、主机回归和实机观察的范围。旧收据保留原校验范围。

---

## 更新官方参考仓库

开工时联网同步一次，以 `~/Desktop/esp-mosaico-vibe-official` 当时的官方 main 及其配套提交为准。LOCK 为成果目录内的绝对路径 `deliverables/<idea-slug>/versions.lock.json`，放在 repo 和发布包之外。续做同一任务直接复用，另开任务用新的文件名并保留旧记录。同步失败不得声称已锁定最新版。在合并包根目录运行 `python skills/mosaico-idea-review-release/scripts/refresh_references.py --lock-file "$LOCK"`。构建后、打包前只在本地对照开工记录。Raylib 项目使用含 PyYAML 的 Python，并加 `--engine-root "<本次使用的引擎缓存目录>"`。缺记录或不一致时停止打包，列出差异并恢复锁定版本。禁止查询远端、刷新锁或因上游变化重编。首次准备使用 `git clone --branch main --recurse-submodules https://github.com/esp-mosaico/esp-mosaico-vibe.git ~/Desktop/esp-mosaico-vibe-official`。

桌面 `esp-mosaico-vibe-official` 专供参考。更新会快进 main、同步子模块并刷新快照。已有交付仓库仍按各自提交锁定，重新处理时才迁移。ESP-IDF 安装和项目工具链准备由构建阶段完成。

## 一、目录结构

```text
.
├── README.md                                  # 本说明与安装指南
├── install_skills.sh                          # macOS/Linux 一键安装脚本（支持 --dry-run）
├── deliverables/                              # 本地生成的独立仓库、报告、固件和 release.zip（Git 忽略）
├── skills/                                    # 6 个独立可安装的 Skill
│   ├── mosaico-idea-review-release/                  # [合入入口] 验收、修复、独立构建、双语资源、官网提交包
│   ├── mosaico-ideas-release/                 # [核心] mosaico.ai 发布、开源/版权/字体审计、打包上传
│   ├── mosaico-demo-port/                     # [核心] Demo 移植、IDF 陷阱、480×480 模拟器、板级踩坑、独立仓库切版
│   ├── mosaico-frame-perf/                    # [核心] 帧率/卡顿/SRAM-PSRAM/RGB565/PIE 性能优化 + C/汇编模板
│   ├── mosaico-idea-icons/                    # [按需] 启动器图标规范与 SVG/PNG 渲染脚本（含 64×64 发布尺寸）
└── docs/
    ├── RELEASE_SPEC.md                        # ★ Release 需求与文档规范（对外 IDEA + 开源 + 内部切版）
    ├── schemas/
    │   ├── mosaico-ideas.schema.json          # 作者配置 mosaico-ideas.json 官方 Schema
    │   ├── upload-manifest.schema.json        # 发布 ZIP 内 manifest.json 官方 Schema
    │   └── upload-manifest.example.json       # 发布 ZIP manifest 示例
    ├── templates/
    │   ├── mosaico-ideas.json                 # 可直接复制修改的作者配置模板（已过 Schema 校验）
    │   ├── README.en.template.md              # 根目录纯英文 README.md 骨架
    │   ├── README_CN.template.md              # 根目录纯简中 README_CN.md 骨架
    │   └── website-README.template.md         # mosaico.ai 中文展示页 website/README.md 骨架
    └── reference/
        ├── ideas-file-release-protocol.md     # 官方文件发布与设备下载协议快照（esp-mosaico-utils 683d7951，见备注）
        └── vibe-AGENTS.md                     # esp-mosaico-vibe 仓库规则快照（commit 9c647e2）
```

> 备注：`docs/reference/ideas-file-release-protocol.md` 内部含少量指向同级辅助文件（如 `testing.md`、`api.openapi.yaml`）的相对链接，完整目录见 `esp-mosaico-utils/mosaico-tools/docs/ideas-file-release/`；`vibe-AGENTS.md` 为只读快照，实际以 clone 后仓库为准。

---

## 二、快速安装

### 1. 安装本包里的独立 Skill

推荐以 `~/.agents/skills/` 作为唯一主副本，并软链到 Antigravity 与 Claude Code：

```bash
# 先预览将要执行的操作
./install_skills.sh --dry-run

./install_skills.sh --vibe-only

# 只装 4 个核心 Skill
./install_skills.sh --core-only

./install_skills.sh

# 如系统不支持软链，改用拷贝；如覆盖已有旧版，追加 --force
./install_skills.sh --copy --force

# 如使用仅扫描 ~/.codex/skills 的旧版 Codex，追加 --codex-legacy
./install_skills.sh --codex-legacy
```

> 默认**不会覆盖**已存在的同名 Skill；安装后新建对话即可生效。

| 客户端 | 用户级目录 | 显式调用 |
| --- | --- | --- |
| Google Antigravity | `~/.gemini/config/skills/` | `/<skill-name>` |
| Claude Code | `~/.claude/skills/` | `/<skill-name>` |
| Codex | `~/.agents/skills/` | `$<skill-name>` |
| Cursor | `~/.agents/skills/` 或 `~/.cursor/skills/` | `/<skill-name>` |

### 2. 获取官方仓库自带的 Skill（不要从本包外拷）

`esp-mosaico-vibe` 与 `esp-mosaico-utils` 自带的 Skill 依赖仓库内相对路径（`../../../AGENTS.md`、`../../../docs/...`），直接克隆即可：

```bash
git clone https://github.com/esp-mosaico/esp-mosaico-vibe
cd esp-mosaico-vibe
git submodule update --init submodule/esp-mosaico-utils
# 如需外设示例：
git submodule update --init submodule/esp-mosaico-bsp
# Raylib Lite Engine 已改为 IDF Component Registry 依赖，版本见 submodule/esp-mosaico-utils/mosaico-tools/raylib-toolchain.json
```

### 3. 基础工具环境要求

- **目标芯片**：`esp32s31`
- **ESP-IDF**：必须使用固定提交 **`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`**（不是最新 `master`；CMake / Component Manager 报 `6.2.0`）。核对命令：
  ```bash
  git -C "$IDF_PATH" rev-parse HEAD
  ```
- **Python / Git**：`Python >= 3.10`、`Git >= 2.28`
- **发布工具依赖**：`uv`（`ideas_release_tool.py` 自动通过 `uv` 使用 Python 3.12 拉取 `Pillow`、`freetype-py`、`jsonschema`、`markdown-it-py`、`fonttools`、`cryptography`）。macOS 如缺文本排版库，安装 `brew install libraqm`。如需通过 PC 模拟器录制 MP4 演示视频，另需安装 `ffmpeg` / `ffprobe`（可选）。

---

## 三、全量 Skill 清单与推荐调用链路

```text
已有 Idea 的合入与官网提交包：mosaico-idea-review-release（贯穿以下步骤）
环境搭建 / 建工程 (Vibe 自带)
  → 移植或开发 (mosaico-demo-port / mosaico-ui / mosaico-game-development)
  → 模拟器预览 (gsp-sim)
  → 帧率 / 内存调优 (mosaico-frame-perf / mosaico-power)
  → 图标制作 (mosaico-idea-icons, --sizes 64,108)
  → 开源规范审计 + 打包 + 上传草稿 (mosaico-ideas-release)
```

### A. 本包已包含：核心 4 件套

| Skill | 核心用途 | 内含关键资源 |
| --- | --- | --- |
| `mosaico-idea-review-release` | **合入入口**：配套版本核对、只读审阅、独立仓库修复、双语资源核对、构建 `.irisfw`、发布前依赖复查、生成官网离线 `release.zip`。默认不运行 UI 模拟器 | `references/review-checks.md`、`repair-guide.md`、`bilingual-memory.md`、上游快照与语言页资源、`scripts/refresh_references.py` |
| `mosaico-ideas-release` | **mosaico.ai IDEA 发布全流程**：校验 `.irisfw` 二进制分区表、ESP-IDF 开源规范与语言纯度审计、中文单语 UI 提示、字体/音频/版权/商标取证、PC 模拟器演示视频规范、字体子集化、打包改名、草稿上传与已发布编辑 | `scripts/ideas_release_tool.py`、5 份 `references/`、`agents/openai.yaml` |
| `mosaico-demo-port` | **Demo 移植与工程化**（已瘦身并对齐 0.2）：Vibe 集成顺序、多屏 wall 组件、5 大常见破损、IDF/`sdkconfig` 陷阱、Host 探针、480×480 原生模拟器、板级踩坑、独立仓库切版与 CI | 7 份专题 `references/`（`device-bringup.md` 已重写对齐 0.2 `mosaico.py iris`） |
| `mosaico-frame-perf` | **像素无损性能优化**（已瘦身并对齐 0.2）：ESP32-S31 FPU/缓存/PSRAM/CO5300 实测事实、28 个优化杠杆、脏矩形、双核 Producer、SRAM 归因、PIE SIMD、同 boot A/B 验证 | 7 份 `references/`、`scripts/perf_windows.py`（支持纯文本与 JSON）、5 个 MIT 协议 C/PIE 汇编模板 |

### B. 本包已包含：按需 2 件套

| Skill | 核心用途 | 何时安装 |
| --- | --- | --- |
| `mosaico-idea-icons` | 启动器图标规范（`#202326` 圆角底 + `#F0F2F1` 主体 + 单强调色）与 `render_icon.py`（已补全 `64×64` 发布尺寸说明） | 需要绘制或统一应用图标时（推荐 `--vibe-only` 带上） |

### C. 官方仓库自带（clone 即得，未重复打包）

- **`esp-mosaico-vibe/.agents/skills/`**（7 个）：`espressif-env-setup`、`idf-low-noise-build`、`mosaico-ui`、`gsp-sim`、`mosaico-game-development`、`mosaico-power`、`mosaico-device-operations`。
- **`esp-mosaico-utils` / `ESP-Iris` / `esp-gsp`**：`mosaico-ideas-upload`（日常发布优先用本包的 `mosaico-ideas-release`，它在官方 CLI 之上增加了 `audit-repo`、`.irisfw` 分区表核查、字体子集预检与固件改名）、`esp-iris`、`esp-gsp-ui`。

### D. 已剔除的 Skill 与原因

- `build-mosaico-app`：强绑定 `design/mosaico-ui` HTML 原型仓库（依赖 `npm run screen:locate`），不适用于固件开发，该仓库内已自带。
- `small-screen-app-ux`：仅 38 行通用建议、无 ESP-Mosaico 专属约束，与 `mosaico-ui` + `mosaico-demo-port` 完全重叠。
- 非编程 / 单项目 / 历史项：`esp-mosaico-accessory-design`（3D 结构）、`esp-mosaico-customer-support`（客服）、`esp-claw` 设备端运行时 Skill、`esp-mosaico-usb-device-kit` / `esp-mosaico-usb-host-kit`（在各自开源仓库）、`character-motion-design`、`guide/skills/esp-mosaico`（DSH Web 面板版）、2026-08 历史旧版 `add-*`。

---

## 四、维护与验证

修改验收流程后，在 Python 3.10 及以上版本中运行以下命令。测试使用本地示例数据，无需连接设备。

```sh
python -B -m unittest discover -s skills/mosaico-idea-review-release/tests -v
```

## 五、原有专项 Skill 的整理与修复摘要

1. **删除 4 个 0.1 失效/私有脚本**（原位于 `mosaico-frame-perf/scripts/`）：
   - `install_guarded.sh`、`gw_private.sh`、`board_play.py`：依赖 0.2 已移除的 `/v1/*` HTTP API、共享 `8443` 端口、`mosaico.py install` 或 `--no-discover-usb`。设备操作请统一使用 `mosaico.py iris`。
   - `version_snapshot.sh`：假设私有双目录二进制 Git 仓库且硬编码提交作者为 `Claude`。
2. **修复 `mosaico-ideas-release`**：
   - `ideas_release_tool.py`：`audit-repo` 补全图标 `bit_depth == 8`、`≤65536 B` 与 APNG `acTL` 块检查；复用 `cfg_data` 修复 `mosaico-ideas.json` 损坏时崩溃；公共头文件 C++ guard 改为 `rglob("*.h")`；外链与中文文档检查纳入自定义的 `website.readme`/`website.changelog` 路径；Markdown 链接/标题扫描跳过代码块，避免示例误报。
   - `docs-and-assets-checklist.md`：示例 JSON 补齐必填的 `font`（及 `icon`），并说明 `esptool_py_flash_to_partition` 仅用于保证原生 `idf.py flash` 写表完整（日常刷机仍用 `mosaico.py iris`）。
   - 补充 `agents/openai.yaml` 与其余 Skill 保持一致。
3. **对齐 `mosaico-idea-icons`**：
   - 在 `SKILL.md`、`references/style.md` 补充 `--sizes 64,108`（对应 `mosaico-ideas.json` 强制的 `64×64`）；修复 `render_icon.py` 两处报错文案缺空格并显式传 `interlace=0`；`test_render_icon.py` 增补 `64×64` 体积与尺寸校验。
4. **瘦身与 0.2 对齐**：
   - `mosaico-demo-port/SKILL.md`（718L / 66 KB → 183L / 23 KB）、`mosaico-frame-perf/SKILL.md`（604L / 42 KB → 146L / 15 KB），精简过长的 `description` 避免被客户端上下文预算踢出，清理所有 `8443`/`/v1/*`/`mosaico.py install`/`gsp_hello`/`esp-idf-master`/`py3.14`/个人路径与板卡尾号。
   - 重写两份 `device-bringup.md` / `device-ops.md` 对齐 0.2 `mosaico.py iris`。
   - 升级 `mosaico-frame-perf/scripts/perf_windows.py`：同时支持纯文本 `mosaico.py iris logs --snapshot`（自动按 uptime 回退切分最新 boot 并拼接折行）与 Gateway JSON，支持 `TAG_PREFIX` 自定义日志前缀。
5. **跨应用持久化与发布前基线门禁**：
   - `mosaico-demo-port`（`SKILL.md` 与 `references/storage-and-camera.md`）：补充 `sysmeta`（80 KB，`mosaico_shared_get()` 读 `shared`、`NVS_READONLY` 读 `vibe_prefs` `u32`、严禁擦除及极小量写入前 `nvs_get_stats()` 护栏）/ 默认 `nvs`（`0x200000` 独立命名空间）/ SPI NAND（`/nand/<app>/`）三层持久化契约与 C 示例；同步修正 `mosaico-tools/cmake/mosaico_idf_project.cmake` 与 `mosaico-tools/components/esp_mosaico_app_recovery` 路径。
   - 发布前 check-vibe 仅核对本次开工记录。
6. **中文单语 UI 提示与 PC 模拟器演示视频规范**：
   - `ideas_release_tool.py audit-repo`：新增应用 UI 字符串语言检测（跳过注释与 `ESP_LOG*`，独立于 `device.presentations.en`），当界面仅含中文且无双语切换信号时输出 **WARNING** 提示用户补充英文界面；同步将 `device.presentations.en` 含中文、`website.covers` 引用视频、以及 Git 中提交 `.mp4`/`.mov`/`.webm` 等视频文件纳入 **ERROR**；在 `audit-repo`（含 `mosaico-ideas.json` 时）、`package`、`upload` 输出中附带 `reminders` 提醒录制演示视频。
   - 新增 `skills/mosaico-ideas-release/references/demo-video-guide.md` 并同步 `SKILL.md`、`docs-and-assets-checklist.md`、`release-workflow.md`、`docs/RELEASE_SPEC.md`：沉淀提交 `mosaico.ai` 时的 PC 模拟器动态演示视频要求（默认纯英文、展示真实动态与核心卖点而非静态幻灯片、`1280×720@30fps` H.264 `yuv420p` + `faststart`、20–50 秒、默认无音轨、关键帧拼图 QA、平台拒收 `.gif` 且 CLI ZIP 禁用视频、放 gitignored `dist/`/`build/` 并经网页端图库 2 号位上传）。
