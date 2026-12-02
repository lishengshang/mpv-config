# 在途工作与已知问题

## Base 发行与迁移

- 在另一台干净的 Windows 机器上解压 Base，复测首次启动、Whisper 安装和旧版迁移。迁移后核对播放进度、已生成字幕和个人配置副本，并在移动播放器目录后再试一次。[组件安装与迁移](docs/config-checks.md#组件安装与迁移)
- r7 的在线字幕搜索依赖 `ziggy-windows.exe`，发行包缺少这个文件。后续发行需补齐依赖或调整菜单。当前可从右键菜单加载本地字幕。[字幕使用说明](docs/ai-subtitles.md)
- 公开离线组件仍待补齐。[`release/manifest.json`](release/manifest.json) 的 `components` 列表为空。打包前需核实 Faster-Whisper-XXL 的再分发授权，并补全 FFmpeg、VS、模型及依赖的来源和随包许可材料。Base 联网按需安装的组件另见[组件安装与迁移](docs/config-checks.md#组件安装与迁移)。

## 待验证的播放场景

| 功能 | 仍需验证 |
| --- | --- |
| GPU 增强 | 补测发行包其余 RTX 预设、真实 1080p 和 4K 片源、长时播放与主观画质。DML、HDR 和其他显卡需分别测试。[GPU 指南](docs/gpu-setup.md) |
| AI 字幕 | 人工抽查连贯提速档的长课程中文文本。用真实日语长片、带背景音乐的片段检查识别和音画同步。长时翻译的服务限流、原生保存窗口及覆盖确认仍需实测。[字幕指南](docs/ai-subtitles.md) |
| Windows HDR 切换 | 在有 HDR 显示器、已配置 HDRTray 的机器上检查 `toggleHDR` 的自动切换及播放结束后的恢复。 |
| 蓝光 ISO | 用真实蓝光 ISO 检查 `auto_bluray` 的打开和播放。 |
