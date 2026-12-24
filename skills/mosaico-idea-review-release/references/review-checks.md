# Idea 合入验收标准

此文件判断结果；修改方法见 [修复指引](repair-guide.md)。执行顺序以 [SKILL.md](../SKILL.md) 为准，本文件不要求运行 UI 模拟器。分区和 Raylib 的具体版本以本次选定的配套 Vibe 基线为准；发布包以 [Release 规范](release-docs/RELEASE_SPEC.md) 及 schema 为准。每项结论写目标工程文件或图片文件证据，无法确认就写未判定或未验证。

## 分类与独立仓库

- [外设核对](peripherals.md)覆盖源项目实际使用的硬件路径。比较源和目标的引脚、插槽、接口行为与默认回退。识别、采集与输出按功能独立验收，检查迁移驱动所依赖的板级实现。未涉及的能力无需创建用例。

- 扩展子板按源码中的槽位、EEPROM 类型、扩展 I2C、`EDU_MOD_*` 或 `mosaico_board_type_t` 证据判断；NFC 单列。Idea 类型按主要行为选工具实用、游戏娱乐、教育套件、通信互联、产测或演示。分类不单独构成失败。
- 交付仓库从自身根目录、在原 Vibe 工作区之外构建 `build/<工程名>-system-update.irisfw`。要提交的文件不包含本机绝对路径，不包含指向上级 Vibe 的 `projects/`、`submodule/`、`mosaico.py`、`MOSAICO_UTILS_ROOT` 或 `MOSAICO_BSP_ROOT`。用到的 utils 和 BSP 是仓库自己的子模块，ESP-IDF 只记录提交号并由本机 `IDF_PATH` 提供。
- 按 [独立仓库与离线包结构](repository-and-release.md) 检查仓库根目录的 `mosaico-ideas.json`、`README.md`、`README_CN.md`、`LICENSE`、`CMakeLists.txt`、`sdkconfig.defaults`、`partitions.csv`、`.gitignore`，以及 `main/`、按功能拆分的 `components/`、配置实际引用的 `device/`、`website/`、`docs/` 资源；条件文件不为凑目录创建。两份 README 分别用英文、简体中文说明用途、硬件、固定工具链、配置、构建、安装及许可证，并互相链接。`CMakeLists.txt` 的 `project(<name> VERSION x.y.z)`、`sdkconfig.defaults` 的 `CONFIG_APP_PROJECT_VER`、以及两份 README 里的版本是同一个 `x.y.z`。
- `main/` 保持启动入口职责；UI、输入、声音、数据等按当前 Idea 实际功能拆为有 CMake 的组件，不要求旧案例的固定模块名。公开头文件放 `include/`。组件元数据、许可证和 C++ guard 以 `audit-repo` 报错为准，不预先逐个补齐。构建产物与私人路径不入 Git。
- 用到的 utils 和 BSP 固定为仓库内子模块，提交号与本次选定 Vibe 的 Git 子模块记录一致，CMake 从这份 utils 引入工具。Raylib 使用该组版本指定的 Registry 精确版本。ESP-IDF 在 README 记录提交号，不放进仓库。Vibe 固件与 recovery 包不是 Idea 验收产物。

## NVS、分区与语言所有权

- `partitions.csv` 中 `sysmeta`、`vibe_mode`、`nvs` 的名称、类型、偏移和大小与 [参考分区表](partitions.csv) 一致；应用专属分区可因项目而异，整表不得重叠或越过 Flash。
- 可刷包所用的应用分区名为 `main_app`，类型 `app`、子类型 `ota_0`，不带 flags；核对**编译后的分区表**与 `.irisfw` 清单，不因修正标签擅自挪动偏移。芯片目标 `esp32s31`，打包解释器 `ESP_IRIS_PYTHON` 从独立仓库自身准备；`idf.py build` 不算已生成 `system-update-bundle`。
- 联网应用优先通过 `app_config_load_wifi()` 或 `mosaico_shared_get()` 只读复用 Vibe Mode 配网。核对切换网络、缺键和离线回退，报告不得含凭据。
- 不擦除或格式化 `sysmeta`；不因任意 NVS 初始化错误擦除其他 Idea 的数据。应用自有的小量键值放默认 `nvs` 的独立命名空间。
- 只读取项目实际使用的 `vibe_prefs` 参数。已有界面且应用没有语言覆盖值时开机读取 `lang`，合法值 1 英文、2 简体中文；无效时用应用默认语言直接进主界面，不写回。只有用户按 Boot 打开语言页并选定语言后，才写默认 NVS 应用命名空间的 `lang`，不得写系统键。
- 项目使用音量时，按原验收规则在默认 `nvs/device_prefs/volume` 保存 `u32` 0–100；无键或越界时用并保存 80。不使用音量时不读写该键。

