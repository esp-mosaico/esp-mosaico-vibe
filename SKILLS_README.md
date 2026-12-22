# ESP-Mosaico 编程与发布 Skill 合集（Idea 验收与示例版）

> 更新日期：2026-12-22 ｜ 适用平台：ESP-Mosaico（ESP32-S31 / 480 × 480）  

本分支基于原仓库 `main` 的 `3a09f074` 提交，沿用移植、性能优化、图标、发布和框架迁移 5 个专项 Skill，新增 **[mosaico-idea-review-release](skills/mosaico-idea-review-release/SKILL.md)**，用于把已有 Idea 整理成独立仓库，核对双语资源与外设行为，生成可离线校验的发布包。


---

## 一、目录结构

```text
.
├── README.md                              # 使用说明与项目导航
├── install_skills.sh                      # 支持按用途安装和预演
├── skills/
│   ├── mosaico-idea-review-release/       # [新增] 已有 Idea 的验收、修复和离线交付
│   │   ├── SKILL.md                       # 处理顺序与交付要求
│   │   ├── references/                    # 依赖、双语资源、外设和验收报告说明
│   │   ├── scripts/                       # 环境预检、建仓、核对、清理与报告
│   │   └── tests/                         # 外设检查规则的单元测试
│   ├── mosaico-ideas-release/             # [核心] 项目审计、固件检查与发布
│   ├── mosaico-demo-port/                 # [核心] Demo 移植与板级适配
│   ├── mosaico-frame-perf/                # [核心] 绘制性能与内存分析
│   ├── mosaico-idea-icons/                # [按需] 启动器图标
├── deliverables/                          # 首次处理 Idea 时自动创建，Git 忽略
└── docs/
    ├── RELEASE_SPEC.md                    # 发布要求
    ├── schemas/                           # 项目配置和发布清单的 JSON Schema
    ├── templates/                         # 项目配置、双语 README 和展示页模板
    └── reference/                         # 发布协议和开发规则快照
```


---

## 二、快速安装

### 1. 选择安装范围

在仓库根目录打开 Bash 终端。日常开发和整理 Idea 推荐使用 `--vibe-only`，先预览，再安装。

```bash
# 预览将写入哪些目录
bash install_skills.sh --vibe-only --dry-run

# 安装验收、发布、移植、性能优化和图标这 5 个 Skill
bash install_skills.sh --vibe-only
```

| 使用场景 | 安装命令 | 安装范围 |
| --- | --- | --- |
| 整理已有项目、移植与调优 | `bash install_skills.sh --core-only` | 4 个核心 Skill，含新增验收入口 |
| 普通 Idea 开发 | `bash install_skills.sh --vibe-only` | 核心 4 个及图标制作 |

### 2. 确认安装位置

[安装脚本](install_skills.sh)将主副本放在 `~/.agents/skills/`，并为下列客户端建立入口。安装完成后新开对话加载 Skill。

| 位置 | 脚本的处理方式 |
| --- | --- |
| `~/.agents/skills/` | 复制所选 Skill，供 Codex 等读取 |
| `~/.gemini/config/skills/`、`~/.claude/skills/` | 默认建立符号链接，使用 `--copy` 可改为复制 |
| `~/.codex/skills/` | 仅在使用 `--codex-legacy` 时创建对应入口 |

> **更新旧版时注意**　已有同名目录默认跳过。若需替换，请先备份本地修改，再加 `--force --dry-run` 预览。实际使用 `--force` 会移除并重新创建对应目录。

### 3. 准备项目环境

- **验收已有 Idea**　流程使用 `~/Desktop/esp-mosaico-vibe-official` 作为官方参考仓库。开工时记录配套提交，续做同一任务时沿用该项目的 `versions.lock.json`。
- **编译和打包**　按任务锁的 `idf` 字段准备 ESP-IDF 并设置 `IDF_PATH`。Raylib 项目还需准备对应引擎工具链。依赖安装与预检见[交付命令](skills/mosaico-idea-review-release/references/automation.md)。

---

## 三、Skill 清单与推荐调用流程

### A. 已有 Idea 的验收与交付

从 [mosaico-idea-review-release](skills/mosaico-idea-review-release/SKILL.md) 进入。原项目保持只读，源码修改和资源整理在独立副本中完成。

```text
记录依赖版本 → 清点界面与外设 → 建立独立仓库
    → 补齐双语资源 → 核对硬件映射与功能 → 构建 .irisfw
    → 审计并打包 → 清理交付目录 → 生成报告并严格校验
```

