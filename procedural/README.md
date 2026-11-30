# 八个纯代码三维镜头

每个场景从空网格开始。Python 用 NumPy 构建几何体并计算每帧的骨架、物体和摄影机变换，Metal 在 Mac 的 GPU 上绘制阴影、材质、反射和景深，FFmpeg 将连续帧编码为屏保影片。重新渲染只需这份源码和工具链。安装后的屏保离线播放成片。

| 作品 | 周期 | 镜头与运动 |
| --- | ---: | --- |
| [潮汐灯塔](coast.py) | 16 秒 | 摄影机贴近波面，四组不同波长和方向的波列叠加，坡度控制反射，雾中灯束随灯室旋转。 |
| [雨巷电车](street.py) | 18 秒 | 两辆双层电车在独立轨道上交会。湿路用关于路面的镜像摄影机再绘制一次街景，路面纹理扰动倒影。 |
| [苇洲飞鹤](marsh.py) | 16 秒 | 黑白长焦跟随三只飞鹤。肩翼和腕翼分段振荡，分叉的初级飞羽逐片建模。芦苇以周期平铺实现长距离跟拍。 |
| [沙海驼铃](dunes.py) | 20 秒 | 八头骆驼沿起伏的脊线前行，向导牵引头驼。摄影机以斜俯视角随行 48 个世界单位，周期地形在画面边界衔接。 |
| [红土对打](court.py) | 12 秒 | 球心沿分段抛物线升落，触地时球体压缩，红土颗粒分别沿短抛物线飞起。贴地镜头同时看到球缝、鞋底和远端球网。 |
| [彩窗午后](nave.py) | 24 秒 | 石柱、交叉肋拱与彩窗按开间排列。每条光线向窗面求交，尖拱、窗棂与玻璃着色决定光束和地面投影。 |
| [雪岭索道](alpine.py) | 20 秒 | 机位横向跟随悬挂吊厢，车轮沿垂曲承载索运动。谷底溪流、近坡与高海拔积雪使用独立几何或材质。 |
| [锦鲤回游](pond.py) | 18 秒 | 水下广角观察六尾锦鲤。鱼体截面、分叉尾鳍、眼和鳞片分别构建，摆尾幅度从躯干向尾部递增。 |

## 从源码生成影片

需要带 Metal 设备的 Mac、Apple 命令行开发工具、Python 3.10 或更高版本、NumPy，以及含 libx264 的 FFmpeg。在仓库根目录执行下列命令可重建一款。首次运行会在临时目录编译本机渲染器。中间文件随运行结束清理。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install numpy
python procedural/render.py TideWatch dist/lighthouse.jpg --still 5 --width 960 --height 540
python procedural/render.py TideWatch dist/TideWatch.mp4
python tools/build.py TideWatch --video dist/TideWatch.mp4 --output dist
```

名称可换成上表源文件对应的作品标识。执行 `python procedural/render.py --help` 可列出八个标识。成片默认 1920 × 1080、24 fps。时间参数的单位为秒，动画按半开区间采样，最后一帧的下一步即回到第一帧。渲染参数与 GPU 驱动差异可能影响像素细节。

[网格和摄影机](geometry.py) · [离屏渲染器](renderer.mm) · [材质、光照和镜头着色器](film.metal) · [发行包和预览](https://github.com/scott987-cmd/macos-screensavers/releases/tag/v1.3.0)
