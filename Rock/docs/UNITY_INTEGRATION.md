# Unity 几何交付

## Houdini 导出

在 Houdini 20.5.487 的 `hython` 中，以项目根目录为工作目录引入导出模块。`source` 是已经 cook 的目标 SOP。LOD 和碰撞节点建在同一可编辑 SOP 网络中。锁定的 HDA 可以直接导出其输出，构建派生输出时可先在 HDA 外建立 Object Merge 分支。

```python
from pathlib import Path
from src.python.export.pipeline import build_collision, build_lod, export_fbx, inspect_fbx

target = Path("output/fbx")
lod = build_lod(source, 40.0)
collision = build_collision(source)
export_fbx(source, target / "cliff_lod0.fbx")
export_fbx(lod, target / "cliff_lod1.fbx")
export_fbx(collision, target / "cliff_collision.fbx")
report = inspect_fbx(target / "cliff_lod0.fbx")
```

- `export_fbx()` 按指定 SOP 的局部几何导出静态二进制 FBX。临时 SOP 分支先绕 X 旋转 −90°，把项目的 Z 向上转换为 Y 向上。原始 XYZ 映射为 `(x, z, -y)`。Filmbox FBX ROP 将默认 Houdini 米单位转换为 FBX 厘米并写入对应单位信息。[SideFX Filmbox FBX 节点](https://www.sidefx.com/docs/houdini/nodes/out/filmboxfbx.html)
- 每个输出使用新路径，完成写入后再发布到目标位置。节点分支在执行后清理。导出不写输入 HIP。`inspect_fbx()` 使用 Houdini File SOP 的 `#,convertunits` 选项读回几何。[SideFX FBX 读写](https://www.sidefx.com/docs/houdini/io/fbx.html)
- 无源 `N` 属性时，导出分支用 Normal SOP 创建顶点法线。已有法线和 UV 随 mesh 一同导出。素材已有 primitive `shop_materialpath` 时使用当前材质分配。否则将 `material_id` 的 `0`、`1` 分别映射到 `KTT_Exterior` 和 `KTT_Interior` 槽位。
- LOD 使用 PolyReduce 2.0，以整个输入流的多边形百分比为目标。折叠优先级和三角化会影响实际面数与轮廓。该设置按整条网格控制预算，碎块连通性和边界形状以实际 LOD 输出为准。
- 碰撞使用输入局部包围盒的三轴最小值和最大值生成一个封闭、凸的 AABB。有效输入产生 8 个 Houdini 点和 6 个四边形，在 Unity 中成为 12 个三角形。该保守代理覆盖岩石外轮廓，同时填满岩石凹面与碎块间的空隙。

## Unity 导入与检查

1. 将 LOD 和碰撞 FBX 拷贝到目标项目的 `Assets/`，保留各模型单位设置。验证模型实例的包围盒后再设置额外的 `Scale Factor`。导入测试使用 `Bake Axis Conversion` 和 `Normals = Import`。[Unity 2022.3 模型导入](https://docs.unity3d.com/cn/2022.3/Manual/ImportingModelFiles.html)
2. 在 Prefab 的 `LODGroup` 中绑定同一枢轴下的 LOD0 和 LOD1 的 Renderer。启用播放摄像机预览，确认远近切换时可接受的轮廓变化和碎块间隙。由目标项目配置切换阈值。
3. 将 `cliff_collision` 模型的 Mesh 赋给独立 Collider，并关闭该代理的 Renderer。AABB 可由相同中心和尺寸的 BoxCollider 表达，使用 MeshCollider 时可启用 Convex。该选择取决于目标场景碰撞需要。
4. 按 Sub Mesh 与材质槽映射外表面和断裂面。Houdini File SOP 读回保留 `material_id` 和 `shop_materialpath` 的证据适用于 Houdini；Unity 的导入器以 Mesh 顶点通道、子网格和材质槽为准。运行时需要 `face_id`、`surface_type`、`rest` 或各类 mask 时，可根据目标 Shader 要求显式写入顶点通道或单独导出数据。

实际导入中，Unity 将右手 FBX 的 `(X, Y, Z)` 转为 `(X, Y, -Z)`。从原始 Houdini 项目坐标直接计算，最终测得的 Unity 轴对应 `(x, z, y)`。对非对称资产比较包围盒时，Unity Z 的最小值取 FBX Z 最大值的相反数，Unity Z 的最大值取 FBX Z 最小值的相反数。

## 实测范围

Houdini 20.5.487 实际输出三份 FBX 并读回。LOD0 为 386 点、384 个四边形，40% 目标的 LOD1 为 94 点、153 个多边形，碰撞为 8 点、6 个四边形。两级可见网格的顶点 `N` 和 `uv` 均读回，且三个包围盒均为 `(-2, 0, -1)` 至 `(2, 5, 1)`。原始 HIP 和已发布 FBX 的 SHA-256 保持一致。另一个双材质测试确认 FBX 中写入了 `KTT_Exterior` 和 `KTT_Interior`，Houdini 读回原始材质 ID。证据位于 `output/work/export/run-20h9rdrn/result.json` 和 `output/work/export/slots-44w184as/result.json`。

Unity 2022.3.62f3 已在隔离项目中用真实 `ModelImporter` 通过三份基础测试 FBX 的批量导入。LOD0、LOD1 和碰撞的三角形数分别为 768、184 和 12。两个 LOD 的法线、UV0 和米制 Y-up 实例包围盒通过验证。碰撞导入检查覆盖几何，生产场景中的 Collider 行为需要使用目标项目验证。初次沙箱启动遇到许可通信失败，受控运行完成测试并保存导入日志与 JSON。

同版本 Unity 的独立双材质导入检查得到两个子网格及 `KTT_Exterior`、`KTT_Interior` 两个材质槽。该测试 Mesh 公开 `Position`、`Normal`、`Tangent` 和 `TexCoord0`。两个测试报告为 `output/work/export/unity-probe/project-bb3a75d16f4e493baf9835aaa0e41c0f/unity-result.json` 与同目录的 `unity-material-result.json`。

### 正式发布验证

Unity 2022.3.62f3 已实际导入与最终发布 HIP 同一批次的六份 FBX。四份渲染网格均有两个材质槽，且 Unity 读到了 `Position`、`Normal`、`Tangent`、`Color` 和 `TexCoord0`。各模型在实测坐标映射下的实例包围盒均与 Houdini 读回值吻合。报告记录了发布 HIP 和六份 FBX 的 SHA-256。[正式导入验收](../output/reports/unity-import.json)

| 资产 | LOD0 三角形 | LOD1 三角形 | 碰撞三角形 |
| --- | --- | --- | --- |
| 模块悬崖 | 11,944 | 6,210 | 12 |
| 单块岩石 | 5,972 | 3,104 | 12 |

从项目目录复验时指定新的报告路径。脚本校验 Houdini 报告与当前 HIP、FBX 哈希，随后在 `output/work/export/unity-probe/` 的新隔离项目中执行 Unity 导入并保留完整日志。可用 `-EditorPath` 指定 Unity 2022.3.62f3 的实际位置。[批量导入脚本](../tools/unity/Run-ProductionImport.ps1) · [Unity 验证器](../tools/unity/KttImportCheck.cs)

```powershell
pwsh -NoProfile -File .\tools\unity\Run-ProductionImport.ps1 -ReportPath output\reports\unity-import-rerun.json
```

## 贴图状态与通道约定

最终岩石与悬崖各自的 LOD0 几何快照已烘焙 512×512 的 Albedo、Roughness、AO、裂缝遮罩、断裂遮罩和 Material ID，并经 Houdini 20.5.487 的 COP2 发布。两组采样均记录零个严格 UV 重叠像素，AO 每个覆盖像素取 16 个样本。独立 Metallic 和切线空间 Normal 贴图未烘焙。Unity 批量验收覆盖 FBX 几何与材质分槽，贴图绑定与着色表现待在目标项目检查。[岩石贴图报告](../output/reports/rock-textures.json) · [悬崖贴图报告](../output/reports/cliff-textures.json)

| 数据 | Unity 导入约定 |
| --- | --- |
| Albedo | 颜色纹理，启用 sRGB |
| Tangent-space Normal | `Texture Type = Normal Map`，在目标材质中检查凹凸方向 |
| Roughness | 线性数据。URP Lit 的 Smoothness 为 `1 - Roughness` |
| Metallic | 线性数据。在 URP Lit 通道组合贴图中放在 R |
| AO | 线性数据。使用 URP Lit 通道组合时写入 G，并在材质中绑定遮蔽贴图 |
| Smoothness | 线性数据。在 URP Lit 通道组合贴图中写入 A |
| Material ID、Crack Mask、Fracture Mask | 数据纹理，关闭 sRGB。Material ID 字节 `0` 为外表面，`255` 为断裂面 |

按项目的渲染管线匹配通道布局。颜色和数据纹理的 sRGB 设置分别处理。[Unity 纹理导入设置](https://docs.unity3d.com/cn/2022.3/Manual/texture-type-default.html) · [Unity URP 组合贴图通道](https://docs.unity3d.com/Manual/urp/shaders-in-universalrp-channel-packed-texture.html)
