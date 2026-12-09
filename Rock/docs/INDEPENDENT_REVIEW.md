# 独立审查

负责断裂与模块的工作代理在集成阶段审查由 Main 和其他代理拥有的 HDA、检查程序和 UV 链路。独立检查覆盖保存和重新安装、发布前接缝校验、顶点法线及 `rest` 有限值要求。

| 项目 | 审查结果 |
|---|---|
| HDA 发行 | 参数模板写入 operator 定义。装入独立库与重开嵌入库后，两种模式的几何签名一致。[HDA](../output/reports/release-hda-matrix.json) · [HIP](../output/reports/release-hip-matrix.json) |
| 接缝与属性 | 发布前验证接缝平面、样本和边，发布件重新 cook 时检查闭合片、`rest` 与顶点法线。[发布报告](../output/reports/release-build.json) |
| 替代 UV 方案 | 在 Houdini 20.5.487 测过 Auto Seam、UV Flatten、UV Layout 链路，候选设置在采样中有重叠。发行使用先三角化后重新展开，缓存、FBX 和贴图通过坐标及哈希交叉核验。[发行核验](../output/reports/release-gate.json) |
| 美术判定 | `NEEDS_ARTIST_REVIEW`。接缝法线连续性、自然岩石观感和目标场景材质需要观察 |
