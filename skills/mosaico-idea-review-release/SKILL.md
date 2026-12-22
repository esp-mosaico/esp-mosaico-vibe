---
name: mosaico-idea-review-release
description: 验收并修复已有 ESP-Mosaico Idea，保留原有视觉与交互、补齐中英文、整理独立仓库，验证后生成 mosaico.ai 离线提交包。用于 Idea 合入、规范化整理和官网发布包准备。默认不运行 UI 模拟器。
---

# Idea 验收、修复与官网离线提交包

本文件是唯一流程。`references/` 是查表：只有改到某一类内容、命令报错或容量超限时，才打开对应文件的相关小节。不要在开工时通读这些文件，也不要把其中的步骤再执行一遍。

用户给出 Idea 路径后连续做完。不要逐项或逐张图片询问。只有缺少证据且必须由用户决定的产品选择才提问。原 Idea 目录只读；不覆盖已有审查副本。

**默认终点是本地生成并验证 `release.zip`。**默认不上传、不公开发布、不刷机。设备没有跑过就写未验证，不能写实机通过。UI 模拟器默认不运行；用户明确要求看模拟器或刷机时，才各做一次。


## 全程只做一次的事

- **统一使用桌面官方参考仓库。** 按第 1 步开工同步一次。唯一默认参考路径是 `~/Desktop/esp-mosaico-vibe-official`，Windows 使用当前用户的 Desktop。首次缺失时从 `https://github.com/esp-mosaico/esp-mosaico-vibe.git` 克隆 main 并递归初始化子模块。禁止在参考仓库内开发 Idea。脚本只快进官方 main，按 Git 记录同步子模块，刷新本地参考并输出版本。遇到非 main、分叉或本地修改时保留现场并报告。断网仅可用该仓库上次完整同步的配套提交做离线准备，注明新鲜度未核实，联网复核后才能声称符合最新版本要求。不得改用开发仓库、latest 或旧快照替代。只在新交付仓库尚无 Git 历史时初始化一次。
- **换一台机器也能编。**独立仓库不引用上级 Vibe，不提交本机绝对路径。CMake 依赖扫描和正式编译都须能解析依赖路径。Raylib 使用本次配套基线指定的 Registry 精确版本，去掉 `override_path` 和旧的 `submodule/raylib-lite-engine` 路径。当前官方 utils 的 Raylib CMake 还需预先准备同一描述文件锁定的 Host/源码工具链：用仓库内 `mosaico.py game prepare` 或调用同一 `ensure_toolchain` 校验器的项目脚本下载并校验，构建时从环境变量 `RAYLIB_LITE_ENGINE_ROOT` 指向该缓存；缓存不入库。不能把尚未生成的 `managed_components` 路径当作预配置的工具链。项目用到的 utils 和 BSP 改成此仓库自己的子模块，提交号取本次选定的 Vibe Git 子模块记录；从相应提交的干净检出添加，不复制本地未提交修改。若该提交本机不存在，联网获取一次；无法获取时如实标记依赖缺失，不把历史快照或工作树当前内容冒充成同一版本。ESP-IDF 只在 README 记录提交号，构建时用本机 `IDF_PATH` 指向同一提交，不把 IDF 源码放进仓库。CMake 从仓库内的 utils 引入 `mosaico-tools/cmake/system_update.cmake` 和 ESP-Iris。
- **资源核对一次。**画面相关修改全部落盘后再核对。同一个生成脚本最多改两次。
- **文档一次。**`README.md`、`README_CN.md`、`website/`、`device/`、`mosaico-ideas.json` 在资源核对之后、审计之前写一次。
- **构建一次、打包一次。**界面源码没改，就不再做资源核对，也不运行模拟器。[Release 规范](references/release-docs/RELEASE_SPEC.md) 里「重跑 host、模拟器、实机」不执行。
- **`mosaico-ideas-release` 只用四条命令：**`check-vibe`、`inspect-fw`、`audit-repo`、`package --expect-sha256`。上传、演示视频、账号登录，以及给每个组件补 README、SPDX、C++ guard，只在对应命令报错时处理该条报错。发布工具的中文单语警告不降低本流程的双语要求，也不要为此停下来询问。

