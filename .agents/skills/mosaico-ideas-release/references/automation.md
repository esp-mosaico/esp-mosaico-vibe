# 交付命令

在本 Skill 目录运行，Python 3.10+，使用 UTF-8。`PROJECT` 是独立构建克隆，`VIBE` 是官方参考仓库。所有辅助文件留在 repo 和 ZIP 外。路径含空格时保留引号。

## 准备交付目录

新任务仅在需要独立交付记录时执行。设 `SOURCE` 为原 Idea 绝对路径，`SLUG` 为单层项目标识。下面两种用法选一条。

```sh
# 默认自动创建 <Skill 仓库根目录>/deliverables/<项目标识>/
python -B scripts/delivery.py --slug "$SLUG" prepare --source "$SOURCE"

# 用户指定交付根目录时，直接在该目录下创建项目子目录
python -B scripts/delivery.py --root "$DELIVERABLES" --slug "$SLUG" prepare --source "$SOURCE"
```

检查退出码。读取输出的 JSON，将 `root`、`delivery`、`lock`、`evidence` 分别赋给 `DELIVERABLES`、`D`、`LOCK`、`E`。下文所有命令复用这些绝对路径。`prepare` 只创建缺失的目录，不会覆盖已存在的锁、源码或固件。使用 `--delivery "$D"` 时传入完整项目目录，不能再叠加 `--root` 或 `--slug`。

仓库内运行时自动定位脚本所属的 Skill 仓库。安装副本读取安装时写入的 `.mosaico-source-root`。记录缺失或失效时，从当前目录向上查找包含该 Skill 和安装脚本的仓库。找不到时从正确的仓库运行、重新安装或明确传入 `--root`。不得将原 Idea 仓库误作输出根目录。

## 1. 环境

在首次构建前执行 `python scripts/refresh_references.py --workspace "$VIBE" --lock-file "$LOCK"`，保留这份本地版本记录。激活配套 IDF 环境。在清点时确定 UI 引擎、设备展示方式和需要的字体。Raylib 先按锁准备源码工具链。若必须由项目脚本准备，可在初始化后、应用改动前完成预检。

```sh
python -B scripts/preflight.py --lock "$LOCK" --record "$E/environment.json" --engine raylib --engine-root "$RAYLIB_LITE_ENGINE_ROOT" --display generate --font "$FONT" --generator "$GENERATOR"
```

- `--engine gsp` 或 `other` 省略引擎路径。`--font` 和 `--generator` 可按实际输入传多次，未用则省略。选择至少一项自动生成设备文字时用 `generate`，全为预制时用 `prebuilt`。以实际资源为准，不为通过检查改变展示模式。
- 默认使用发布工具相同的 uv 参数。已有独立发布环境时，可把 MOSAICO_RELEASE_PYTHON 设为该环境解释器的绝对路径。预检会核对发布依赖版本和实际加载能力，随后同一环境执行字体审计与打包。预检优先使用 packaging，缺少时仅支持脚本内的简单版本约束。默认离线复用本机缓存。首次依赖未就绪，在允许联网准备环境时加 `--prepare`。缺少 uv、IDF 工具或原生库时按已有安装指引处理，检查 PATH 和目标解释器。generate 会实际创建和销毁 raqm 排版上下文。不要把 DLL、解释器或缓存打进项目。
- 预生成资源和编译时打包尽量共用同一 Python、Pillow、字体和脚本。官网发布工具有独立版本约束，单独记录。首次成功写入环境记录，续做用相同参数复核，有差异先恢复原环境。新增或修改的生成脚本和字体在定稿后另存指纹，可再次运行同一命令并用 `--record "$E/assets-env.json"`，不要覆盖开工记录。记录工具版本与哈希不代表锁定了所有外部依赖。
- 用户指定的文案、项目名称、语言对照、版本、分类依据、音频策略、预算与输入规则优先。没有规定的选择，沿用项目惯例，记录在项目说明，供同任务续做。独立复现只能使用共同输入，不能从历史交付反推选择。

## 2. 建仓与文件取舍

```sh
python -B scripts/delivery.py --delivery "$D" init --source "$SOURCE" --include "$INCLUDE"
```

`INCLUDE` 是精确的 JSON 相对路径列表，用正斜线，允许明确的目录。先清点原项目再选择，不传整个根目录、混有旧输出的大目录、第三方检出、私钥、凭据或可再生缓存。保留许可证、生成工具、有效测试和维护用原素材。工具复制时记录文件哈希到 `evidence/inputs.json`，拒绝覆盖已有仓库、嵌套检出、链接与越界路径。子模块随后按锁添加。续做跳过 init。手工迁移或旧版交付没有脚本记录时用只读扫描和报告模板，不补造历史证据。

首次提交前运行 `python -B scripts/delivery.py --delivery "$D" docs`。提前核对版本与封面共用规则，尚未执行正式审计。再用下面的 scan 预看重复文件。对照 CMake、组件和模拟器清单、动态资源查找、脚本、文档及测试。回放输入核对起始状态、坐标与按钮命中范围、帧时序。源码要追踪调用、注册表及条件编译，链接表只说明本次配置。确认可精简的内容在构建前改，连同引用一起更新。预生成图集是否保留取决于主机和固件入口，直接 include 的头文件须保留。

### 提交后核对外设