## 引擎与现成语言页

- 先按 [UI 技术适配](ui-engine-routing.md) 确认实际引擎。仅 Raylib 项目检查 `espressif2022/raylib-lite-engine` 的 [精确版本](raylib-toolchain.json)、旧子模块 `override_path`、头文件和 Board 路径；其他项目的 Raylib 项记不适用。
- GSP/Raylib 项目整页迁入本目录 `language-page/` 的对应成品，不自绘、不从产测 `welcome_page` 重抄坐标；保持 M 标志、双语标题、并排按钮、字号和版式。其他 UI 技术用原有引擎承载同一成品画面与行为，不新增引擎。
- 开机按已保存语言进入原主界面；按 Boot 才显示语言页。选择成功按需写 `lang` 并返回原页面，保留业务状态并拦截触摸透传。保存或资源加载失败时保留原语言、停留在可操作状态并记录错误。源码能追溯到实际产生短按事件的板级实现，读到偏好只说明开机路径有效。未装机时，双向切换和重启读取写未验证。

## 双语内容清点

- 覆盖首屏标题、隐藏控件、toast、弹层、结果与变化状态。按实际显示处对应中英文及其切换方式，包含英文原文。无界面时不适用，日志和协议字段除外。
- **图片内文字**　打开原图确认。保留带字原图及 SHA-256，补另一语言图片并由 `lang` 切换。画布、背景、卡片几何和字体风格一致，文字不越界。不得改成运行时叠字，纯装饰图无需副本。
- **运行时文字**　实际绘制使用当前语言。字符齐全仅说明覆盖范围，新增字形还应匹配显示字号和字宽。已验证且未改的内容沿用原验证，文件无法确认的显示效果写未验证。
- GSP 动态文字核对 `bind`、`bind_target: text`、`font_charset_file`，图片显示核对 `bind_target: visible`。唯一那次编译生成的 `*.execution.json` 中，对应字号包含实际中英字符、数字和标点，不能只看源 `charset.txt`。Raylib 核对绘制代码引用的帧名与生成帧名一致，并核对字体文件包含所用字符。其他引擎按自身机制给出等效的文件证据。
- 烘焙在图片里的字按**打开后的图片文件**验收，不用运行时字库覆盖率代替，也不用模拟器帧代替。项目实际引入的字体文件、字库和许可证仍分别检查。

## 容量、构建与打包状态

- `inspect-fw` 核对分区字节数。资源注册、纹理及音频容量分别以引擎配置为准。超限时按 [内存与资源门禁](bilingual-memory.md) 处理，保留原有视觉，给出实测值和可比较的方案。
- 离线必过项：源码与资源完整、带字原图校验值未变、双语清点无漏项、新制图片已打开核对、GSP 的 `execution.json` 或 Raylib 帧名引用已核对、固件及资源不超限、独立仓库构建、发布工具与 schema 校验。模拟器默认未运行，实机未装时写未验证。这两项未运行不阻断离线包，报告也不得把它们写成通过。
- 本地提交后从干净克隆核对源码、配置、图片、字体与生成工具已入仓库。最终 `release.zip` 只能由通过离线必过项的 `.irisfw` 打包。CLI/schema 不兼容、校验失败或有明确容量失败时，不能手改 ZIP 后宣称标准流程通过。
- `audit-repo` 检查文档语言、链接、开源组件元数据、版权与字体/音频授权、商标、路径/凭据泄露和大文件；按检查结果修复错误并复查警告。`mosaico-ideas.json` 必须符合当前 schema，中英 `device.presentations` 均完整；ZIP 根清单与固件内清单职责不同，不得互相替代。运行 `inspect-fw`，再对已验证固件执行 `package --expect-sha256` 并校验最终 ZIP。

默认跟随系统。选择与系统一致的语言时，仅清除本应用默认 NVS 的 `lang` 覆盖值，其他选择保存在应用命名空间。保存后重新读取覆盖状态。应用 NVS 异常时记录错误，优先显示可读的系统语言，否则使用应用默认语言。