## 成果目录

在桌面合并包 `esp-mosaico-coding-skills-merged/deliverables/<idea-slug>/` 下放置独立仓库、验收报告、固件副本和 `release.zip`。构建中间文件留在成果目录外的独立构建克隆，`repo/` 只保留可维护仓库。成果不写进原 Idea，也不写进 `skills/`。skill 若是安装副本，先定位桌面合并包目录。用户指定了其他成果目录时照用户的路径。

开工前把最终成果目录解析成绝对路径，并在验收记录中写明。运行环境的默认 `outputs/`、临时目录或当前工作目录只是中间位置，不能代替这里确定的成果目录。完成后按第 7 步执行 `python scripts/verify_deliverables.py --slug <idea-slug> --strict`。用户指定了别的成果根目录时加 `--root <绝对路径>`。检查未通过就先把独立仓库、`review-report.md`、固件副本和 `release.zip` 放到正确目录并重新检查，不报告交付完成。

## 1. 开工快照

LOCK 为成果目录内的绝对路径 `deliverables/<idea-slug>/versions.lock.json`，放在 repo 和发布包之外。续做同一任务直接复用，另开任务用新的文件名并保留旧记录。同步失败不得声称已锁定最新版。在本 skill 目录执行 `python scripts/refresh_references.py --lock-file "$LOCK"`。以任务锁为准，共享 UPSTREAM.md 不代替任务锁。

记录源项目实际依赖，与开工锁定的 Vibe、utils、BSP、Raylib 和 ESP-IDF 对照，按官方 AGENTS.md 准备 IDF_PATH 和工具链。只对照项目用到的接口与资源编码。

按[交付命令第 1 节](references/automation.md)运行 `scripts/preflight.py`。从同包发布工具读取实际 uv 配置，按需核对原生排版、字体和图集依赖，优先复用缓存。工具版本与生成输入哈希单独记录，保持官方锁格式不变。只对适用的能力做检查。

## 2. 清点

先从原项目入口、实际构建配置和驱动调用找出用到的输入与输出。核对原项目实际使用的 BSP、板型与目标锁定版本，沿调用链比较相关接口、引脚表、默认值及回退分支。即使应用源码没改，也要检查依赖变化的影响。无界面项目同样适用。

只要有效硬件路径有变化、移植了驱动或无法排除影响，按[外设核对](references/peripherals.md)在修改前保存源基线。每种受影响的板型、插槽或模式分别列出实际功能，双向设备分开记输入与输出。无相关变化时仅记判定依据。

从实际绘制处清点首屏标题、菜单、弹层、提示和各状态页面，含直接写在代码里的文字。区分**运行时文字**与**图片内文字**，带字图片以实际引用的原图为准。

带字原图记录路径和 SHA-256。文字按页面对应中英文，原来只有英文的也补中文。已验证且未改的画面沿用原验证，不逐页截图。文档和宣传图留到发布审计。

记录用户明确选择、项目已有约定与本次自主决定。对文案、音频编码、资源预算与按键时序优先沿用已有行为。

只读 [UI 技术适配](references/ui-engine-routing.md) 里实际引擎那一行。

## 3. 在独立副本里修改

