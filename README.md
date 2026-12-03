# mpv Windows 便携配置

本项目由 lishengshang 维护，基于 dyphire 的 mpv 配置，面向 Windows x64。发行包与仓库使用同一套播放菜单、快捷键、字幕和画质预设。普通播放可以直接使用，语音识别模型和 VapourSynth 等组件按需自行安装。[项目上游](https://github.com/dyphire/mpv-config)

### 第一次使用

1. 在发行页下载 `player-…-windows-x64.zip`，完整解压到一个新文件夹。双击 `MPV/start-mpv.cmd`，将视频拖入窗口，右键打开菜单。[下载 Windows 发行包](https://github.com/lishengshang/mpv-config/releases)
2. 已有外部 SRT 可直接翻译。没有字幕时，可按需安装本地识别模型生成原文。日常键位、画质增强、旧版迁移和排错见 [Windows 使用指南](docs/windows-guide.md)。

从源码部署时，准备支持 `gpu-next` 和 D3D11 的 Windows x64 mpv，把本仓库放在 `mpv.exe` 同级的 `portable_config/` 下，保留播放器构建随附的 DLL。机器路径和私人选项放入 `local.conf`。[mpv 官方下载](https://mpv.io/installation/) · [个人配置示例](local.conf.example)

常用配置入口有[菜单与快捷键](input.conf)、[全局选项](mpv.conf)、[配置组](profiles.conf)和 [VS 预设与模型](vs/README.md)。仓库维护与诊断见[配置检查](docs/config-checks.md)。

### 预览

以下保留原配置上游的历史截图，展示原有界面；当前功能、键位与验收范围以本仓库说明为准。

 ![image-20231103224421000](https://cdn.jsdelivr.net/gh/dyphire/PicGo/img/2023/11/03/image-20231103224421000.png)

![image-20231103224540075](https://cdn.jsdelivr.net/gh/dyphire/PicGo/img/2023/11/03/image-20231103224540075.png)

![image-20231103224557019](https://cdn.jsdelivr.net/gh/dyphire/PicGo/img/2023/11/03/image-20231103224557019.png)

| 拼音搜索（支持首字母）                                                                                    | 字幕下载                                                                                           |
| ---------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| ![image](https://cdn.jsdelivr.net/gh/dyphire/PicGo/img/2023/11/03/image-20231103224614449.png) | ![image](https://cdn.jsdelivr.net/gh/dyphire/PicGo/img/2023/11/03/image-20231103224721066.png) |

### 参考

* [hooke007 配置手册](https://hooke007.github.io/mpv-lazy/mpv.html)
* [mpv 原版官方的开发版手册（英文）](https://mpv.io/manual/master/)
* [mpv 官方文档的汉化版-hooke007](https://github.com/hooke007/mpv_doc-CN)

### 致谢

* [dyphire/mpv-config](https://github.com/dyphire/mpv-config)：本项目的配置基础、脚本整合与原预览截图。
* [mpv](https://github.com/mpv-player/mpv)、[uosc](https://github.com/tomasklaen/uosc) 及随仓库提供的第三方脚本、着色器作者。
* [mpv_PlayKit / k7sfunc](https://github.com/hooke007/mpv_PlayKit)、[vs-mlrt](https://github.com/AmusementClub/vs-mlrt)、[ArtCNN](https://github.com/Artoriuz/ArtCNN)：可选 GPU 增强所用的预设基础、推理组件与模型/着色器。
* [faster-whisper-xxl](https://github.com/Purfview/whisper-standalone-win)、[Qwen3-ASR](https://github.com/QwenLM/Qwen3-ASR)：AI 字幕所用的外部识别后端。

第三方组件沿用各自许可，详见 [LICENSE.MD](LICENSE.MD)、组件目录内的许可证与源码声明；独立维护不改变这些组件的来源与署名。
