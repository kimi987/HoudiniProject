# Houdini 性能采样

2026-12-09，在 Windows 和 Houdini 20.5.487 上加载发行 HIP，依次切换 Output 和 Quality 并强制 cook。Geometry 统计的是 HDA 原始多边形，FBX 三角形数见 [Unity 集成](UNITY_INTEGRATION.md)。[原始采样](../output/reports/performance.json)

| 输出 | 质量 | 点 | 多边形 | Cook 秒 | 进程工作集 MiB |
|---|---|---:|---:|---:|---:|
| 单块 | Preview | 996 | 727 | 0.325 | 435 |
| 单块 | Final | 3,026 | 2,522 | 0.076 | 529 |
| 双模块 | Preview | 1,992 | 1,454 | 0.050 | 530 |
| 双模块 | Final | 6,052 | 5,044 | 0.065 | 542 |

首个 cook 与后续切换共用同一进程和节点缓存。耗时是单次样本，工作集含整个 hython 进程，累计峰值约 542 MiB。独立冷启动对照、渲染吞吐、GPU 开销和 Unity 运行时帧耗时为 `NOT RUN`。

默认样例的 512² 烘焙报告计时分别为岩石约 1.15 秒、悬崖约 1.69 秒，含报告中列出的 COP 发布步骤。[岩石](../output/reports/rock-textures.json) · [悬崖](../output/reports/cliff-textures.json)

```powershell
.\tools\run_hython.ps1 measure_performance.py --hip hip/release/KTT_Procedural_Fractured_Cliff.hip --report output/runs/performance-rerun.json
```
