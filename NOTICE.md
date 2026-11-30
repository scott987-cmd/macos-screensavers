# 创作与依赖

本项目的原创场景、渲染代码、预览图与随版本发布的原创影片使用 [ISC 许可证](LICENSE)。银河早期渲染工程采用 ISC，本合集沿用这项许可。

浏览器场景使用 Three.js r160 及其后处理模块，依赖通过 npm 安装。Three.js 的版权归 three.js authors 所有，使用 MIT 许可证。[Three.js r160 许可证](https://github.com/mrdoob/three.js/blob/r160/LICENSE)

流光彩墨参考了 Inigo Quilez 的多层域扭曲方法。[Domain Warping](https://iquilezles.org/articles/warp/)

《近拱点》的飞船与舱内模型由 Blender 脚本生成，造型灵感来自电影《星际穿越》。本作是独立创作。模型、成像算法及参考资料见[制作说明](scenes/Periapsis/README.md)。

v1.2.0 电影版中的灯塔、电车、飞鹤、驼队、网球、教堂、索道和锦鲤镜头由 HappyHorse 1.1 根据分镜生成。钟芯与唱机使用本项目的模型和 Blender Cycles 绘制。摄影设计、原件和成片重建流程见[电影版制作说明](cinema/README.md)。

v1.3.0 和 v1.4.0 的八个三维场景使用项目内的参数化网格、动画函数和 Metal 着色器生成画面。所有几何、材质、纹理和镜头运动均在源码中定义。参考[制作工程](procedural/README.md)。
