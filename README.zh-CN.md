# Emory 虚拟校园

**[进入校园](https://alanhuang116.github.io/emory-virtual-campus/)** · [English](README.md)

在浏览器里漫步 Emory 大学亚特兰大校园。地形、建筑、道路和树木都按测绘数据放在真实的位置上；时间、季节和天气由你选择，想去哪里就去哪里，没有任务。它是为打算参观 Emory、想先感受一下校园的人做的。

![春天早晨的 Quad 中心草坪](docs/images/quad-spring.jpg)

| | |
|---|---|
| ![Carlos Hall 旁的秋日阳光](docs/images/quad-autumn.jpg) | ![傍晚前的 Glenn Memorial 教堂](docs/images/glenn-memorial.jpg) |
| ![夏日早晨的 Woodruff 图书馆](docs/images/library.jpg) | ![Asbury Circle 旁的 Cox 桥](docs/images/cox-bridge.jpg) |
| ![雨](docs/images/rain.jpg) | ![雪](docs/images/snow.jpg) |
| ![夜晚](docs/images/night.jpg) | ![空中看校园](docs/images/aerial.jpg) |

> 这是一个独立项目，不是 Emory 大学的官方网站，也未获得学校的认可或授权。安排参观时，请以官方网页为准，游戏里都附有链接。

## 可以做什么

* 走路、跑步、跳跃，坐在长椅或草坪上，也可以切换成第一人称视角。
* 从任意车架骑走一辆自行车，或者乘坐校车：两条线路、13 个站，沿真实街道行驶。
* 和学生、教授、职员聊天，向他们挥手、问路。
* 在 Quad 草坪上和学生一起玩飞盘。
* 查看 55 栋建筑和地点的介绍，其中 32 处可以在门口了解里面有什么，并附资料来源；近距离观赏 14 件户外艺术品。
* 用地图、小地图和指南针找路，地上的圆点会带你走到选定的门口。另有四条推荐路线，走不走随你。
* 切换时间、季节和天气：晴、多云、雨、雷暴、雾、雪。
* 用自由镜头拍照。
* 支持中文和英文，支持键盘鼠标和触屏。

| 按键 | |
|---|---|
| <kbd>W</kbd> <kbd>A</kbd> <kbd>S</kbd> <kbd>D</kbd> 和鼠标 | 走动、转视角 |
| <kbd>Shift</kbd> | 加速 |
| <kbd>空格</kbd> | 跳跃 |
| <kbd>E</kbd> | 使用、坐下、交谈、阅读、上车 |
| <kbd>V</kbd> | 切换第一人称和身后视角 |
| <kbd>Q</kbd> | 挥手、欢呼、鼓掌、指方向、坐下、自拍 |
| <kbd>M</kbd> | 地图 |
| <kbd>N</kbd>（按住） | 显示眼前建筑的名字 |
| <kbd>T</kbd> | 时间与天气 |
| <kbd>P</kbd> | 拍照模式 |
| <kbd>G</kbd> | 结束当前活动：导航、骑车、飞盘 |
| <kbd>H</kbd> | 帮助 |
| <kbd>Esc</kbd> | 菜单 |

## 对电脑的要求

支持 WebGL 2 的新版浏览器（Chrome、Edge、Firefox、Safari）和一台普通笔记本。游戏会自动选择画质，并随时根据帧率调整，尽量不出现卡顿。第一次打开需要先下载约 27 MB，其余内容边走边加载。

开发用的是一台高性能电脑，每帧的工作量按集成显卡笔记本的能力限制。如果在你的电脑上不流畅，欢迎提交 issue 并注明电脑型号。

## 有多真实？

地形来自机载激光扫描，大约每半米一个测点。校园及周边约 9,000 棵树都在实测的位置上，高度和树冠大小也来自实测。道路、台阶、建筑轮廓、长椅、路灯和指示牌来自 OpenStreetMap、激光扫描和 2025 年 10 月的航空照片。重要建筑根据照片和测量逐栋建模。

人物是虚构的，部分树种是推测的，离中心较远的建筑比较简单。哪些是测量的、哪些是估计的、哪些还缺，见 [docs/KNOWN_GAPS.md](docs/KNOWN_GAPS.md)（英文）。

## 在自己的电脑上运行

```sh
npm install
npm run dev        # http://localhost:5173
npm run build      # 生成 dist/，纯静态文件
```

推送到 `main` 分支后，GitHub 会自动构建并发布网站（`.github/workflows/pages.yml`）。`dist/` 可以放在任何静态网站服务器的任何目录下。

## 托管流量

GitHub Pages 每月约允许 100 GB 流量，大约相当于 2,000 次首次访问。访问量更大时，请把 `dist/` 放到自己的服务器或 CDN 上。

## 数据、模型与许可

* 地图数据 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。由它生成的文件以同样的许可提供。
* 地形、建筑高度和树木：美国地质调查局 3D 高程计划（公有领域）。
* 航空照片：美国农业部 NAIP（公有领域）。
* 人物：[Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox)（MIT），有修改。
* 贴图、声音、音乐和字体：逐项列在 [docs/credits](docs/credits)，均为 CC0、公有领域、CC BY 或 SIL 开放字体许可。
* Emory 的照片只用于测量和对照，游戏和本仓库都不包含这些照片。

Emory University 的名称、建筑名称和标志归 Emory University 所有。这里没有使用校徽、校印和文字标志。

程序代码的许可还没有选定。在此之前保留所有权利：可以阅读和运行，复用前请先联系作者。
