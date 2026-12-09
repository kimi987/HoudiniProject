# KTT 测试报告

2026-12-09，Windows，Houdini 20.5.487、hython Python 3.11.7、Unity 2022.3.62f3。自动验收为 **PASS**。每份 JSON 包含实际命令、输入、时间、运行时版本及测量结果。[发行核验](../output/reports/release-gate.json)

## Houdini A–F 集成测试

运行 `tests/integration/ktt_suite.py`。默认块体为 4 × 2 × 5，种子 1234。正方体角点回归使用种子 73。[原始结果](../output/reports/integration-matrix.json)

| 项目 | 状态 | 实测 |
|---|---|---|
| A 长方体主断裂 | PASS | 16 个闭合碎块，外表面分类和 114 个内部断面保留 |
| B 正方体角点崩裂 | PASS | 选中角点最大位移约 0.0875 Houdini 单位 |
| C 三面侵蚀 | PASS | +X、+Y、+Z 有位移，保护面位移为 0 |
| D 大裂缝与局部碎裂 | PASS | 次断裂只替换一个父块，输出 20 个闭合碎块，裂缝分支改变采样 |
| E 双模块接缝 | PASS | 默认 Preview 对齐 156 个边界点样本与 53 条外轮廓边。Final 对齐 508 个样本与 91 条外轮廓边 |
| F 质量档位 | PASS | 单块 Preview 727 面，Final 2,522 面，重 cook 签名一致 |

几何检查包含空输出、有限值、范围、点面数量、正常闭合拓扑、分片 ID、`rest`、遮罩、顶点 UV 和单位法线。接缝验收只覆盖测量过的几何连续性。Final 接缝采样外法线的最小点积约 0.881。

## 发行与生产检查

| 项目 | 状态 | 证据 |
|---|---|---|
| 独立 HDA 安装和嵌入 HDA 的 HIP 重开 | PASS | 两个质量档位和两种输出的几何签名一致，种子切换有效。[HDA](../output/reports/release-hda-matrix.json) · [HIP](../output/reports/release-hip-matrix.json) |
| 六类角色与 Main 双模块组装 | PASS | 默认预览及改变宽度、种子后的 Final cook。[独立记录](../output/reports/modular-agent.txt) |
| 两模式 FBX、LOD、包围盒碰撞代理 | PASS | 六份 FBX 由 Houdini 写出并读回，Unity 实际导入后检查轴向、包围盒、两个材质槽、UV0、法线和顶点色。[岩石](../output/reports/fbx-rock.json) · [悬崖](../output/reports/fbx-cliff.json) · [Unity](../output/reports/unity-import.json) |
| 两种子批量导出 | PASS | 种子 37、81 各生成并读回三份 FBX，试验资源保存在本地 `output/runs`。[命令和结果](../output/reports/batch-rock-smoke.json) |
| 两套贴图与 LOD0 一致性 | PASS | 每套六张 512² PNG。UV 样本无严格重叠。岩石 5,972、悬崖 11,944 个三角形的位置和 UV 按 `1e-5` 量化比较均一致。[岩石烘焙](../output/reports/rock-textures.json) · [悬崖烘焙](../output/reports/cliff-textures.json) · [岩石 UV](../output/reports/rock-fbx-uv.json) · [悬崖 UV](../output/reports/cliff-fbx-uv.json) |
| AO 对照 | PASS | 无遮挡可见度为 1.0，完全遮挡为 0.0。[对照记录](../output/reports/rock-ao-fixture.json) |
| 渲染 | PASS | 原生 OpenGL 六视图和两张 900 × 675 Karma CPU 渲染实际生成。[岩石](../output/previews/final-rock-technical) · [悬崖](../output/previews/final-cliff-technical) |
| Python 与 Git 静态检查 | PASS | 编译检查 23 个 Python 源文件，Git 空白字符检查通过 |
| 目标 Unity 场景的材质和碰撞行为 | NOT RUN | 导入使用隔离项目。目标项目未参与测试 |
| GPU 性能与跨版本兼容 | NOT RUN | 实测范围限当前 Windows 上指定的两套运行时 |

原生节点接口与生产路径均实际运行。独立审查另外检查了 HDA 参数定义的持久性、发布前几何校验及法线和 `rest` 约束。首次独立安装发现参数模板只保存在 HIP 实例中，修正后在干净进程通过。首次生产 UV 采样发现狭长 n-gon 重叠，改为先三角化再重新展开，在默认两种输出上复验通过。烘焙报告保留零面积数值细片的数量和总面积。

## NEEDS_ARTIST_REVIEW

- 单块岩石仍以块状轮廓为主。请确认大断裂的切割感、平面尺度、角点崩裂及内外表面材质区分。[单块岩石](../output/previews/final-rock/perspective.png)
- 双模块保留独立壳，接缝几何位置吻合。请检查掠射光下的法线跳变、潜在漏光、镜像重复感和裂缝可读性。[模块化悬崖](../output/previews/final-cliff/perspective.png)
- 渲染使用 Houdini 预览材质与灯光。目标项目中的烘焙贴图绑定、粗糙度观感和 LOD 切换由对应场景验收。

## 复跑

```powershell
.\tools\run_hython.ps1 tests/integration/ktt_suite.py --report output/runs/ktt-rerun.json
.\tools\run_hython.ps1 validate_geometry.py --hip hip/release/KTT_Procedural_Fractured_Cliff.hip --quality-matrix --modular-matrix --report output/runs/hip-rerun.json
.\tools\run_hython.ps1 validate_geometry.py --hda hda/KTT_Procedural_Fractured_Cliff.hda --quality-matrix --modular-matrix --report output/runs/hda-rerun.json
python -B tools/check_release.py --report output/runs/release-rerun.json
```

Unity 的完整本地日志路径记录在 `unity-import.json` 的 `unity_log`，外部渲染器或 SOP 失败会在执行进程的 stderr 输出错误和 Python 回溯。[Unity 复跑](UNITY_INTEGRATION.md)
