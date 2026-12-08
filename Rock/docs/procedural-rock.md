# 程序化岩石

在 Houdini 20.5.487 打开 [procedural_rock.hip](../checkpoints/rock/procedural_rock.hip)。选择 `/obj/procedural_rock`，在 **Rock Generator** 页签调整参数。`/obj/procedural_rock/OUT_ROCK` 是岩石的几何输出，`/out/rock_preview` 是已设置好的 Karma CPU 预览节点。

| 参数 | 默认值 | 作用 |
| --- | --- | --- |
| Seed | 206 | 改变支撑平面、形体和层理分布，取值 0–65535 |
| Size | 2.4 | 设定 X、Z 中较长的一边，取值 0.05–100 个 Houdini 单位 |
| Axis Ratios | 1.18 / 0.75 / 0.92 | 控制 X、Y、Z 比例，每轴取值 0.3–1.8 |
| Fracture Planes | 16 | 候选支撑平面数量，取值 10–40，深入石体的平面决定表面轮廓 |
| Weathering | 0.42 | 控制棱边圆化、侵蚀和层理对比，取值 0–1 |
| Resolution | 40 | 三角球采样频率，取值 8–64 |

岩石先从闭合三角球投影到种子驱动的支撑平面，再叠加低振幅风化。Clip 2.0 裁切并封底，再对齐到 `Y=0` 和目标尺寸。顶点法线与点颜色分别承载棱面和矿物层理。保存场景时，Wrangle 持有 VEX 源码。[Sphere SOP](https://www.sidefx.com/docs/houdini/nodes/sop/sphere.html) · [Clip SOP](https://www.sidefx.com/docs/houdini/nodes/sop/clip.html)

预览使用正交相机、矩形主光和补光、环境光与哑光地面。相机根据岩石的投影包围盒取景，灯光跟随尺寸变化。GUI ROP 的磁盘输出按 HIP 名和帧号区分。两条 CLI 会拒绝覆盖已有产物。[Karma ROP](https://www.sidefx.com/docs/houdini/nodes/out/karma.html)

## 命令行

从 Rock 根目录运行。

```powershell
$out = Join-Path 'artifacts' ('rock-' + [guid]::NewGuid().ToString('N'))
pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 create_procedural_rock.py --seed 81 --size 2.4 --output "$out\rock.hip"
pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 render_procedural_rock.py --hip "$out\rock.hip" --output "$out\preview.png"
pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 verify_procedural_rock.py --hip "$out\rock.hip"
python -B tools/check_rock_delivery.py
```

`render_procedural_rock.py --seed` 可在内存中切换种子后渲染。需要保存新的变体时，用生成命令指定新 HIP 路径。

## 交付文件

- 默认种子 206 的 [可编辑 HIP](../checkpoints/rock/procedural_rock.hip)和 [960×720 实渲图](../checkpoints/rock/preview.png)。
- 两张只切换种子的变体图。[种子 37](../checkpoints/rock/preview_seed_37.png) · [种子 81](../checkpoints/rock/preview_seed_81.png)
- [几何报告](../checkpoints/rock/geometry.json)、[文件哈希](../checkpoints/rock/sha256.json)和[项目验收状态](../PROJECT_STATUS.md)。

交付的默认岩石有 14,709 个点和 28,956 个面。构图、布光和材质呈现标记为 `NEEDS_ARTIST_REVIEW`。本次验证使用 Windows 上的 Houdini 20.5.487 和 Karma CPU。
