<h1 align="center">FOGBSL Shader</h1>

<p align="center">
  <a href="https://github.com/ra1nyxin/Fogbsl-Shader"><img src="https://img.shields.io/badge/FOGBSL-1.3.0-6f42c1?style=flat-square" alt="FOGBSL 1.3.0"></a>
  <a href="https://www.minecraft.net/"><img src="https://img.shields.io/badge/Minecraft-26.2-62B47A?style=flat-square" alt="Minecraft 26.2"></a>
  <a href="https://irisshaders.dev/"><img src="https://img.shields.io/badge/Shader%20loader-Iris-4c9aff?style=flat-square" alt="Iris"></a>
</p>

<p align="center">在 Minecraft 里，看阳光穿过晨雾，队友手里的火把照亮矿洞。</p>
<p align="center">
  <a href="https://github.com/ra1nyxin/Fogbsl-Shader/releases"><strong>下载光影包</strong></a> ·
  <a href="#安装">安装指南</a> ·
  <a href="https://github.com/ra1nyxin/Fogbsl-Shader/issues">反馈问题</a>
</p>

<img width="100%" alt="阳光与体积雾" src="https://github.com/user-attachments/assets/d7afdd00-b2eb-4222-849b-8519f81a16ef" />

## 选哪个版本？

- **标准版** · 想看体积云、彩色阴影和完整反射，选 `FOGBSL-1.3.0.zip`。
- **LOW 低配版** · 用核显或更在意帧率，先试 `FOGBSL-1.3.0-LOW.zip`。它改用天空盒云，缩短阴影距离，仍保留雾、太阳光束、矿石发光和多人动态手灯。

两版都能逐项调节画质。要切换版本，在光影包列表里选择另一个 ZIP。重置设置会恢复当前包的默认值。

<details>
<summary>展开对比两版默认画质</summary>

| 默认设置 | 标准版 | LOW |
| --- | --- | --- |
| 阴影分辨率 / 距离 | 2048 / 256 | 1024 / 128 |
| 彩色阴影、环境光遮蔽、水面视差 | 开启 | 关闭 |
| 彩色方块光距离 | 384 | 128 |
| 远程手灯上限 | 32 | 8 |
| 云 | 体积云 | 天空盒云 |
| 反射 | 完整 | 天空和镜面 |
| 体积光束采样 | 全分辨率，7 次 | 半宽半高，3 次 |
| 彩色光雾 | 开启 | 关闭 |
| 彩色光照体素尺寸 | 384 × 256 × 384 | 128 × 64 × 128 |
| 阴影过滤 | 9 点 | 5 点 |
| 抗锯齿 / 锐化 | FXAA + TAA / 自动 | TAA / 1 |
| 泛光采样核 / 层数 | 6 × 6 / 7 | 4 × 4 / 5 |
| 天空盒云采样上限 | 自动（默认使用体积云） | 6 |

LOW 使用深度信息重建光束，玻璃和水面等透明区域单独计算。启用折射、Distant Horizons 或 Voxy 时，光束会恢复全分辨率。

</details>

## 安装

目标环境为 **Minecraft 26.2**（理论支持 1.21.x 和 26.x）、Fabric Loader 0.19.3 和 [Iris Shaders](https://irisshaders.dev/)。光影设置支持简体中文和英语。

1. 在当前游戏实例中装好匹配的 Fabric 和 Iris。
2. 从 [Releases](https://github.com/ra1nyxin/Fogbsl-Shader/releases) 下载所选版本的 ZIP，**不用解压**。
3. 进入游戏，打开「视频设置 → 光影包」，将 ZIP 放进当前实例的 `shaderpacks` 文件夹，选中对应的 FOGBSL 光影包。

使用 PCL 等启动器时，请确认打开的是当前实例的目录。以 LOW 为例，文件路径为 `.minecraft/shaderpacks/FOGBSL-1.3.0-LOW.zip`。

## 洞穴里的光

联机探洞时，队友的火把会照亮沿途的洞壁。换成灵魂灯笼，暖黄色的火光就变成了蓝光。萤石、海晶灯和末地烛也能照亮周围。标准版最多处理 32 个远程手灯，LOW 最多处理 8 个。

<img width="100%" alt="矿石发光与彩色方块光" src="https://github.com/user-attachments/assets/676ae633-0192-488f-ae35-c234f8d3d0c1" />

<details>
<summary>查看超平坦世界中的矿石发光对照图</summary>

<img width="100%" alt="部分矿石发光超平坦展示" src="https://github.com/user-attachments/assets/73e93549-2654-4a42-9d6c-df5d51eb548a" />

</details>

## 画面调校

- **雾与天空** · 主世界、下界和末地的雾密度可以分别设置。日月光束随天气和时间变化，星空与极光也能单独调色。
- **水面与材质** · 在「材质」里调整自发光、反射、法线和视差。水下雾和水面焦散也可以单独调节。
- **建筑截图** · 想看清远处的细节，可以关闭景深与运动模糊，保留抗锯齿和少量泛光。

<details>
<summary>帧率偏低、光束有颗粒或看不到队友的手灯？</summary>

- **帧率偏低** · 先降低阴影分辨率和距离，再缩短彩色方块光距离，或关闭屏幕空间彩色方块光。矿石发光依赖体素光照，也会增加显存占用。
- **LOW 光束有颗粒或遮挡物边缘发暗** · 提高光束采样次数，或关闭半分辨率光束。
- **上下楼时光照突变** · 关闭彩色方块光的半高度选项。
- **看不到队友的手灯** · 将「动态手灯」设为「满」，并开启「实时阴影」「实体影子」和「彩色方块光」。

</details>

## 反馈与贡献

[提交问题](https://github.com/ra1nyxin/Fogbsl-Shader/issues) 时，请附上游戏和 Iris 版本、光影包版本与设置、显卡型号与驱动版本，以及复现步骤或日志。遇到光照异常时，请附上截图并注明所在维度。

[本地构建、测试与自动发布](BUILDING.md) · [MIT 许可证](LICENSE)
