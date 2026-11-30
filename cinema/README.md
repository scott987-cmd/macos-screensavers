# v1.2.0 的十个电影镜头

当前八款纯代码重制版的场景和渲染指令见[三维镜头源码](../procedural/README.md)。

电影版保留十个题材，分别按海景、街拍、工艺微距、野生动物、航拍、体育、建筑、雪山、产品和水下摄影来构图。所有安装包都离线播放 1920 × 1080、24 fps 的无声影片。

## 镜头与源素材

钟芯与黑胶由本仓库的 Blender 脚本建模、打光并逐帧渲染。其余八款使用 HappyHorse 1.1 文生视频生成镜头，是合成影像。每款的摄影设计、使用的制作方法和输入分镜保存在 [shots.json](shots.json)。[查看成片预览](https://github.com/scott987-cmd/macos-screensavers/releases/download/v1.2.0/Cinematic-Preview.mp4)

[下载镜头原件](https://github.com/scott987-cmd/macos-screensavers/releases/download/v1.2.0/Cinematic-Masters.zip) 后解压，会得到包含十个无声 MP4 的 `masters/` 目录。这套文件保留了编排循环前的镜头。无需访问生成服务就可以重做剪辑和安装包。在线模型的版本与采样可能改变结果，原件是重现本次发行内容的输入。

## 从原件重做一款

在仓库根目录执行，环境需要 Python、NumPy、OpenCV 和带 libx264 的 FFmpeg。最后一步构建原生插件，需要 macOS 及 Apple 命令行开发工具。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install numpy opencv-python-headless
python cinema/finish.py RainTram masters/RainTram.mp4 dist/RainTram.mp4
python tools/build.py RainTram --video dist/RainTram.mp4 --output dist
```

[edits.json](edits.json) 记录发行成片用到的帧号。视点与主体位置相近的首尾可以先用双向光流配准，再移交画面。运动方向明确的镜头可以在动作中剪入细节，指定更紧的构图，并把文件边界放在连续运动的片段内。彩窗镜头沿空间路径推进、减速并退回，两端对相邻帧进行时间插值。两段按周期建模的三维镜头直接使用完整帧序列。每款的实际帧数和播放时长见[本版作品目录](https://github.com/scott987-cmd/macos-screensavers/blob/v1.2.0/catalog.json)。

## 从三维模型渲染

`tabletop.py` 包含所有网格、材质、灯光、摄影机和姿态函数。钟芯使用齿数为 35、20、16 的三个相邻轮，设置齿槽相位并按反向转速比驱动，游丝摆轮另行振荡。唱盘在 12 秒内转九周，相当于 45 rpm。镜头可见的唱纹带、唱头、针尖、接线和反光条光源均在场景中构造。使用 Blender 5.2；有 Metal 设备时使用 GPU，也可在 CPU 上渲染。

```sh
blender -b --factory-startup --python-exit-code 2 -P cinema/tabletop.py -- BrassCalibre frames/watch --proof --percent 67
blender -b --factory-startup --python-exit-code 2 -P cinema/tabletop.py -- BrassCalibre frames/watch
ffmpeg -framerate 24 -start_number 1 -i frames/watch/frame-%04d.jpg -frames:v 288 \
  -vf 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p' \
  -c:v libx264 -preset veryfast -crf 15 -colorspace bt709 -color_trc bt709 \
  -color_primaries bt709 -movflags +faststart BrassCalibre.mp4
```

将场景名换成 `VelvetGroove` 并使用另一输出目录即可渲染黑胶。每个场景独立设置透视、焦距、对焦位置与周期性轨迹。制作时使用 16 个 Cycles 采样与 OpenImageDenoise。可用 `--resume` 跳过已有帧、`--start` 与 `--end` 分段渲染，兼容设备还可用 `--gpu-denoise`。设备与降噪实现会产生细小的像素差异。
