# Houdini 自动化架构

## 运行链路

在 Rock 目录通过 `tools/Invoke-Hython.ps1` 启动 Houdini 20.5.487 的 `hython.exe`。启动器为各次调用创建独立的 Houdini 首选项路径，向子进程传递禁用 Houdini 包和 `houdini.env` 的设置，并返回实际退出码。`tools/check_environment.py` 记录版本、许可证和 HOM 的 Grid cook 结果，`tools/houdini_common.py` 在生产工具入口约束 Houdini 版本，并集中处理场景读取、SOP cook 和输出发布。 [启动器](tools/Invoke-Hython.ps1) · [HOM 公共代码](tools/houdini_common.py)

| 工具 | 输入、执行与产物 |
| --- | --- |
| `create_test_hip.py`、`create_sop_network.py` | 从工作区 VEX 和 Grid 参数构建 SOP 网络，cook 后发布新的 HIP。测试场景使用 21×21 Grid，独立建网工具接受行列参数。 |
| `execute_vex.py` | 将 VEX 载入 Attribute Wrangle 参数，对临时 Grid 或指定 HIP 中的 SOP 执行。可发布新 HIP。 |
| `inspect_geometry.py`、`export_geometry_report.py` | 对输入 HIP 中指定 SOP 重新 cook，输出拓扑、包围盒及属性报告。导出工具将同一报告写入 JSON。 |
| `render_preview.py` | 冻结源几何后在内存中创建独立预览场景，使用正交相机、固定灯光和 Karma CPU 发布 PNG。输入对象的变换和灯光不参与预览。 |

测试形状由 `/obj/terrain` 下的 Grid、高度 Wrangle、Normal、颜色 Wrangle 和输出 Null 依次计算。`create_sop_network.py` 把 VEX 写入 Wrangle 的 `snippet`，保存的 HIP 持有该源码。检查点可在缺少外部 `.vex` 文件的目录中打开和 cook。修改规则时，先改 `vex/` 或 Python 源码，再生成一个新 HIP 并通过几何断言，最后更新检查点。 [VEX 编码规范](docs/vex-style.md) · [Houdini API 使用规范](docs/houdini-20.5-api.md)

HIP、JSON 和 PNG 在目标同卷的暂存目录中生成。工具检验产物存在且非空后，通过 Windows 重命名发布到新路径。已有输出路径在入口检查和最终发布两处都有碰撞保护。输入 HIP 在内存中打开，磁盘文件只用作读取。并发条件下的实际行为由 Phase 7 验收。

## 测试、保留与恢复

`run_smoke_test.py` 为每次验证分配独立的 `artifacts/smoke/run-*` 目录。创建、检查、导出、预览和核验使用独立的 `hython` 子进程，所有命令及退出码写入 `result.json`，每步保留 stdout 和 stderr。核验会重新打开 HIP，比较 441 个点、400 个面和 1600 个顶点的拓扑及报告，检查每个点的高度、颜色和法线，核对 HIP SHA-256，解码 640×480 PNG，并检查错误 VEX 的退出码和诊断。 [自动化测试规范](docs/automation-testing.md)

`artifacts/` 保存本机执行日志、临时 HIP、预览和首选项。`checkpoints/` 保存交付所需的 HIP、几何 JSON、预览以及阶段验收证据。同一 HIP 检查点可供多个阶段引用，SHA-256 用于核对副本是否与上一次验收一致。正式检查点从新的、已通过验证的产物更新。

1. 恢复时依次读取 `AGENTS.md`、`PROJECT_STATUS.md`、`ARCHITECTURE.md` 和 `TEST_REPORT.md`。
2. 从 Rock 目录执行 `python -B tools/check_phase.py`，核对本项目的 Git 修改、阶段提交、HIP 检查点和验收证据。也可执行 `git status --short -- .` 和 `git log -n 5 --oneline -- .` 查看原始 Git 记录。
3. 从命令指出的阶段继续。若工作区已通过验收但缺少对应提交，完成该阶段的限定范围提交。依赖发生变化或证据失效时重跑受影响的检查。失败时记录诊断和尝试过的修复，重测到通过或确定具体阻塞。
4. 阶段通过后记录各 Agent 状态、代码、测试证据、HIP 检查点和必要缓存。只提交 Rock 中该阶段的显式路径，随后启动下一阶段。

## 阶段依赖与职责

| Phase | 执行范围 |
| --- | --- |
| 0 | 建立状态、恢复基线和限定范围的 Git 提交 |
| 1 | 验证目标 Houdini、hython 和 HOM |
| 2 | 验证六个开发与检查工具 |
| 3 | 运行端到端场景测试并保存 HIP |
| 4 | 核对编码、API 和自动化规范 |
| 5 | 从提交恢复检查点并独立 cook |
| 6 | 扩充 CLI 回归检查 |
| 7 | 验证中断恢复、安全重试和并发发布 |
| 8 | 校验 PNG 交付并登记 `NEEDS_ARTIST_REVIEW` |
| 9 | 审计提交、检查点和交付证据 |

Main Agent 按阶段依赖管理状态、分配独立任务、集成结果和执行验收。各 Agent 在各自文件或测试范围内并行工作，报告代码、测试结果和任务状态。单项失败时继续同一阶段的独立工作，待依赖修复并重新通过验收后再推进。状态、负责人和下一步以 `PROJECT_STATUS.md` 为准。

PNG 自动检查覆盖约定的技术指标。构图、材质和光照的艺术判断单独记录为 `NEEDS_ARTIST_REVIEW`。

## 程序化岩石资产

`create_procedural_rock.py` 把 `rock_geometry.py` 的封底网格、`vex/rock/` 的层理与颜色以及 `rock_studio.py` 的可调摄影场景组合为可编辑 HIP。生成器保存 Wrangle 源码，渲染器通过已保存的 ROP 重开同一场景。资产交付、恢复与 R0–R9 的 Git 证据由 `python -B tools/check_rock_delivery.py` 核对。[程序化岩石使用说明](docs/procedural-rock.md)
