# 配置、诊断与发行维护

播放、字幕、画质增强和迁移步骤见 [Windows 使用指南](windows-guide.md)。

除特别说明外，命令都在 `portable_config` 目录的 PowerShell 中执行。示例中的 `python` 也可以换成播放器附带的 `..\python.exe`（如有）。

## 组件安装与迁移

[Windows 使用指南](windows-guide.md#个人配置与迁移)说明用户如何安装附加依赖、迁移个人数据和加载已有模型。

已有可信离线组件包时，可运行包内的 `install-components.cmd`，或用 `tools/components.cmd` 选择包内的 `catalog.json`。导出和分卷的参数分别用 `python tools/maintenance/components.py export --help` 和 `python tools/maintenance/components.py prepare --help` 查询。请指定尚未创建的输出目录。公开分发前需核对组件许可、来源和播放器兼容性。

## 工具目录

| 要做的事 | 用哪个工具 |
| --- | --- |
| 检查配置引用、快捷键、脚本消息 | 双击 `tools/check-config.cmd`，或按下节选择检查模式 |
| 检查 GPU 预设能否实际输出画面 | 双击 `tools/verify-gpu.cmd`。重型预设首次编译可能耗时较长 |
| 导入已有 VS 运行时 | `tools/install-vs-runtime.cmd`，操作与依赖见 [Windows 使用指南](windows-guide.md#画质增强) |
| 设置字幕后端和模型 | `tools/setup-ai-subtitles.ps1`，见 [Windows 使用指南](windows-guide.md#字幕) |
| 导出配置或本机 VS 附加包 | `tools/export-config.ps1`、`tools/export-vs-addon.ps1` |

顶层脚本会调用 `tools/runtime/` 和 `tools/maintenance/` 中的实现。手动复制配置时请带上整个 `tools/`。

## 检查范围

双击 `tools/check-config.cmd` 会同时进行离线检查和 mpv 原生解析。命令行默认只做离线检查，适合手边只有配置文件时使用。需要 Python 3.10 或以上版本，启动器优先使用播放器目录内的 `python.exe`，也支持系统 Python。

```powershell
.\tools\check-config.ps1
.\tools\check-config.ps1 -Mpv -Verbose
```

如果系统限制直接执行 PowerShell 脚本，可用 `powershell -NoProfile -ExecutionPolicy Bypass -File tools/check-config.ps1 -Mpv`。播放器与配置不在相邻目录时，用 `-MpvRoot` 指向播放器目录，`-ConfigRoot` 指向配置目录。需要机器可读的输出时加 `-Json`。

| 检查结果 | 如何处理 |
| --- | --- |
| 引用文件、profile 或路径缺失 | 按输出的文件名和行号检查 `include`、profile 名和指向 VS、shader、ICC 的路径。检查器跳过私人 `local.conf` |
| 快捷键冲突、命令参数错误 | 用 `-Mpv` 让 mpv 解析实际键名和命令。例如，同一组中的 `CTRL+SHIFT+a` 与 `CTRL+A` 可能指向同一个键 |
| 脚本消息或按键绑定待验证 | 检查脚本名称和消息参数，再用实际媒体触发操作。长按、双击、条件注册与强制绑定的优先级需要在播放器中确认 |

返回码 0 表示检查完成且没有错误，1 表示发现 `ERROR`，2 表示启动器找不到 Python。字幕是否生成、GPU 预设能否产帧，需用对应功能验证。

## 统一诊断与播放采样

打开「工具与高级 → 维护 → 诊断与播放性能…」。组件诊断会列出配置接线、Bilateral 的 VS 依赖、Qwen 的 Python/CUDA、FFmpeg 和 NVIDIA 驱动等检查项。点「打开报告目录」查看 `cache/player-health/` 下的结果，逐项看 `ok` 和错误信息。Whisper 和 Qwen 的实际识别需另用一段有对白的视频测试。

比较画质预设时，先在默认配置采样，再对同一片段启用目标预设，保持起点、窗口、解码方式和驱动一致。菜单默认预热 2 秒、采样 30 秒，期间请连续播放，避免暂停、跳转或调整窗口和滤镜。命令行也可重复比较同一段视频。

```powershell
python tools/tests/benchmark_playback.py --media 'X:/media/sample.mkv' --start 60 --seconds 30
python tools/tests/benchmark_playback.py --media 'X:/media/sample.mkv' --start 60 --seconds 30 --preset NR_BILATERAL_CUDA
```

先看采样是否有效，再比较丢帧、媒体时间推进和视频输出（VO）耗时。VO 耗时只覆盖渲染的一部分，无法直接换算成滤镜帧率。命令行工具固定窗口并关闭音频，音画同步需在日常播放中检查。

## 上游脚本与着色器维护

按大写 `M`，或点「工具与高级 → 维护 → 检查脚本与着色器更新…」，会根据 `manager.json` 获取上游文件并显示预览。检查「新增」「可更新」「本地差异，保留」，选择「应用安全更新并备份」后重启播放器。与已记录上游版本不同的本地文件会保留，可单独比较改动。

需要恢复旧文件时，先退出播放器，再根据 `cache/manager/backups/` 对应批次中的 `manifest.json` 找到目标路径及原文件的 `.old` 备份。

## 上游定期检查

整套配置的同步由 GitHub Actions 的 `Weekly upstream pull request` 处理。工作流计划于北京时间每周一 10:17 检查 `dyphire/mpv-config:master`，也可手动运行。它将本仓库的 `master` 快进到上游提交。当 `dev` 尚未包含这些提交时，建立或更新 `master → dev` 的 PR。手动关闭过的同一版本会保留关闭状态。

从 Git 工作区运行 `python tools/maintenance/upstream_sync.py` 可获取引用并预览待合入的提交。`--publish` 会推送镜像分支并按需创建 PR。遇到历史分叉时先检查 `master` 上的独有提交。审查、处理冲突并验证本地定制后，选择 **Create a merge commit** 保留上游提交关系。

## CI 与验收

仓库的 `Configuration checks` 工作流在 Windows 和 Ubuntu 上检查配置引用，并运行字幕、组件、GPU 自检工具、发行与上游同步的离线回归。在本机可针对改动运行相应测试，例如 `python tools/tests/test_check_config.py ReferenceChecks WiringChecks`。离线检查之外，涉及播放的改动还需在真实播放器中触发功能，切到下一文件并确认恢复行为。

### 菜单与设置保留回归

Windows 候选包直接加载仓库的 `mpv.conf`、`input.conf` 与 uosc 选项。需要核对实际菜单、文件切换和设置恢复时，在解压后的 `portable_config` 中运行 `python tools/tests/test_menu_ui.py --full --software-renderer --local-media`，由同级的 FFmpeg 生成片源。

默认沿用倍速和音量。可用 `Ctrl+R` 或「工具与高级 → 播放设置 → 下一文件的设置保留策略」切换。若下一文件有单独保存的播放记录，也应核对其恢复值。

### 目录与扩展维护

主配置、菜单和脚本选项也是发行包的配置入口。播放器归档不含额外的识别运行时、VS 运行时或模型权重。用户主动运行 `first-setup.cmd` 时才下载所选依赖。修改下载来源需同步核对 `tools/first-setup-sources.json` 中的版本、大小和 SHA-256。

## 正式版跟随与预发布

`Official mpv prerelease` 工作流计划于北京时间每天 11:23 检查 mpv 官方正式 tag，也可在 Actions 中手动指定 `mpv_tag`。本项目以该版本构建 Windows 播放器。`release/manifest.json` 登记配置修订号、构建依赖、特定 tag 的补丁和必需的播放器能力。同一 mpv 版本的配置更新通过增加 `revision` 区分。可在源码目录查看本轮计划。

```powershell
python tools/release/release.py plan --allow-dirty --output cache/release-plan.json
```

这条命令查询上游并把计划写到本机。工作区有未提交修改时生成的计划仅供核对。发行流程依次组装播放器、检查基础播放与菜单、生成 ZIP，并将最终 ZIP 解压到新路径复测。通过后，工作流将候选包发布为预发布版本。

人工转正式版前，从实际下载的 ZIP 验证基础播放和旧版迁移，单独准备 Whisper 以核对字幕生成、缓存和取消，再装入对应 VS 运行时和模型检查 RTX 预设能否产出画面，并在另一台干净的 Windows 机器上部署。Release 说明应写清硬件、组件版本和未覆盖的范围，方便使用者判断自己的环境是否适用。