新交付按[交付命令第 2 节](references/automation.md)用 `scripts/delivery.py --delivery "$D" init` 和输入清单建仓。续做跳过初始化。用户要求对已有交付完整重跑时，先按[原位复验](references/automation.md#原位复验)存档并建立本轮基线。复制到成果目录时只带构建、运行、维护和发布所需内容。保留源码、原素材、生成工具、测试输入和实际引用的配图。排除构建目录（`build`、`build-*`）、`managed_components`、`.gateway` 和可再生成的声音缓存。新建或续做时均剔除无用的提示词、任务和进度记录、测试输出、旧截图及 `docs/publish` 海报。

先改 NVS、分区和依赖，再接入双语。对照新旧版本中按键、音频等功能由哪一层提供。新版移除的功能在应用层补齐，已有实现不重复接入。判断标准见 [验收标准](references/review-checks.md)，改法见 [修复指引](references/repair-guide.md)；两份都只读正在改的那一节。

- **语言页**　开机读 `sysmeta/vibe_prefs/lang` 直进主界面。按本次板级实现把 Boot 短按接到[现成语言页](references/language-page/README.md)，不能只写事件处理分支。GSP/Raylib 整页迁入，其他引擎保持同一画面。成功后只更新必要的 `lang`，刷新语言资源并回到打开前的页面。保留对局、表单、焦点、进度、计时和原暂停状态。重复选择已保存语言不重置、不重复写入。加载或保存失败保留原语言并可重试。平台限制导致例外时说明影响。
- **图片内文字**　保留带字原图，按原画布、字体风格和布局补另一语言的图片，由同一 `lang` 切换。不擦字、不改成运行时叠字。
- **运行时文字**　标题和动态文案都由 `lang` 选用。沿用清晰的原字体，缺字时按实际显示字号补字，避免缩小二值字形。生成字形、图标和精灵图集时，按引擎打包规则预留透明边距，防止去背景时误删笔画或轮廓。

缺少设备输入、偏好或语言切换实现时，按[公共模块](references/runtime.md)选用匹配模板，禁止固定引脚、业务按键语义或重置应用。无界面项目跳过语言页及 UI 检查。

新增双语资源时，按锁定引擎的限制和实际用量配置资源注册总数、切换时同时驻留的纹理数及音频容量。此处不写文档、不运行模拟器、不编译。

## 4. 资源核对一次

如涉及硬件迁移，在正式构建前对照源基线，检查目标驱动最终使用的信号、参数和功能行为。对可在主机执行的变化做定向回归，优先复用现有测试。差异未解决先修复再提交。外设检查独立于下方 UI 核对。

全部画面修改落盘后核对一次。按[资源检查](references/runtime.md)选用 `scripts/check_ui.py`，需要生成 Raylib 位图字时可用 `scripts/glyphs.py`。脚本只覆盖实际提供的输入。

- 对照第 2 步的 SHA-256。带字原图若被生成脚本覆盖，关掉覆盖步骤，从原 Idea 恢复再核对。
- 打开新制作的另一语言图片，确认画布与原图一致、文字在画布内且无缺字。烘焙字以图片为准。
- **GSP：**源码里确认运行时文字有 `bind`、`bind_target: text`、`font_charset_file`，双语图片切换有 `bind_target: visible`。字符集等第 6 步那一次编译产生的 `build/esp-idf/main/gsp_gen_bundle/scene*/` 下 `*.execution.json`。
- **Raylib**　绘制引用与图集帧名一致，实际字号有对应字形，帧名不一致时修正引用或生成名。
- 句子是否超出文字框、Boot 之后是否真的换页，文件上看不出来。这两项写未验证。用户要求看模拟器时才运行一次项目自带模拟器，只看这次改过的页面。

仅在容量不足时按 [资源门禁](references/bilingual-memory.md) 调整加载方案。

## 5. 发布文档写一次

按 [独立仓库与离线包结构](references/repository-and-release.md) 写 `README.md`（英文）、`README_CN.md`（简体中文）、`website/`、`device/` 和 `mosaico-ideas.json`。条件文件不为凑目录而创建。封面沿用原 Idea 已有的真实画面；没有现成封面时用带字原图或新英文图，不为此运行模拟器。中英封面分目录留到准备 mosaico.ai 展示页时再做，这次不新建 `docs/images/en/` 和 `website/covers/`。演示视频只在用户要求上传时再提示。默认语言为简体中文时，两份 README 不共用已登记的官网封面。英文版优先使用已有英文图片，缺少合适配图时省略可选配图。

写文档前把版本号改成同一处 `x.y.z`：`CMakeLists.txt` 的 `project(<name> VERSION x.y.z)`、`sdkconfig.defaults` 的 `CONFIG_APP_PROJECT_VER="x.y.z"`、以及两份 README 里写明的版本。三处缺一或数字不同，先改齐再提交。已有 `build/sdkconfig` 不会吃进新的 defaults，提交前删掉这份缓存，不执行 `fullclean`。首次提交前运行 `delivery.py --delivery "$D" docs` 及只读 `scan`，提前检查封面、版本与重复项，再人工追踪未用源码和过期测试。对存在内置替代的预览页追踪实际功能，保留必要交互，按原位复验说明清除不必要的页面与配置。只精简确认无依赖的文件，同步修改引用后提交。之后只有审计或编译报错才改文件。

## 6. 一次克隆、一次构建、一次打包

提交后先按[交付命令第 2 节](references/automation.md)执行一次 `check_peripherals.py`。无相关变化走简短说明，涉及迁移逐项比对。漏项、已知差异或测试失败须先修复，不能用「实机未验证」豁免。证据绑定输入、版本锁和提交，变更后复核受影响项并更新记录。

新任务把交付仓库干净克隆到原 Vibe 工作区之外。原位复验优先复用已核对来源、无改动且与交付 HEAD 一致的独立构建克隆，确认源码、字体、双语图片、音效源文件、生成脚本、配置和仓库内子模块没有被 `.gitignore` 漏掉。不推送 GitHub。这次编译不设置 `MOSAICO_UTILS_ROOT`、`MOSAICO_BSP_ROOT`，也不把包含路径指向上级 Vibe。编过，才算换一台机器也能编。

按本次锁定版本构建。

然后只构建一次 `system-update-bundle`：`IDF_TARGET=esp32s31`，`ESP_IRIS_PYTHON` 用本仓库准备的解释器。成功标志是 `build/<工程名>-system-update.irisfw` 存在且非空。`idf.py build` 单独成功不算。Windows `configdep` 保留名、USB CDC 数量只在对应报错出现时处理。

构建后、打包前只在本地对照开工记录。Raylib 项目使用含 PyYAML 的 Python，并加 `--engine-root "<本次使用的引擎缓存目录>"`。缺记录或不一致时停止打包，列出差异并恢复锁定版本。禁止查询远端、刷新锁或因上游变化重编。使用对应的官方工作区打包。TOOL 指向同包 mosaico-ideas-release/scripts/ideas_release_tool.py，PROJECT 指向本次干净构建仓库，VIBE 指向官方参考仓库。确认构建仓库 HEAD 与交付 repo 一致。

`python "$TOOL" check-vibe --project "$PROJECT" --workspace "$VIBE" --idf-path "$IDF_PATH" --lock-file "$LOCK"`

按[交付命令第 3 节](references/automation.md)保存本地核对及以下命令的 JSON 证据，分别检查退出码。

- GSP 读取 `*.execution.json`。会 `set_text` 的字号要包含实际用到的字母、数字和标点。缺了就只补字符集并重编一次。
- 用 `inspect-fw` 核对固件与分区大小。若超限，按 [资源门禁](references/bilingual-memory.md) 处理后重编一次。
- 运行 `audit-repo`。只改它报出的错误，然后重跑这一条一次。
- 对这次固件运行 `package --expect-sha256`。不手改 ZIP。区分仓库 `mosaico-ideas.json`、ZIP 根 `manifest.json` 和固件内 manifest，三者不互相抄写。

## 7. 清理、报告与最终校验

分别说明固件构建、外设静态核对、主机回归和实机观察。缺少条件的项目写明原因、风险与实机复核动作。不得用子板识别、初始化成功或输入正常推断输出有效。

按[交付命令第 3 节](references/automation.md)核对固件副本后再次运行 `scan`，包括 Git 忽略项。确认不影响使用后用 `--apply` 可恢复地移出明确的副本和缓存。需要保留时用 `--record-only` 说明原因。不得自动删除依赖不明的源码、图片、测试输入、生成工具、许可证和子模块。此时发现影响产品的疑点列入报告，不修改已验收提交。

新交付用 `scripts/report.py` 汇总证据，再做 `verify_deliverables.py --strict`。旧交付缺历史记录时沿用模板和基础校验并说明范围。

用 [报告模板](references/report-template.md)。分别写资源文件核对、构建、打包、模拟器、实机。模拟器默认写未运行。用户只要求刷入时尊重指定范围，更新回执不能代替交互验证。实机检查仅在用户要求且实际观察后逐项给出结果。检查范围可包括固件身份、Boot、语言保存和重启读取、中英图鉴和双向切换。报告给出原目录、独立仓库和 `release.zip` 路径。
