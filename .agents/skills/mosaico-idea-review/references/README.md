# 验收参考快照

开工时联网同步一次，以 `~/Desktop/esp-mosaico-vibe-official` 当时的官方 main 及其配套提交为准。LOCK 为成果目录内的绝对路径 `deliverables/<idea-slug>/versions.lock.json`，放在 repo 和发布包之外。续做同一任务直接复用，另开任务用新的文件名并保留旧记录。同步失败不得声称已锁定最新版。在本 skill 目录运行 `python scripts/refresh_references.py --lock-file "$LOCK"`。单独使用 --check 仍会联网，仅供手动维护。

构建后、打包前只在本地对照开工记录。Raylib 项目使用含 PyYAML 的 Python，并加 `--engine-root "<本次使用的引擎缓存目录>"`。缺记录或不一致时停止打包，列出差异并恢复锁定版本。禁止查询远端、刷新锁或因上游变化重编。详见 [验收流程](../SKILL.md)。
