# FOGBSL Shader

<p align="center">
  <a href="https://github.com/ra1nyxin/Fogbsl-Shader"><img src="https://img.shields.io/badge/FOGBSL-1.3.0-6f42c1?style=flat-square" alt="FOGBSL 1.3.0"></a>
  <a href="https://www.minecraft.net/"><img src="https://img.shields.io/badge/Minecraft-26.2-62B47A?style=flat-square" alt="Minecraft 26.2"></a>
  <a href="https://irisshaders.dev/"><img src="https://img.shields.io/badge/Shader%20loader-Iris-4c9aff?style=flat-square" alt="Iris"></a>
</p>

FOGBSL 是一个面向 Minecraft 的光影包，重点放在体积雾、体积光束、天空、水面和镜头效果上。它保留了明亮、干净的画面基调，也加入了彩色光照和基础的矿石发光。

**FOGBSL 1.3.0** 提供标准版和 Low 两个独立的光影包。每个包只显示自己的画质预设，玩家仍可单独调整各项设置。

| 默认设置 | 标准版 | Low |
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

两版默认保留实体阴影、阴影过滤、矿石发光、多人手灯和 TAA。Low 关闭彩色光雾，保留基础雾与太阳光束。半分辨率光束使用深度引导重建。玻璃和水面等透明区域按像素独立计算光束，避免混合相邻透射色。开启折射、Distant Horizons 或 Voxy 时，光束回到全分辨率。

Low 的光束可能有更明显的颗粒，细小遮挡物附近也可能出现暗边。可在光束设置中增加采样次数或关闭半分辨率。上下楼层的彩色光照变化明显时，可关闭彩色方块光的半高度选项。

## 多人动态光源

联机探洞时，走在前面的队友举起火把，你也能看到脚下的路和两侧的洞壁被照亮。光照会跟着队友移动，换成灵魂灯笼，暖黄色的火光也会变成蓝光。

除了火把和灯笼，手持萤石、海晶灯、末地烛等物品也能照亮周围。光的颜色和亮度会随物品变化。

默认设置下即可看到这一效果。如果调整过光影设置，请将“动态手灯”设为“满”，并开启“实时阴影”“实体影子”和“彩色方块光”。

## 画面预览

<p align="center">
  <img width="100%" height="100%" alt="部分矿石发光超平坦展示" src="https://github.com/user-attachments/assets/73e93549-2654-4a42-9d6c-df5d51eb548a" />
</p>

<p align="center">
  <img width="100%" height="100%" alt="矿石发光与彩色方块光" src="https://github.com/user-attachments/assets/676ae633-0192-488f-ae35-c234f8d3d0c1" />
</p>

<p align="center">
  <img width="100%" height="100%" alt="阳光与体积雾" src="https://github.com/user-attachments/assets/d7afdd00-b2eb-4222-849b-8519f81a16ef" />
</p>

## 主要效果

### 体积雾和体积光束

- 有高度变化的雾层，山谷、洞穴和高处的空气不会挤在同一层颜色里。
- 太阳和月亮可以穿过雾产生体积光束，天气和时间会影响光束的强弱与范围。
- 下界、末地和主世界分别使用独立的雾密度设置。
- 水下雾、远处原版雾和云雾都可以单独配置。

### 材质、天空和水面

- 自发光材质、反射、法线和视差选项集中在“材质”页面。
- 天空盒、太阳、月亮、星星和极光可以分别调整强度与颜色。
- 水面支持法线、视差、焦散、阴影着色和水下雾。
- 云、天气、植被摆动和水面动画可以单独开关。

### 镜头效果

光影包提供景深、运动模糊、泛光、镜头光晕、暗角、色差和水下畸变。想要更清晰的建造截图时，可以只保留抗锯齿和轻微泛光；想要氛围感更强时，再把景深和镜头效果打开。

## 安装

