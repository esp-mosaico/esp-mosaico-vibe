# 仅在缺少对应能力时接入

按锁定的 Board、BSP、引擎和 NVS 契约逐项选用模板，版本变化时重查类型、事件来源和资源格式。模板复制进项目自己的组件，禁止从构建脚本引用 Skill 路径。无 UI 项目跳过语言页和字形。已有平台实现时复用其事件和偏好接口。

## 返回原场景

[idea_ui.h](../assets/runtime/idea_ui.h) 为无引擎依赖的 C 接口。每个需要自行采样的键独立零初始化一个 `idea_key_t`，将板级输入转换成按下布尔值，按单调毫秒时钟轮询 `idea_short_press`。消抖、短按上下限取本版板级约定。该函数只用于短按释放，抑制开机按住与长按。平台已经派发的事件不再采样，业务键原有按下、连按和长按语义不变。

1. 通过项目已确认的入口打开语言页。保存当前场景、焦点、输入、动画、计时基准与暂停状态。只暂停会受遮挡影响的交互和对局时钟。后台采集、闹钟、真实时间倒计时等按产品语义继续。屏蔽触发本页及退出本页的按下和释放事件，避免点击透传。
2. Raylib 用项目的命中测试识别选择，GSP 用对应点击绑定。`idea_choose(&lang, choice, persisted, &ops, ctx)` 在应用线程串行执行。`stage` 准备资源，`save` 按契约提交，`publish` 只切换已就绪资源和刷新控件。`discard` 在任一失败时清理部分加载并恢复旧资源。纹理紧张时先释放可重建的旧纹理，保留业务模型和重建依据。恢复失败时保留可操作语言页，禁止进入资源不完整的场景。
3. `IDEA_RETRY` 留在选择页，记录具体失败原因。`IDEA_INVALID` 忽略无效输入。`IDEA_APPLIED` 或 `IDEA_UNCHANGED` 重新读取覆盖状态并返回原场景。同步重算布局和时钟差值。验证双向切换、重复选择、原已暂停、资源加载失败、保存失败、重启读取。不能保持状态时记录原因与用户影响。
4. [idea_prefs.h](../assets/runtime/idea_prefs.h) 仅适用于已确认 `u32` 契约的 ESP-IDF。由项目初始化相关分区并处理错误，禁止擦除。`idea_language_read`、`idea_language_write`、`idea_volume_read` 和 `idea_volume_write` 首参均为同一应用专属命名空间（至多 15 字节）。仅读取默认 NVS 中有效的应用覆盖值时 persisted 为真，否则只读系统语言作为回退；当 `sysmeta` 不可读时，禁止擦除系统分区并允许直接把用户显式选择的语言写入应用命名空间。音量按需调用纯只读的 `idea_volume_read` 与显式写入的 `idea_volume_write`，把 0–100 转换为引擎音量。存储错误记录日志，避免在 ISR 或绘制循环写闪存。模拟器使用本地回调，不引入 NVS 或 GPIO。

## 可选的 Raylib 位图字

项目缺少合适文字渲染时，`TEXT` 提供逐字号实际字符，例如 `{"18":"温度 0123456789°C","24":"Settings 设置"}`。使用有授权、覆盖这些字符的单字体。模板逐码点绘制，复杂排版、连字及组合字采用原引擎支持的排版方案。

```sh
python scripts/glyphs.py --font "$FONT" --text "$TEXT" --out "$NEW_DIR"
python scripts/glyphs.py --font "$FONT" --text "$TEXT" --out "$NEW_DIR" --check "$PACKED_ATLAS"
```

首条命令输出到不存在的暂存目录。将 glyphs.png 和 glyphs.json 加入资源源目录和清单，glyphs.inc 放入组件。维护时保留脚本、文本清单、字体和许可。用本次锁定的打包器生成平滑无块压缩 MSA1 后执行第二条，核对帧标识、字号度量、透明边距及每帧 alpha。其他格式使用对应解码器。按字号拆图集时用独立输出和符号，重新计算槽位。

在 Raylib Lite 兼容层中先包含 raylib_lite_raylib.h、assets_ids.h 和 [idea_glyph.h](../assets/runtime/idea_glyph.h)。将 glyphs.inc 包含在 `static const idea_glyph_t table[] = { ... };` 的初始化列表中。`idea_draw_glyph` 输入解码后的 Unicode 码点和基线，paint 为 false 时测宽，返回前进宽度，负值走缺字处理。保留主题和原字号。

## 可复用的资源检查

`python -B scripts/check_ui.py --repo "$REPO" --spec "$SPEC"` 按实际用到的页面填写 JSON，省略无关项。只证实列出的引用，仍需人工检查真实绘制点。每种引擎均可用 `images` 数组列出 original、sha256、translation，路径相对仓库，原图摘要取自开工清点。

```json
{"engine":"raylib","frames":{"controls.atlas":["button_up","button_down"]},"capacity":{"textures":[5,8]}}
```

容量两数来自实际峰值估算及锁定配置，示例值不能当作限额。GSP 在构建前仅检查绑定，构建后加 `--build "$PROJECT/build"`，只生成一次固件。下例的路径数组、字段名和下标按本版产物选择。字体配置与控件分开时，另传相对源 JSON 根的 charset_path。字符表支持字符串或码点数组，其他格式按实际结构人工核对。

```json
{"engine":"gsp","bindings":[{"file":"ui/main.json","path":["objects",0],"target":"text"}],
 "fonts":[{"execution":"esp-idf/main/gsp_gen_bundle/scene0/main.execution.json","path":["fonts",0],"size_path":["size"],"size":18,"chars_path":["charset"],"text":"温度 0123456789°C"}]}
```

图像切换 binding 的 target 用 visible。仅有绑定时 execution_checked 为 false，不得标记为编译字符集通过。

默认跟随系统。选择与系统一致的语言时，仅清除本应用默认 NVS 的 `lang` 覆盖值，其他选择保存在应用命名空间。保存后重新读取覆盖状态。应用 NVS 异常时记录错误，优先显示可读的系统语言，否则使用应用默认语言。
