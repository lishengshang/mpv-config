# 配置检查

如果播放器目录里有 `start-mpv.cmd`，按下面的 **Base** 步骤安装或迁移。直接使用仓库 `portable_config` 的是**进阶配置**，右键菜单里有「工具与高级」。如果刚改过配置或快捷键，可直接看[检查范围](#检查范围)。

除特别说明外，命令都在 `portable_config` 目录的 PowerShell 中执行。示例中的 `python` 也可以换成播放器附带的 `..\python.exe`（如有）。

## 组件安装与迁移

### Base 入口

- **普通播放**只需解压整个 Base 包，双击 `start-mpv.cmd`，再打开视频。
- **生成字幕**时按 `Alt+f`，或打开「字幕 → AI 字幕…」。首次安装页会列出下载量、预计占用和可用空间。选 CPU 或兼容的 NVIDIA CUDA，完成后重开播放器，再按 `Alt+f`。识别、翻译与导出见 [AI 字幕](ai-subtitles.md)。
- **RTX 画质增强**可从右键「扩展… → RTX 画质增强」安装，也可双击与 `mpv.exe` 同级的 `first-setup.cmd`，选择 `NVIDIA RTX (VapourSynth)`。完成后用 `start-mpv.cmd` 重开播放器。支持的预设、显卡与模型要求见 [GPU 使用与部署](gpu-setup.md)。

在「扩展…」中选择「关闭」会保留已下载的组件和已生成的字幕。「恢复上次配置」恢复上一次的启用状态和路径设置。需要修复运行时，请重新选择安装。

**下载中断或安装失败**时，从播放器目录双击 `first-setup.cmd` 重试并查看错误提示。安装器会复用 `portable_config/cache/first-setup/downloads/` 中校验通过的文件。若已保存原始安装文件，可在播放器目录运行以下命令，将路径换成实际下载目录。保留原始文件名，大小和 SHA-256 须与本版清单相符。

```powershell
.\first-setup.cmd -Action Whisper -Device cpu -DownloadDirectory 'X:\downloads'
```

RTX 安装遇到同名 DLL 内容冲突时，把 Base 解压到另一个空目录后再安装。整体移动已安装的 Base 后，仍从新目录的 `start-mpv.cmd` 启动。

### 从旧版迁移

1. 将 Base 解压到与旧播放器分开的新目录。打开新目录的 `first-setup.cmd`，选 `Migrate from an older player`，输入旧 `mpv.exe` 所在目录。
2. 根据检测结果，分别选择是否复制播放进度、字幕和个人文件，是否保存旧 `local.conf`，以及是否恢复 Whisper 或 RTX。输入 `y` 确认当前项目，直接回车跳过。迁移器只读取旧目录，同名目标文件优先保留。
3. 用新目录的 `start-mpv.cmd` 打开一部以前看过的视频，核对进度和字幕。进度在 `portable_config/state/watch_later/`，旧字幕缓存中已生成的字幕在 `portable_config/files/subtitles/`。移动或改名后的片源可能需要重新生成字幕。
4. 如果保存了私人配置，从 `portable_config/state/local-before-migration.conf` 挑选仍需使用的设置，手动合入新 `local.conf`。Base 的迁移菜单支持 Whisper 和 RTX，Qwen、SenseVoice 可继续在旧播放器或进阶配置中使用。

### 旧发行包与离线组件

已有可信离线组件包时，双击包内的 `install-components.cmd`，或在匹配版本的配置中打开 `tools/components.cmd`，选择检查、从清单安装或修复迁移路径。目标目录需有 `mpv.exe` 和对应的 `portable_config`。安装时选包内 `catalog.json`，分卷与清单保持原有目录结构。播放器旁没有可用的 Python 3.12 或以上版本时，工具也需要清单来取得引导环境。

旧包整体搬家后选 `Repair paths after moving player`。离线工具管理的 VS 从生成的 `mpv-components.cmd` 启动。安装记录保存在 `state/components/`。如果报告共享 DLL 冲突，请选与播放器匹配的组件版本。常用命令如下，将示例路径换成实际位置。

```powershell
.\tools\components.ps1 -Action Status
.\tools\components.ps1 -Action Install -Catalog 'X:\offline\catalog.json'
.\tools\components.ps1 -Action Configure -MpvRoot 'X:\moved-player'
```

要为已有环境制作离线包，可用 `python tools/maintenance/components.py export --help` 查看来源路径参数，用 `python tools/maintenance/components.py prepare --help` 查看分卷选项。两个子命令均要求输出到新目录。导出的本机环境可能占用数十 GB，公开分发前还需核实每个组件和模型的来源、许可及目标播放器兼容性。

## 工具目录

| 要做的事 | 用哪个工具 |
| --- | --- |
| 检查配置引用、快捷键、脚本消息 | 双击 `tools/check-config.cmd`，或按下节选择检查模式 |
| 检查 GPU 预设能否实际输出画面 | 双击 `tools/verify-gpu.cmd`。重型预设首次编译可能耗时较长 |
| 为进阶配置导入已有 VS 运行时 | `tools/install-vs-runtime.cmd`，操作与依赖见 [GPU 使用与部署](gpu-setup.md) |
| 为进阶配置设置字幕后端和模型 | `tools/setup-ai-subtitles.ps1`，见 [AI 字幕](ai-subtitles.md#统一安装与目录) |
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

**关闭网页遥控。** 进阶配置会自动加载 `simple-mpv-webui`。仓库的 `script-opts/webui.conf` 默认监听 IPv4 端口 8060，未设置登录认证。如果不用网页遥控，在 `local.conf` 中单独加一行 `script-opts-append=webui-disable=yes`，再重启播放器。Base 默认只加载指定脚本，其中不含网页遥控。

## 统一诊断与播放采样

**进阶配置**中打开「工具与高级 → 维护 → 诊断与播放性能…」。组件诊断会列出配置接线、Bilateral 的 VS 依赖、Qwen 的 Python/CUDA、FFmpeg 和 NVIDIA 驱动等检查项。点「打开报告目录」查看 `cache/player-health/` 下的结果，逐项看 `ok` 和错误信息。Whisper 和 Qwen 的实际识别需另用一段有对白的视频测试。

比较画质预设时，先在默认配置采样，再对同一片段启用目标预设，保持起点、窗口、解码方式和驱动一致。菜单默认预热 2 秒、采样 30 秒，期间请连续播放，避免暂停、跳转或调整窗口和滤镜。命令行也可重复比较同一段视频。

```powershell
python tools/tests/benchmark_playback.py --media 'X:/media/sample.mkv' --start 60 --seconds 30
python tools/tests/benchmark_playback.py --media 'X:/media/sample.mkv' --start 60 --seconds 30 --preset NR_BILATERAL_CUDA
```

先看采样是否有效，再比较丢帧、媒体时间推进和视频输出（VO）耗时。VO 耗时只覆盖渲染的一部分，无法直接换算成滤镜帧率。命令行工具固定窗口并关闭音频，音画同步需在日常播放中检查。

## 上游脚本与着色器维护

**进阶配置**中按大写 `M`，或点「工具与高级 → 维护 → 检查脚本与着色器更新…」，会根据 `manager.json` 获取上游文件并显示预览。检查「新增」「可更新」「本地差异，保留」，选择「应用安全更新并备份」后重启播放器。与已记录上游版本不同的本地文件会保留，可单独比较改动。

需要恢复旧文件时，先退出播放器，再根据 `cache/manager/backups/` 对应批次中的 `manifest.json` 找到目标路径及原文件的 `.old` 备份。

## 上游定期检查

整套配置的同步由 GitHub Actions 的 `Weekly upstream pull request` 处理。工作流计划于北京时间每周一 10:17 检查 `dyphire/mpv-config:master`，也可手动运行。它将本仓库的 `master` 快进到上游提交。当 `dev` 尚未包含这些提交时，建立或更新 `master → dev` 的 PR。手动关闭过的同一版本会保留关闭状态。

从 Git 工作区运行 `python tools/maintenance/upstream_sync.py` 可获取引用并预览待合入的提交。`--publish` 会推送镜像分支并按需创建 PR。遇到历史分叉时先检查 `master` 上的独有提交。审查、处理冲突并验证本地定制后，选择 **Create a merge commit** 保留上游提交关系。

## CI 与验收

仓库的 `Configuration checks` 工作流在 Windows 和 Ubuntu 上检查配置引用，并运行字幕、组件、GPU 自检工具、发行与上游同步的离线回归。在本机可针对改动运行相应测试，例如 `python tools/tests/test_check_config.py ReferenceChecks WiringChecks`。离线检查之外，涉及播放的改动还需在真实播放器中触发功能，切到下一文件并确认恢复行为。

### 菜单与设置保留回归

进阶配置运行 `python tools/tests/test_menu_ui.py --full` 检查实际菜单、文件切换与设置恢复。核对 Base 时，在**解压后的候选包**的 `portable_config` 中运行 `python tools/tests/test_menu_ui.py --base --software-renderer --local-media`，该测试使用播放器目录的 FFmpeg 生成片源。

检查倍速时留意两种配置的默认值。Base 会在播放下一文件时重置倍速。进阶配置默认沿用倍速和音量，可用 `Ctrl+R` 或「工具与高级 → 播放设置 → 下一文件的设置保留策略」切换策略。如果下一文件有单独保存的播放记录，还应核对其恢复值。

### 目录与扩展维护

修改 Base 的默认选项、快捷键或菜单时，编辑 `release/base/` 下的模板。打包时会用它们生成发行目录的 `mpv.conf`、`input.conf` 和 uosc 选项。扩展的脚本、消息和安装动作在 `release/base/extensions.json` 登记，安装器写入 `state/whisper.conf` 或 `state/rtx.conf`。变更下载来源时，同时核对 `tools/first-setup-sources.json` 里的版本、大小和 SHA-256，并在候选包里试一次安装、启用、关闭和恢复。

## 正式版跟随与预发布

`Official mpv prerelease` 工作流计划于北京时间每天 11:23 检查 mpv 官方正式 tag，也可在 Actions 中手动指定 `mpv_tag`。本项目以该版本构建 Windows 播放器。`release/manifest.json` 登记配置修订号、构建依赖、特定 tag 的补丁和必需的播放器能力。同一 mpv 版本的配置更新通过增加 `revision` 区分。可在源码目录查看本轮计划。

```powershell
python tools/release/release.py plan --allow-dirty --output cache/release-plan.json
```

这条命令查询上游并把计划写到本机。工作区有未提交修改时生成的计划仅供核对。发行流程依次组装播放器、检查基础播放与菜单、生成 ZIP，并将最终 ZIP 解压到新路径复测。通过后，工作流将候选包发布为预发布版本。

人工转正式版前，从实际下载的 ZIP 验证基础播放和旧版迁移，启用 Whisper 检查字幕生成、缓存和取消，再检查随版本提供的 RTX 预设能否产出画面，并在另一台干净的 Windows 机器上部署。Release 说明应写清硬件、组件版本和未覆盖的范围，方便使用者判断自己的环境是否适用。