1. 安装支持光影包的加载器。推荐使用 [Iris Shaders](https://irisshaders.dev/)，并准备好与你的 Minecraft 版本匹配的 Fabric 环境。
2. 从 [Releases](https://github.com/ra1nyxin/Fogbsl-Shader/releases) 下载标准版（如 `FOGBSL-1.3.0.zip`）或低配版（如 `FOGBSL-1.3.0-LOW.zip`），或使用本地构建的压缩包。
3. 把压缩包直接放进游戏实例的 `shaderpacks` 文件夹。不要先解压。
4. 启动游戏，在“视频设置 → 光影包”里选择 **FOGBSL 标准版或 Low**。
5. 需要恢复该包的默认画质时，在光影设置里重置。

典型路径如下：

```text
.minecraft/
└─ shaderpacks/
   └─ FOGBSL-1.3.0-LOW.zip
```

如果你使用的是 PCL 或其他启动器，请把文件放进当前游戏实例对应的 `.minecraft` 目录，不要只放到启动器总目录。

## 设置建议

### 想提高帧率

优先尝试降低阴影贴图分辨率和阴影距离；如果仍然不够，再降低彩色方块光距离，或者关闭屏幕空间彩色方块光。矿石发光依赖体素光照，开启后会比普通自发光多占用一些显存和计算时间。

## 兼容性

| 项目 | 当前目标 |
| --- | --- |
| Minecraft | 26.2 |
| 游戏环境 | Fabric |
| 光影加载器 | Iris Shaders |
| 目标实例 | Fabric Loader 0.19.3 |
| 语言 | 简体中文、English |

光影包内部使用 GLSL 着色器和 Iris 的光影扩展。其他 Minecraft 版本或其他光影加载器可能可以启动，但没有在本项目中专项验证。遇到渲染异常时，先确认 Iris、显卡驱动和游戏版本都匹配，再检查是否同时启用了其他会改写光影管线的模组。

## 本地构建与验证

使用 Python 3.10 或更高版本，在仓库根目录执行。构建和打包测试仅依赖标准库。

```powershell
python scripts/build.py
python -m unittest discover -s tests
python scripts/build.py --benchmark
```

默认输出位于 `dist/`。标准版从 `lib/settings.glsl` 读取默认值，Low 叠加 `config/low.json`。构建脚本会同步生成预设与中英文说明，遇到未知配置或不支持的取值会停止。

对照包位于 `dist/benchmark/`。原版 从 Git 提交 `7dcce28` 生成，浅克隆需包含这次提交。新版标准版 使用当前工作区。Low Baseline 使用 7 次采样，A 关闭整条光束路径（包括彩色光雾），B 使用 4 次采样，C 在 B 上增加零权重阴影投影剔除。这四组使用第一轮 Low 的光照设置。以下对照包共享当前着色器代码，只改变配置。第二轮的 Full3、Round2 和 Half4 分别使用全分辨率 3 次、半分辨率 3 次和半分辨率 4 次采样，均关闭彩色光雾。Round3 对应当前低配版。Original 是原版，Standard 是当前标准版。

在支持 OpenGL 4.3 的环境运行以下测试。光束测试需要先生成对照包。

```powershell
python -m pip install moderngl==5.13.0 pillow
python tests/remote_handlight.py
python tests/handlight_benchmark.py
python tests/shaft_benchmark.py
python tests/resolve_benchmark.py
python tests/lighting_benchmark.py
python tests/cloud_benchmark.py
python tests/post_benchmark.py
python tests/voxel_skip_benchmark.py
python tests/compile_stages.py
```

编译检查需 OpenGL 4.3 兼容上下文，使用模拟的 Iris 常量。离屏测试覆盖合成场景中的局部计算，光束重建测试包含采样和后续合成，体素测试用片段着色器模拟六邻域读取。空体素分块跳过只在实验脚本中启用，计时不含掩码生成。手灯测试分开检查计算阶段的掩码和片段读取耗时。游戏验收时，固定分辨率、视距、天气、时间和相机路径，关闭垂直同步和帧率上限。在日出森林、雨天、洞穴和多人夜景中分别预热后重复测量，记录平均 FPS、1% Low 和 GPU 帧耗时，同时检查光束噪点、手灯移动和溢出稳定性。以原版 为基准，Low 在 GPU 受限场景的平均 FPS 提升目标为 50%，最低 30%，挑战目标 95%。另列新版标准版 数据，避免因手灯容量变化高估收益。

## 自动构建与发布

PR、master 和版本标签构建两份光影包后，在 Linux Mesa 上编译 ZIP 内三个维度的主要着色器。任一检查失败会阻止上传及发版。推送到 `master` 还会保留 7 天构建产物。推送 `vX.Y.Z` 标签时，工作流使用标签版本号构建并检查两份 ZIP，成功后创建带自动更新说明的 GitHub Release。对照包不参与发布。

## 反馈与贡献

发现问题时，请在 [Issues](https://github.com/ra1nyxin/Fogbsl-Shader/issues) 里附上：

- Minecraft 版本和光影加载器版本
- 显卡型号与驱动版本
- 使用的光影设置
- 游戏日志或能稳定复现问题的场景

如果是颜色、雾密度或光照范围的问题，最好附上截图，并说明当时是在主世界、下界还是末地。这样比只写“效果不对”更容易定位到具体的渲染阶段。
