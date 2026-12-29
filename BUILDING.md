# FOGBSL 构建与验证

## 本地构建与验证

使用 Python 3.10 或更高版本，在仓库根目录执行。构建和打包测试仅依赖标准库。

```powershell
python scripts/build.py
python -m unittest discover -s tests
python scripts/build.py --benchmark
```

默认输出位于 `dist/`。标准版从 `lib/settings.glsl` 读取默认值，Low 叠加 `config/low.json`。构建脚本会同步生成预设与中英文说明，遇到未知配置或不支持的取值会停止。

对照包位于 `dist/benchmark/`。原版从 Git 提交 `7dcce28` 生成，浅克隆需包含这次提交。新版标准版使用当前工作区。Low Baseline 使用 7 次采样，A 关闭整条光束路径（包括彩色光雾），B 使用 4 次采样，C 在 B 上增加零权重阴影投影剔除。这四组使用第一轮 Low 的光照设置。以下对照包共享当前着色器代码，只改变配置。第二轮的 Full3、Round2 和 Half4 分别使用全分辨率 3 次、半分辨率 3 次和半分辨率 4 次采样，均关闭彩色光雾。Round3 对应当前低配版。Original 是原版，Standard 是当前标准版。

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

编译检查需 OpenGL 4.3 兼容上下文，使用模拟的 Iris 常量。离屏测试覆盖合成场景中的局部计算，光束重建测试包含采样和后续合成，体素测试用片段着色器模拟六邻域读取。空体素分块跳过只在实验脚本中启用，计时不含掩码生成。手灯测试分开检查计算阶段的掩码和片段读取耗时。游戏验收时，固定分辨率、视距、天气、时间和相机路径，关闭垂直同步和帧率上限。在日出森林、雨天、洞穴和多人夜景中分别预热后重复测量，记录平均 FPS、1% Low 和 GPU 帧耗时，同时检查光束噪点、手灯移动和溢出稳定性。以原版为基准，Low 在 GPU 受限场景的平均 FPS 提升目标为 50%，最低 30%，挑战目标 95%。另列新版标准版数据，避免因手灯容量变化高估收益。

## 自动构建与发布

PR 和 `master` 推送都会构建两份光影包，并在 Linux Mesa 上编译 ZIP 内三个维度的主要着色器。任一检查失败会阻止上传及发版。推送的构建产物保留 7 天。对照包不参与发布。

推送到 `master` 并通过检查后，CI 为构建提交生成随机 tag，把标准版和 Low 版 ZIP 一起放入预发行版，并替换上一次 CI 的预发行版和 tag。需要更新版本号时，只改 `scripts/build.py` 的 `VERSION`。工作流合并到 `master` 后，当前版本会随这次推送发布。
