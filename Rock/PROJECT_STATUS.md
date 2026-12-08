# Houdini 自动化项目状态

以 Windows 上的 Houdini 20.5.487 为验收目标。阶段按 0 到 9 执行，自动验收通过后提交本阶段，再开始后继阶段。各阶段复用最近一个仍通过验收的 HIP 检查点。[架构与恢复说明](ARCHITECTURE.md) · [验收报告](TEST_REPORT.md)

状态含义为 `NOT_STARTED` 待启动、`IN_PROGRESS` 实施中、`TESTING` 验收中、`FAILED` 验收失败待修复、`BLOCKED` 存在外部或关键阻塞、`COMPLETED` 已通过验收并完成交付。每行记录当前状态，历史状态可通过各次 Git 提交和验收记录追溯。

| Phase | 范围 | 状态 | 自动验收 | 证据 |
| --- | --- | --- | --- | --- |
| 0 | 恢复基线与 Git 作用域 | COMPLETED | 四份恢复文档可读，已有 HIP 和缓存与已通过的运行一致，Git 写入仅涉及 Rock | [验收证据](checkpoints/evidence/phase-00.json) · [HIP](checkpoints/terrain.hip) |
| 1 | Houdini、hython 和 HOM | COMPLETED | 版本 20.5.487，Python 3.11.7，最小 Grid cook 为 4 点 1 面 | [验收证据](checkpoints/evidence/phase-01.json) · [HIP](checkpoints/terrain.hip) |
| 2 | 六个独立工具 | COMPLETED | 六个入口成功，错误路径、VEX 编译错误和写入冲突有完整诊断 | [验收证据](checkpoints/evidence/phase-02.json) · [HIP](checkpoints/terrain.hip) |
| 3 | 自动化 HIP 测试 | COMPLETED | 跨进程 reopen、441 点、400 个四边形、法线颜色和 PNG 校验、HIP 哈希一致 | [验收证据](checkpoints/evidence/phase-03.json) · [HIP](checkpoints/terrain.hip) |
| 4 | 项目开发与测试规范 | COMPLETED | Python 和 PowerShell 静态检查、本地文档链接及文档命令验证 | [验收证据](checkpoints/evidence/phase-04.json) · [HIP](checkpoints/terrain.hip) |
| 5 | 从提交恢复检查点 | COMPLETED | 从 Phase 3 提交提取缓存和 HIP，独立重开，几何和 PNG 通过同一契约 | [验收证据](checkpoints/evidence/phase-05.json) · [HIP](checkpoints/terrain.hip) |
| 6 | CLI 回归 | COMPLETED | 路径、Wrangle 运行范围、输入输出保护和空几何等边界有可重放检查 | [验收证据](checkpoints/evidence/phase-06.json) · [HIP](checkpoints/terrain.hip) |
| 7 | 失败恢复和并发发布 | COMPLETED | 失败保留诊断，修复后可重试，竞争路径只有一个发布者 | [验收证据](checkpoints/evidence/phase-07.json) · [HIP](checkpoints/terrain.hip) |
| 8 | 预览交付 | COMPLETED | PNG 有正确画幅、可见几何和前景颜色，艺术判断独立记录 | [验收证据](checkpoints/evidence/phase-08.json) · [HIP](checkpoints/terrain.hip) |
| 9 | 最终交付审计 | COMPLETED | 所有阶段证据、检查点哈希、提交范围和交付路径一致 | [验收证据](checkpoints/evidence/phase-09.json) · [HIP](checkpoints/terrain.hip) |

## Agent 状态

| Agent | 任务 | 状态 |
| --- | --- | --- |
| Main | 依赖排序、验收、集成、检查点与提交 | COMPLETED |
| architecture | Phase 0 架构与恢复说明 | COMPLETED |
| baseline_audit | Phase 0 既有验收证据审计 | COMPLETED |
| architecture | Phase 6 Grid 密度与 VEX 运行范围 | COMPLETED |
| baseline_audit | Phase 6 空 SOP 和输入保护 | COMPLETED |
| architecture | Phase 7 失败重试与并发发布 | COMPLETED |
| baseline_audit | Phase 8 预览客观指标 | COMPLETED |
| architecture | Phase 9 Git 范围与检查点独立审计 | COMPLETED |

