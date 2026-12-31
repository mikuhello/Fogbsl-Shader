# FOGBSL 构建与验证

## 构建正式包

在仓库根目录使用 Python 3.10 或更新版本。构建和单元测试仅使用标准库。

```powershell
python scripts/build.py
python -m unittest discover -s tests
```

版本号由 `scripts/build.py` 的 `VERSION` 控制。默认在 `dist/` 生成 HIGH、MEDIUM、LOW 三个 ZIP。可用 `--version X.Y.Z` 临时覆盖。更新版本时同步 README 中的徽标和安装示例。

- HIGH 使用 `lib/settings.glsl` 的默认配置。
- MEDIUM 在 HIGH 基础上叠加 `config/medium.json`。
- LOW 继续叠加 `config/low.json`，再由 `scripts/low.py` 生成专用入口和手灯。MEDIUM 的反射档 1 和 LOW 默认共用 lib/reflections/waterSSR.glsl，使用当前帧。MEDIUM 的反射档 2 保留完整反射和上一帧选项。构建仅改动内存中的副本。关闭的模块即使仍有采样参数，也不参与实际渲染。

LOW 沿用 1.4.1-test.13 的渲染路径。多人手灯由 composite.csh 独立处理。泛光开启时，composite1 恢复线性颜色和水下雾，composite4 使用上游泛光，最后执行色调映射。关闭泛光时，前两个绘制阶段跳过，颜色和水下雾在最终输出时处理。调整这些开关时需要一起验证三个维度。

## GPU 验证

需要 OpenGL 4.3 兼容上下文。先生成正式包，再运行以下命令。

```powershell
python -m pip install moderngl==5.13.0 pillow
python tests/compile_stages.py
python tests/remote_handlight.py
python tests/low_pipeline.py
```

编译测试检查三个包的三个维度和 LOW 泛光开关及半径。LOW 专项测试覆盖本人排除、队友手灯、相机位移、过期清理与水面倒影。计时为合成场景耗时，实际游戏需固定视距、天气、地点和输出分辨率比较平均 FPS 与 1% Low。

可选的 Iris 语法检查使用本地 Iris 的 glsl-transformer、ANTLR、JCPP 和 SLF4J 依赖。用这些 JAR 编译 `tests/IrisSyntax.java`，运行 IrisSyntax 时分别传入 HIGH、MEDIUM、LOW 的 ZIP 路径。LOW 的旧版 GLSL 120 故障复现是预期的负例。

`python scripts/build.py --benchmark` 单独生成光束基准脚本使用的历史对照包。之后可运行 `tests/shaft_benchmark.py` 和 `tests/resolve_benchmark.py`。对照文件名中的 Low 指历史实验组。

## 自动构建与发布

PR 与 master 推送都会构建三个正式包，在 Linux Mesa 上检查手灯与着色器编译。只有 master 推送通过检查后才上传三档 ZIP，替换上一次 CI 预发行版和标签。测试目录和基准包不参与发布。