在 Codex 中可按下面的方式调用。将方括号内的内容替换为实际绝对路径。

> 使用 `$mosaico-idea-review-release` 处理 [原项目目录]，保留原项目，核对中英文界面和外设输入输出，生成独立仓库、固件、验收报告和离线发布包。

**默认在本地完成验收和打包。** 上传、刷机和运行界面模拟器需另行指定。需要单独处理某一环节时，可直接使用下方的专项 Skill。

### B. 原有专项 Skill

| Skill | 适用任务 | 典型检查项或产物 |
| --- | --- | --- |
| [mosaico-demo-port](skills/mosaico-demo-port/SKILL.md) | 将 Demo 迁移到目标设备 | 组件依赖、板级接口、屏幕适配 |
| [mosaico-frame-perf](skills/mosaico-frame-perf/SKILL.md) | 定位卡顿和内存占用 | 帧耗时、绘制开销、SRAM 与 PSRAM 使用 |
| [mosaico-idea-icons](skills/mosaico-idea-icons/SKILL.md) | 制作或统一应用图标 | 可编辑 SVG、不同尺寸的 PNG |
| [mosaico-ideas-release](skills/mosaico-ideas-release/SKILL.md) | 检查固件及发布文件 | 分区、资源引用、仓库审计和发布包 |

---

## 五、交付结构与验收方法

### 1. 核对本地成果


| 运行方式 | 交付位置 |
| --- | --- |
| 直接使用仓库中的 Skill | 脚本所属仓库下的 `deliverables/`，仓库可改名或移动 |
| 通过本版 `install_skills.sh` 安装 | 安装时记录的来源仓库下的 `deliverables/` |
| 任务中指定交付根目录 | 直接在指定目录下创建项目子目录，优先于默认位置 |

安装副本通过本机的 `.mosaico-source-root` 记录来源。旧版安装需要更新才能使用新规则。移动仓库后可直接使用新位置的脚本，或从新位置重新安装。手工复制、找不到来源时，可在 Skill 仓库中运行或明确指定交付根目录。详见[准备交付目录](skills/mosaico-idea-review-release/references/automation.md#准备交付目录)。

```text
<交付根目录>/<项目标识>/
├── repo/                   # 独立 Idea 仓库
├── firmware/               # 本次生成的 .irisfw
├── release.zip             # 离线提交包
├── versions.lock.json      # 本次任务的依赖版本
├── review-report.md        # 修复内容、验收结果和待验证项
└── evidence/               # 环境、外设、固件、审计和打包记录
```

### 2. 区分构建结果和实机表现

| 检查阶段 | 可以确认的内容 |
| --- | --- |
| 静态核对 | 源项目和目标配置中已列出的信号、接口及默认行为是否一致 |
| 主机回归 | 实际执行的用例是否得到预期结果，哪些用例仍待测试 |
| 构建与打包 | 固件是否生成，包内固件、清单与独立副本是否一致 |
| 实机观察 | 指定固件、板型和插槽下实际观察到的输入、显示、灯光或声音表现 |

例如，同一块子板能正确读取按键，仍需单独验证灯光是否按操作更新。迁移驱动时按[外设核对指南](skills/mosaico-idea-review-release/references/peripherals.md)分别记录输入和输出。旧版收据返回 `legacy_not_assessed` 时，表示当时未纳入新版外设核对。

### 3. 运行校验

在本仓库根目录运行以下命令。默认交付与自定义位置选用对应的校验命令。`--root` 后填写项目子目录的上一级路径。

```bash
# 默认检查本仓库 deliverables/ 下的项目
python -B skills/mosaico-idea-review-release/scripts/verify_deliverables.py --slug "<项目标识>" --strict

# 仅在指定了其他交付根目录时使用 --root
python -B skills/mosaico-idea-review-release/scripts/verify_deliverables.py --root "<交付根目录>" --slug "<项目标识>" --strict

# 维护 Skill 时运行路径及外设规则测试，无需连接设备
python -B -m unittest discover -s skills/mosaico-idea-review-release/tests -v
```

更多资料见[发布规范](docs/RELEASE_SPEC.md)、[配置与清单 Schema](docs/schemas/)、[项目模板](docs/templates/)和[验收报告模板](skills/mosaico-idea-review-release/references/report-template.md)。
