# FOGBSL Shader

<p align="center">
  <strong>让雾有层次，让矿石在黑暗里自己亮起来。</strong>
</p>

<p align="center">
  <a href="https://github.com/ra1nyxin/Fogbsl-Shader"><img src="https://img.shields.io/badge/FOGBSL-1.1-6f42c1?style=flat-square" alt="FOGBSL 1.1"></a>
  <a href="https://www.minecraft.net/"><img src="https://img.shields.io/badge/Minecraft-26.2-62B47A?style=flat-square" alt="Minecraft 26.2"></a>
  <a href="https://irisshaders.dev/"><img src="https://img.shields.io/badge/Shader%20loader-Iris-4c9aff?style=flat-square" alt="Iris"></a>
  <a href="https://github.com/ra1nyxin/Fogbsl-Shader/blob/master/LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue?style=flat-square" alt="MIT License"></a>
</p>

FOGBSL 是一个面向 Minecraft 的光影包。它保留了明亮、干净的画面基调，把重点放在体积雾、体积光束、彩色方块光和矿石发光上。矿洞里不再只有一块突然变亮的纹理：矿石会带着自己的颜色发光，光线会沿着周围空间传播，把附近的石头、洞壁和地面一起染上颜色。

当前版本是 **FOGBSL 1.1**。配置页面的画质预设只保留了“高”，其余效果仍然可以在各个设置页面里单独调整。

## 画面预览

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

### 彩色方块光

彩色方块光使用体素空间保存光照，并在周围方块上进行传播。打开后，火把、灯笼、熔岩以及矿石发出的光会保留颜色，墙面和地面会跟着光源产生对应的色偏。

矿石光源默认启用，当前包含这些矿物：

| 矿物 | 光色倾向 |
| --- | --- |
| 煤矿 | 冷白色 |
| 铁矿 | 暖白色 |
| 铜矿 | 铜橙色 |
| 金矿 | 金黄色 |
| 红石矿 | 红色 |
| 绿宝石矿 | 绿色 |
| 青金石矿 | 深蓝色 |
| 钻石矿 | 青蓝色 |
| 下界金矿 | 金黄色 |
| 下界石英矿 | 暖白色 |
| 远古残骸 | 棕红色 |

这些光源不只影响矿石表面，也会照亮附近的其他方块。光照范围、彩色方块光和屏幕空间补光都可以在设置中继续调整。

### 材质、天空和水面

- 自发光材质、反射、法线和视差选项集中在“材质”页面。
- 天空盒、太阳、月亮、星星和极光可以分别调整强度与颜色。
- 水面支持法线、视差、焦散、阴影着色和水下雾。
- 云、天气、植被摆动和水面动画可以单独开关。

### 镜头效果

光影包提供景深、运动模糊、泛光、镜头光晕、暗角、色差和水下畸变。想要更清晰的建造截图时，可以只保留抗锯齿和轻微泛光；想要氛围感更强时，再把景深和镜头效果打开。

## 安装

1. 安装支持光影包的加载器。推荐使用 [Iris Shaders](https://irisshaders.dev/)，并准备好与你的 Minecraft 版本匹配的 Fabric 环境。
2. 从仓库下载 `FOGBSL1.1.zip`，或者使用项目构建出的压缩包。
3. 把压缩包直接放进游戏实例的 `shaderpacks` 文件夹。不要先解压。
4. 启动游戏，在“视频设置 → 光影包”里选择 **FOGBSL1.1**。
5. 打开光影设置后，画质预设选择“高”。这是当前唯一保留的预设，其余项目可以继续手动修改。

典型路径如下：

```text
.minecraft/
└─ shaderpacks/
   └─ FOGBSL1.1.zip
```

如果你使用的是 PCL 或其他启动器，请把文件放进当前游戏实例对应的 `.minecraft` 目录，不要只放到启动器总目录。

## 设置建议

### 想看清矿洞里的矿石

进入：

```text
光影设置 → 光照 → 彩色方块光
光影设置 → 材质 → 自发光 → 矿石发光
```

保持“彩色方块光”和“矿石发光”开启。实时阴影也需要开启，因为体素光照使用阴影阶段来更新附近的光照数据。

### 想要更明显的矿石光

可以提高以下项目：

- `彩色方块光 → 距离`
- `彩色方块光 → 方块光雾强度`
- `材质 → 自发光 → 自发光强度`
- `环境 → 雾 → 主世界雾密度`

矿石光本身的颜色由矿物类型决定。提高雾密度会让光晕更容易看见，但也会让远景更快变淡。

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

## 项目结构

```text
Fogbsl-Shader/
├─ lang/                 # 英文和简体中文设置文本
├─ lib/
│  ├─ atmospherics/      # 天空、云、雾和体积光束
│  ├─ lighting/          # 阴影、方块光和矿石光传播
│  ├─ surface/           # 材质、自发光和表面效果
│  └─ util/              # 坐标、体素地图和通用函数
├─ program/              # 各渲染阶段的 GLSL 程序
├─ world-1/              # 下界渲染程序
├─ world0/               # 主世界渲染程序
├─ world1/               # 末地渲染程序
├─ block.properties      # 方块分类和矿石光色映射
└─ shaders.properties    # 设置页面和渲染阶段开关
```

矿石光源的分类在 `block.properties` 中维护，体素光传播位于 `program/shadowcomp.glsl`，实际场景采样和照明合成位于 `lib/lighting/coloredBlocklight.glsl` 与 `lib/lighting/forwardLighting.glsl`。如果要增加新的矿物，通常需要同时补充方块映射、光色索引和地形材质判断。

## 反馈与贡献

发现问题时，请在 [Issues](https://github.com/ra1nyxin/Fogbsl-Shader/issues) 里附上：

- Minecraft 版本和光影加载器版本
- 显卡型号与驱动版本
- 使用的光影设置
- 游戏日志或能稳定复现问题的场景

如果是颜色、雾密度或光照范围的问题，最好附上截图，并说明当时是在主世界、下界还是末地。这样比只写“效果不对”更容易定位到具体的渲染阶段。

## 许可证

本项目使用 [MIT License](LICENSE)。

版权所有 © 2026 [ra1nyxin](https://github.com/ra1nyxin)。
