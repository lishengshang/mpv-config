# 在途工作与已知问题

## Windows 发行与迁移

- GitHub 的正式版 r7 仍缺 uosc 的在线字幕搜索辅助程序。统一版的字幕下载入口由 `sub_assrt` 提供，翻译可直接选择外部 SRT。[Windows 使用指南](docs/windows-guide.md)
- 在另一台干净 Windows 机器手动装入 Whisper 和 VS，再核对播放续播、字幕与设置迁移。DirectML 预设仍需 AMD 或 Intel 实机覆盖。

## 待验证的播放场景

| 功能 | 仍需验证 |
| --- | --- |
| GPU 增强 | 补测发行包其余 RTX 预设、真实 1080p 和 4K 片源、长时播放与主观画质。DML、HDR 和其他显卡需分别测试。[GPU 指南](docs/gpu-setup.md) |
| AI 字幕 | 人工抽查连贯提速档的长课程中文文本。用真实日语长片、带背景音乐的片段检查识别和音画同步。长时翻译的服务限流、原生保存窗口及覆盖确认仍需实测。[字幕指南](docs/ai-subtitles.md) |
| Windows HDR 切换 | 在有 HDR 显示器、已配置 HDRTray 的机器上检查 `toggleHDR` 的自动切换及播放结束后的恢复。 |
| 蓝光 ISO | 用真实蓝光 ISO 检查 `auto_bluray` 的打开和播放。 |
