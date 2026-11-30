# GPT-6.2 Astra 写代码，离视频模型还有多远？

55 秒对照短片为 X 的手机信息流剪辑。上方是 GPT-6.2 Astra 编写 Python 和 Metal 后由 Mac 渲染的成片，下方是 HappyHorse 1.1 按分镜生成的成片。影片选取八组同题材的屏保，各自保留原构图、原速和摄影机运动。每组是两次独立创作，结论限于片中选段。

[观看或下载宣传片](https://github.com/scott987-cmd/macos-screensavers/releases/download/showcase-v1/Astra-vs-HappyHorse-X.mp4) · [下载两版共 16 款屏保](https://github.com/scott987-cmd/macos-screensavers/releases/download/showcase-v1/Dual-Edition-Screensavers.zip) · [X 配文](X-post.txt)

<a href="https://github.com/scott987-cmd/macos-screensavers/releases/download/showcase-v1/Astra-vs-HappyHorse-X.mp4"><img src="Poster.jpg" width="300" alt="宣传片封面，上方为代码渲染的锦鲤，下方为视频模型生成的锦鲤"></a>

## 看哪里

| 时间 | 镜头 | 观察点 |
| --- | --- | --- |
| 00:00–00:04 | 开场 · 锦鲤 | 鱼侧身时，鳞片怎样接住水面的光 |
| 00:04–00:10.5 | 潮汐灯塔 | 浪头撞上礁石，水体怎样碎成泡沫和雾 |
| 00:10.5–00:15.5 | 雨巷电车 | 车窗的暖光怎样被路面积水打散 |
| 00:15.5–00:20.5 | 沙海驼铃 | 驼队的大小与远处沙脊的疏密 |
| 00:20.5–00:25.5 | 雪岭索道 | 裸岩切开雪面后形成的山体层次 |
| 00:25.5–00:31 | 彩窗午后 | 窗面与石板上的透射光 |
| 00:31–00:37 | 红土对打 | 网球压缩、弹起和细土散开的瞬间 |
| 00:37–00:43 | 苇洲飞鹤 | 最外侧飞羽随翼尖张合的细微变化 |
| 00:43–00:50 | 锦鲤回游 | 转身时色斑和细鳞上移动的高光 |
| 00:50–00:55 | 片尾 · 彩窗 | 回看两种光线的落点 |

## 保存与安装

合集内的 `Astra-Code` 包含八款 v1.4.0 纯代码屏保。`HappyHorse-Video` 包含八款视频模型屏保，名称以 `Film.saver` 结尾。每款模型版使用独立的插件标识和类名。解压后可分别双击安装，两版可同时出现在同一台 Mac 的屏幕保护程序列表。两套保留原版成片与海报，短片配乐仅用于宣传片。

[原始代码版发行包](https://github.com/scott987-cmd/macos-screensavers/releases/tag/v1.4.0) · [原始模型版发行包、生成原件与钟芯和唱机](https://github.com/scott987-cmd/macos-screensavers/releases/tag/v1.2.0) · [Python 和 Metal 场景](../procedural/README.md) · [视频模型分镜](../cinema/shots.json)

## 重做宣传片

素材来自两次公开发行。下载其 `Procedural-Screensavers.zip` 和 `Cinematic-Screensavers.zip`。在仓库根目录运行以下命令。组合安装包需要 macOS 和 Apple 命令行开发工具。剪辑需要 Python 3.10+、Pillow、NumPy、FFmpeg（含 libx264）及 macOS 字体 Hiragino Sans GB、宋体和 DIN Alternate。已有双版本合集可直接运行最后一步。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install Pillow numpy
python tools/build_dual_edition.py Procedural-Screensavers.zip Cinematic-Screensavers.zip dist/Dual-Edition-Screensavers.zip
python showcase/film.py dist/Dual-Edition-Screensavers.zip dist/Astra-vs-HappyHorse-X.mp4 --poster dist/Poster.jpg
```

剪辑脚本记录两组素材各自的入点、时长和字幕。配乐由振荡器、短延迟和滤波噪声合成，可独立重建。[剪辑](film.py) · [配乐](score.py)
