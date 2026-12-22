# 独立 Idea 仓库与离线发布包

本文件只说明目录和三份清单。克隆、`check-vibe`、构建和打包的次数以 [SKILL.md](../SKILL.md) 为准。最终 Idea 仓库按同包 [Release 规范第 2 节](release-docs/RELEASE_SPEC.md) 的推荐结构整理，并由 [schema](release-docs/schemas/mosaico-ideas.schema.json) 与 `mosaico-ideas-release` 的打包命令判定具体字段。下图是位置关系；`deliverables/` 只是桌面合并包的成果容器，不属于 Idea 仓库，也不会作为顶层目录放进 `release.zip`。

```text
esp-mosaico-coding-skills-merged/
└── deliverables/<idea-slug>/
    ├── repo/                         # 可独立克隆、构建的 Idea 仓库
    │   ├── LICENSE
    │   ├── README.md                 # 英文
    │   ├── README_CN.md              # 简体中文；本合并流程要求
    │   ├── CMakeLists.txt
    │   ├── sdkconfig.defaults
    │   ├── partitions.csv
    │   ├── mosaico-ideas.json        # 作者输入配置，不直接打入 ZIP
    │   ├── main/                     # 启动入口
    │   ├── components/               # 按当前 Idea 的实际功能拆分
    │   ├── device/                   # 中英设备展示配置实际引用的资源
    │   ├── website/                  # 网站 README、封面及正文资源
    │   ├── docs/                     # 所需构建说明、英文配图等
    │   └── .gitignore
    ├── versions.lock.json
    ├── evidence/                     # 开工记录、校验结果和清理记录
    ├── review-report.md
    ├── firmware/                     # 最终 .irisfw 的交付副本，构建克隆单独保留
    └── release.zip                   # 离线校验后的官网提交文件
```

`THIRD_PARTY_LICENSES.md`、`CHANGELOG.md`、`components/` 索引、`docs/`、具体图标/字体/封面文件按项目依赖、资源配置和 [Release 规范](release-docs/RELEASE_SPEC.md) 条件增加，不为凑目录放空文件。`README.md` 严格英文，`README_CN.md` 简体中文并互链；默认简中时两份 README 避免共用登记封面，英文版可用现有英文图。网站中文 README 保持其主语言，不混入英文切换页。`mosaico-ideas.json` 的资源路径相对**仓库根目录**；`website/README.md` 的图片链接相对**website 目录**。所有本机绝对路径、凭据、构建目录、安装包和视频不得提交进源码仓库。

## 三层清单不要混用

| 文件 | 来源与作用 |
| --- | --- |
| 仓库根 `mosaico-ideas.json` | 作者填写的打包输入；网站、固件与中英设备展示资源路径在此声明 |
| `release.zip` 根 `manifest.json` | 官方兼容打包工具生成的网站和设备下载清单；必须位于 ZIP 根 |
| `.irisfw` 内 `manifest.json` | 固件版本、芯片、Flash、分区表及写入计划的来源 |

不要手工把这三份清单的字段互相复制，也不要把账号、APP ID、六位安装码或 `release_id` 写入上传包。`website.readme` 必须指向实际页面；正文引用的本地图片按 schema 声明为封面或资源，避免漏包或重复打包。`website.covers` 只放协议允许的静态单帧图；演示视频不进源码 Git 或 ZIP。设备 `presentations` 必须同时有 `zh-CN` 与 `en`，每种语言按 schema 选择 `generate` 或 `prebuilt` 单一模式并提供完整字段；`generate` 模式的名称和字体必填，不能把中文文案标为英文。缺少图标时按 schema 选择生成模式或补资源；成品图标必须通过工具的尺寸、RGBA、非交错和体积检查。当前路径、文件数、大小和设备展示图尺寸限制一律以同包规范与 schema 校验为准。

## 仓库、固件和包的离线门禁

1. **仓库结构：**根配置、版本号、依赖、组件清单、双语 README、`website/`、`device/` 和资源引用与实际文件一致。用到的 utils 和 BSP 是仓库自己的子模块，提交号与本次选定 Vibe 的 Git 子模块记录一致，不指向另一份 Vibe 工作区。Raylib 使用同一组版本指定的 Registry 精确版本。ESP-IDF 在 README 记录提交号，由本机 `IDF_PATH` 提供。在原 Vibe 工作区之外的干净克隆必须能编过。多组件时的组件索引、自有源码声明和第三方声明只处理 `audit-repo` 报出的项。`CMakeLists.txt` 的 `project(<name> VERSION x.y.z)`、`sdkconfig.defaults` 的 `CONFIG_APP_PROJECT_VER`、以及 `README.md` 和 `README_CN.md` 中的版本必须是同一个 `x.y.z`。旧 `build/sdkconfig` 不会吃进新的 defaults，提交前删掉该缓存，不执行 `fullclean`。若使用 GSP `ui_apps` 分区，按原发布规范在根 CMake 注册对应数据镜像的原生 flash 项；这不改变日常 Idea 安装方式。
2. **发布合规：**执行 `audit-repo`，修复 `errors` 并复查警告。检查中英文文档语言纯度、相对链接与外链、个人/内网路径及私钥、字体真实来源与许可、音频署名、第三方商标和许可证冲突、Git 中的安装包/固件/视频。对外发布资源的封面、图标、设备名称与描述做原生尺寸视觉检查。接管 USB-C OTG 的项目按原规范在相关 README 明示返回 Vibe Mode 的方法。
3. **可刷包：**用独立仓库固定的 `ESP-IDF`，显式 `IDF_TARGET=esp32s31` 和本仓库准备的 `ESP_IRIS_PYTHON` 构建 `system-update-bundle`；`idf.py build` 单独通过不代表 `.irisfw` 已生成。分区表应用项须为 `main_app`、`app/ota_0`、无 flags；偏移和实际数据分区按当前合同核对。运行 `inspect-fw`，确认芯片、无签名、编译后分区表、构建出的数据镜像和固件 SHA-256；包不得包含 bootloader、Vibe/recovery、`sysmeta`、凭据或受保护 NVS。
4. **打包** 构建后、打包前只在本地对照开工记录。Raylib 项目使用含 PyYAML 的 Python，并加 `--engine-root "<本次使用的引擎缓存目录>"`。缺记录或不一致时停止打包，列出差异并恢复锁定版本。禁止查询远端、刷新锁或因上游变化重编。执行 check-vibe 后按入口要求打包。

默认只交付离线包。用户另行要求官网上传时，才核对站点账号与目标 IDEA，区分保存草稿、提交审核和公开状态；动态演示视频通过网页端图库处理，不在离线 ZIP 中伪装成静态封面。原 `idea-merge-review1.1` 的 GitHub 网址登记和 Notion 写入不是本合并流程的默认终点。