下列命令选一条，在固件构建前运行。由执行者根据源项目填写，不要求用户准备表格。无相关变化时将 `WHY` 设为清点依据。迁移时使用[外设核对](peripherals.md)里的 JSON。只有确实没有可执行用例时才省略 `--host "$HOST_RESULTS"`，逐项记录原因。

```sh
python -B scripts/check_peripherals.py --delivery "$D" --unchanged "$WHY"
python -B scripts/check_peripherals.py --delivery "$D" --baseline "$BASELINE" --results "$RESULTS" --host "$HOST_RESULTS"
```

成功后生成 `evidence/peripherals.json`。相同输入重复执行不会覆盖。提交或证据有变化时先在工作区归档上一轮记录，核对差异再生成。原位复验将旧记录随上一轮收据一起备份，勿误用旧结论。

## 3. 证据与收尾

[发布流程](release-workflow.md) 中 check-vibe、inspect-fw、audit-repo、package 四条命令的成功 JSON 输出分别保存为 `evidence/gate.json`、`inspect.json`、`audit.json`、`package.json`。只保存 JSON，错误日志和失败尝试另存。检查每条命令退出码。打包指定 `--output "$D/release.zip"` 和实际发布名，构建克隆的临时目录名不能用作发布名。核对两个仓库 HEAD 和干净状态。只把核对过的 .irisfw 复制到 `$D/firmware/`。生成报告前，构建克隆及原始固件仍须可读。

```sh
python -B scripts/delivery.py --delivery "$D" scan
python -B scripts/delivery.py --delivery "$D" scan --apply
python -B scripts/report.py --delivery "$D" --build "$PROJECT" --notes "$NOTES"
python -B scripts/verify_deliverables.py --root "$DELIVERABLES" --slug "$SLUG" --workspace "$VIBE" --strict
```

- scan 默认只读。清点包括 Git 忽略项，跳过 .git、子模块、链接和嵌套仓库。只对本次 init 的干净仓库执行 --apply。原输入、跟踪文件和硬链接受保护。先核对包内外固件，再将已忽略的 Python 字节码、重复固件和能对应已跟踪 WAV 的生成声音移到 `evidence/recovered/`，保留相对路径和哈希。需要主机缓存、按项目路径刷机或用户要求保留时用 `--record-only` 代替 --apply。未知临时文件、旧测试、疑似重复资源只列清单，不自动删。保留独立构建克隆供后续使用。
- `NOTES` 是按[报告模板](report-template.md)撰写的项目专有检查结果，写明真实构建来源提交、命令、资源、修复、例外、清理决定和未验证范围。脚本汇总已留证据，交叉核对版本、提交、固件与 ZIP，生成 `review-report.md` 和 `evidence/receipt.json`。核对时的 HEAD 与固件来源提交可能因纯文档更改而不同。报告及记录已有时保留历史，禁止无条件覆盖。
- `DELIVERABLES` 是 `D` 的父目录，`SLUG` 是单层目录名。严格校验用当前 Python 或 MOSAICO_RELEASE_PYTHON 调用工作区 Utils 校验 ZIP，再检查 Git、整包和证据哈希。使用已安装发布依赖的解释器。旧版无回执时沿用基础校验，说明范围。发现影响编译或打包的改动应重新生成相应证据，不通过修改校验值消除差异。

新版报告和严格校验都会复核外设证据及其绑定的输入、锁和提交。严格校验的 `host_pending` 列出未做主机回归的用例。`device: unverified` 只说明本地校验不证明实机表现。旧版收据仍按原范围核验，输出 `legacy_not_assessed`，不得宣称补做过外设检查。

## 原位复验

- 仅对明确指定的旧交付进行原位操作。现有仓库与独立构建克隆均须干净，核对来源与提交。复用本次版本锁，不得把旧记录写成新运行结果。旧版首次纳入时执行 delivery.py --delivery "$D" resume --backup "$BACKUP"，BACKUP 指向已有工作区内一个尚不存在的 ZIP 文件。工具保存仓库跟踪文件、已识别缓存、固件、报告与既有证据，校验后记录本轮输入提交。已有本轮记录时从中断处继续。复验中旧证据只在备份成功且获得新证据后替换。旧版只读核对无需 resume。
- scan 显示自定义预览页时，对照锁定版模拟器的默认入口、交互、控制与项目依赖。保留项目独有的必要功能。若内置页可满足使用要求且不依赖可选快捷键，在干净 Git 基线上执行 delivery.py --delivery "$D" trim-preview --engine-root "$ENGINE" --confirmed-equivalent。只对受支持的模拟清单生效，保留源码清单并移除预览字段和已跟踪页面。其他引擎按自身机制核对。无引用不等于可删除，动态引用和测试基准也要查。
- 对照源清单与真实构建、主机加载路径判断预生成资源是否重复。保留源码直接依赖的头文件。对备用模块检查调用关系和链接表，同时修正构建配置、模拟器入口和回放。原位更新前先验证恢复路径，缓存清理只移出备份中逐字节相同的项目。扫描后仍有歧义时保留并说明。
- 复用已有独立构建目录时按本次源码与默认配置重新配置，确认编译出的应用版本。只在用户要求原位运行且已有合格发布解释器时，可给 package 加 --in-place，直接调用选中官方工具的 package_project 与 validate_release，使用同目录暂存文件原子替换，不创建新的发布工作目录。保留 --expect-sha256。复验仍要完整执行证据汇总和 --strict 校验，不得写入设备。