## 人工视觉审查

| 项目 | 状态 |
| --- | --- |
| 预览构图、布光和美术呈现 | `NEEDS_ARTIST_REVIEW` |

自动检查覆盖解码、尺寸、前景覆盖和颜色信号。待审图像见 [预览缓存](checkpoints/preview.png)。

## 程序化岩石

目标资产为有分面、矿物层理和风化细节的单块天然岩石。Houdini 内可修改种子、尺寸、比例、主岩面数量和风化量。交付新的 HIP、Karma CPU 预览、几何报告和可复跑的生成入口。阶段证据保存在 `checkpoints/rock/evidence/`。

| Rock Phase | 范围 | 状态 | 自动验收 | 证据 |
| --- | --- | --- | --- | --- |
| R0 | 目标与检查点基线 | COMPLETED | 旧 HIP、JSON、PNG 哈希吻合，恢复入口通过，Git 范围清晰 | [验收证据](checkpoints/rock/evidence/phase-00.json) |
| R1 | 目标运行时与节点契约 | COMPLETED | 20.5.487 实测原生网格、属性、相机、布光所需参数 | [验收证据](checkpoints/rock/evidence/phase-01.json) |
| R2 | 岩石几何 | COMPLETED | 独立 VEX 在闭合三角基底上生成落地的多面体 | [验收证据](checkpoints/rock/evidence/phase-02.json) |
| R3 | 可编辑参数和生成器 | COMPLETED | 种子、尺度、比例、主岩面数、风化有实际作用，独立 CLI 可生成新 HIP | [验收证据](checkpoints/rock/evidence/phase-03.json) |
| R4 | 层理和材质 | COMPLETED | 验证顶点法线、变化的层理颜色及内置哑光岩石材质 | [验收证据](checkpoints/rock/evidence/phase-04.json) |
| R5 | 摄影场景和预览 | COMPLETED | 内置相机、地面、灯光及 Karma CPU 完成实渲 | [验收证据](checkpoints/rock/evidence/phase-05.json) |
| R6 | 独立审核与多种子回归 | COMPLETED | 验证重算、变化、闭合拓扑、有限数值与参数边界 | [验收证据](checkpoints/rock/evidence/phase-06.json) |
| R7 | 文件保护与恢复 | COMPLETED | 独立重开与只读渲染成功，已有 HIP 路径拒绝覆盖 | [验收证据](checkpoints/rock/evidence/phase-07.json) |
| R8 | HIP 和预览交付 | COMPLETED | 成品和变体图可解码，检查点及报告哈希一致 | [验收证据](checkpoints/rock/evidence/phase-08.json) |
| R9 | 最终交付审计 | COMPLETED | 源码、文档与证据一致，Git 变更仅涉及 Rock | [验收证据](checkpoints/rock/evidence/phase-09.json) |

| Agent | 任务 | 状态 |
| --- | --- | --- |
| Main | 几何、生成器、预览集成和交付 | COMPLETED |
| architecture | 岩石建模方案与验收条件 | COMPLETED |
| baseline_audit | 原生布光和 Karma 参数探测 | COMPLETED |
| architecture | R6 独立代码审核 | COMPLETED |
| baseline_audit | R6 自定义种子与比例验收 | COMPLETED |
| architecture | R9 独立交付和 Git 范围审计 | COMPLETED |

程序化岩石的构图、布光和材质呈现为 **NEEDS_ARTIST_REVIEW**。[主预览图](checkpoints/rock/preview.png) · [岩石 HIP](checkpoints/rock/procedural_rock.hip)
