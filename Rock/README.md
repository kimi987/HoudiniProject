# KTT Procedural Fractured Cliff

Houdini 20.5.487 的 Z-up 程序化断裂工具。默认使用 4 × 2 × 5 的块体、种子 1234，可生成单块岩石或模块化悬崖。阶段记录见 [PROJECT_STATUS.md](PROJECT_STATUS.md)。

## 在 Houdini 使用

打开[发行 HIP](hip/release/KTT_Procedural_Fractured_Cliff.hip)，在 `/obj/cliff/asset` 的 **Output** 页切换 **Single Rock** 或 **Modular Cliff**，在 **Resolution** 页切换 **Preview** 或 **Final**。也可安装[发行 HDA](hda/KTT_Procedural_Fractured_Cliff.hda)，在任意 Geometry 内创建 **KTT Procedural Fractured Cliff** SOP。

接缝验收覆盖默认镜像 Main 双模块。几何配对精确重合，输出保留独立碎块。法线过渡与漏光需要人工审查。[节点网络](docs/NODE_NETWORK.md) · [参数](docs/PARAMETERS.md)

## 样例与自动化

- [岩石渲染](output/previews/final-rock/perspective.png) · [岩石六视图](output/previews/final-rock-technical) · [岩石贴图](output/textures/rock)
- [悬崖渲染](output/previews/final-cliff/perspective.png) · [悬崖六视图](output/previews/final-cliff-technical) · [悬崖贴图](output/textures/cliff)
- [FBX](output/fbx) · [Unity 接入](docs/UNITY_INTEGRATION.md) · [测试报告](docs/TEST_REPORT.md) · [性能](docs/PERFORMANCE_REPORT.md)

在工程根目录运行，使用新的输出路径。可以为批量导出重复指定 `--seed`。

```powershell
.\tools\run_hython.ps1 tests/integration/ktt_suite.py --report output/runs/local-suite.json
.\tools\run_hython.ps1 validate_geometry.py --hda hda/KTT_Procedural_Fractured_Cliff.hda --quality-matrix --modular-matrix --report output/runs/local-hda.json
.\tools\run_hython.ps1 export_assets.py --hip hip/release/KTT_Procedural_Fractured_Cliff.hip --mode rock --out output/runs/local-fbx --geometry-out output/runs/local-geo --report output/runs/local-export.json
.\tools\run_hython.ps1 src/cop/bake_textures.py --geometry output/runs/local-geo/KTT_Rock.bgeo.sc --out output/runs/local-maps --resolution 512 --report output/runs/local-textures.json
python -B tools/check_release.py --report output/runs/local-release-gate.json
```

[开发约束](AGENTS.md) · [架构](docs/ARCHITECTURE.md) · [数据契约](docs/DATA_CONTRACT.md) · [VEX 算法](docs/VEX_ALGORITHMS.md) · [验收策略](docs/TEST_STRATEGY.md)
