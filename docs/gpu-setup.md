# GPU 画质增强

## 安装可选 VS

**Windows Base 发行包**在右键菜单打开「扩展… → RTX 画质增强」，选择「安装或修复 RTX 画质增强」。也可以双击播放器目录里的 `first-setup.cmd`，选 `NVIDIA RTX (VapourSynth)`。安装完成后关闭播放器，用同目录的 `start-mpv.cmd` 重新打开，从「扩展… → RTX 画质增强 → 使用功能」选择方案。启动脚本会为已启用的 RTX 扩展设置 `VSSCRIPT_PATH`，直接双击 `mpv.exe` 可能找不到 VapourSynth。

**源码或进阶配置**从「画质增强 → 画面增强」进入。使用支持 `gpu-next` 的 64 位 mpv 时，可以直接试随配置提供的两款 ArtCNN 着色器，无需安装 Python 或 VapourSynth（VS）。补帧、降噪和 VS 超分需要匹配的运行时、插件，以及所选预设使用的模型。

- 随播放器提供 `first-setup.cmd` 的旧版可以从中安装 NVIDIA RTX 组件，再用 `mpv-components.cmd` 启动。已有离线组件包可使用 `portable_config/tools/components.cmd`，选择包内的 `catalog.json`。[组件安装与迁移](config-checks.md#组件安装与迁移)
- 手动部署时，把上游 `vsNV` 完整解压到独立临时目录，再运行 `portable_config/tools/install-vs-runtime.cmd` 导入到干净的播放器目录。导入后，`python.exe`、`VSScript.dll`、`portable.vs` 和 `vs-plugins/` 应与 `mpv.exe` 同级。自定义 ONNX 模型按预设补齐，ArtCNN 模型放在 `vs-plugins/models/ArtCNN/`。[上游运行时](https://github.com/hooke007/mpv_PlayKit/releases) · [模型对应](../vs/README.md#模型对应)

## 日常操作

打开视频后，按希望改善的画面问题选择方案，进入方案页点「启用此方案」。点「方案说明」可以查看适合的片源和对显卡的要求。

| 想改善什么 | 从哪里开始 |
| --- | --- |
| 低分辨率动画在大窗口里发糊 | 「放大更清楚 → 动画放大 · 省资源」使用轻量 ArtCNN 着色器。只有目标宽、高都超过原画面对应尺寸的 1.3 倍时才会触发，可扩大窗口后对比。 |
| 想让运动更流畅 | 「动作更流畅 → 常用补帧 · RIFE」。动画还可对比 DRBA，留意快速运动时物体边缘有无变形。 |
| 想减轻噪点或修复动画线条 | 「减少噪点」从轻度开始，观察细节是否被抹掉。「动画修复 · 不放大」可保持原有尺寸。 |
| 想同时放大和补帧 | 选「超分＋补帧」。默认仅对高度不超过 720 像素的片源做超分，仅对不超过 32 fps 的片源补帧。 |
| 渐变天空或暗部有色带 | 切换「去色带」。它独立于其他增强，关闭当前增强或切换视频后仍可在此单独开关。 |

进阶配置可用 `Ctrl+Alt+1` 和 `Ctrl+Alt+2` 切换两款 ArtCNN 着色器，Base 请从扩展菜单选择。VS 预设名中的 2× 是模型的放大倍率，部分预设会先缩小片源或限制输出高度。具体模型与进阶键位见 [VapourSynth 预设](../vs/README.md#预设与键位)。

**对比与恢复。** 一次启用一个方案。首次使用 TensorRT（TRT）可能需要构建引擎，显示「正在准备」时可以选择「取消准备」。启用后，在同一片段选择「暂时关闭，对比效果」，再选「切回增强效果（结束对比）」即可观察差异。要撤销这一次的选择，用「关闭当前增强」即可保留其他视频滤镜。下一文件会自动关闭本次增强。「清空滤镜与着色器」会同时影响从其他入口添加的效果，仅在确实要清空相应列表时使用。

## 自检与排错

- **扩展已安装，菜单里没有「使用功能」。** 进入「扩展… → RTX 画质增强」选「启用」，再用 `start-mpv.cmd` 重开。若方案提示缺少 DLL、插件或模型，记下缺失项，再用同一菜单的安装或修复入口处理。
- **着色器显示已启用，画面却没有区别。** 先查看菜单底部问号中的估算倍率，放大窗口后在同一帧来回对比。画面黑边会让估算值与着色器实际使用的倍率有出入。
- **补帧或超分后卡顿。** 双显卡电脑先确认播放器使用 NVIDIA 高性能 GPU，等待首次引擎构建结束，再用同一片段对比开关前后的流畅度。换机时保留 ONNX 模型，让新显卡和驱动重新构建 TRT 引擎。DirectML 对照预设、HDR 片源和其他 GPU 的效果仍需在目标设备确认。[播放采样](config-checks.md#统一诊断与播放采样)

要确认某个预设能在这台电脑上输出画面，可在播放器的 `portable_config` 目录打开 PowerShell。下面以 RIFE 为例，使用扩展随附的便携 Python 和 VS，并为首次构建留出 600 秒。

```powershell
$env:VSSCRIPT_PATH = (Resolve-Path '..\VSScript.dll').Path
powershell -NoProfile -ExecutionPolicy Bypass -File tools/verify-gpu.ps1 -Run -Kind vs -Preset MEMC_RIFE_TRT -Timeout 600
```

去掉 `-Run` 可只检查安装和列出匹配的预设。要检查着色器，将 `-Kind vs -Preset MEMC_RIFE_TRT` 换成 `-Kind shader -Preset ArtCNN_C4F16`。VS 自检会用测试图生成并检查三帧，着色器自检会检查两倍窗口中的截图和渲染日志。结果中列出报告路径；实际影片能否实时播放，仍需用对应的分辨率、片段和显卡试播。
