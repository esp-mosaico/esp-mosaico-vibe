# 按来源选择下载路径

复用已有配置。完全离线时跳过探测，核对本地 checkout、缓存、版本和归档摘要。
只有 GitHub 不通时，单独判断 Git、HTTP 归档、Registry 与 Python 包源的可用性。
只探测当前任务所需仓库。不要把 SDK 镜像可用视为 Mosaico 仓库也可用。

## Git

在允许联网时，先确认目标仓库与所需版本。可以用 `git ls-remote` 对比
原仓库与可信镜像的目标分支或标签。下载后核对实际提交。示例仅适用于已确认收录的 SDK：

```sh
git clone https://git.espressif.com.cn/espressif/esp-idf.git YOUR_INSTALL_PATH
```

子模块仍可能使用其他来源。逐个检查失败项，按实际 URL 和模块名选择已验证的镜像。
在父仓库中用一次命令覆盖指定模块，不改变其他仓库的配置：

```sh
git -c submodule.MODULE_NAME.url=VERIFIED_URL submodule update --init -- MODULE_PATH
```

先确认原目录无冲突。保留已有全局 URL 重写、代理和凭据，诊断时不要输出密钥。
若现有重写影响当前任务，使用独立环境或经确认的其他来源，避免永久改动。
Git URL 重写不处理 codeload 归档。缺少锁定版本时报告真实缺项，继续可用步骤。

## Python

使用现有虚拟环境或专用环境。若需要备用源，只为本次 pip 命令指定
`--index-url VERIFIED_INDEX`，或仅在安装子进程传入 `PIP_INDEX_URL`。
uv 使用子进程的 `UV_DEFAULT_INDEX`。离线使用已有 wheel 或 uv 缓存，
不自动改写持久配置、移除用户镜像或关闭证书验证。
