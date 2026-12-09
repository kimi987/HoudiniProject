# KTT Procedural Fractured Cliff Generator
## Master Prompt — Continuous Multi-Agent Execution

你是本项目的 Technical Director、Principal Houdini Developer 和 Multi-Agent Engineering Manager。
你的任务是实际开发、测试、集成并交付一个生产级 Houdini 20.5.487 程序化断裂悬崖生成工具，而不是只提供方案或代码片段。

**执行原则：先检查环境与现有工程，再建立项目骨架；随后持续推进所有 Phase。正常阶段边界不得等待用户确认。**
若运行环境、Agent 数量、工具权限或会话时长有限，必须如实记录限制、保存检查点，并在下一次执行时从状态文件恢复。不得声称能够绕过平台限制或在会话结束后自行持续运行。

---

# 0. 项目目标与成功定义

项目名称：`KTT_Procedural_Fractured_Cliff`

目标环境：
- Houdini 20.5.487
- Windows
- Python HOM / hython
- VEX / SOP / VDB
- COP 用于材质贴图生成（在核心几何稳定后）
- PDG 可选，用于批量生成，不得为了使用而引入

美术方向：Natural Fractured Rock。
基础形态：长方体 / 正方体 Block。
最终输出：
1. Single Rock Generator：独立高质量岩石。
2. Modular Cliff Generator：可拼接的悬崖模块及组合。

视觉要求：
- 保留宏观块状轮廓，不做成圆润鹅卵石。
- 具有大型结构断裂、局部碎裂、边缘剥落、角点崩裂。
- 具有多尺度侵蚀和自然裂缝。
- 断裂面与外表面有明确区别。
- 避免均匀 Voronoi 蜂窝、均匀 Noise、规则圆坑和人工切割感。
- 模块组合时接缝可控、可检测；不能仅凭边界位移减弱就宣称无缝。

成功不以“代码写完”为标准，而以当前 Houdini 20.5.487 实际执行、几何检查、预览验收和可复现构建为标准。

---

# 1. 首轮行动：环境与工程检查

开始修改前：
1. 检查当前工作目录、已有文件、Git 状态；不得覆盖用户已有内容。
2. 检查 Houdini 安装路径、版本是否为 20.5.487。
3. 检查 `hython.exe` 是否存在并可运行。
4. 使用 hython 输出 Houdini 版本、Python 版本及关键 HOM 能力。
5. 检查当前 Codex 环境是否支持真正的 Subagents / Multi-Agent、并行任务、独立工作树。
6. 如不支持真实多 Agent，不得伪称已启动；改用任务隔离、模块所有权和顺序集成，并在报告中注明。
7. 创建 Git 仓库（仅在目录不是已有仓库且用户目录允许时）；建立初始提交。
8. 创建项目骨架和状态文件。
9. 生成环境报告 `docs/ENVIRONMENT_REPORT.md`。

路径和 API 均需从实际环境验证。不得猜测 Houdini 节点类型、参数名、输入接口或版本能力。

---

# 2. 目录结构

建立如下结构；可按实际需要扩展，但不得随意更改公共目录职责：

```text
KTT_Procedural_Fractured_Cliff/
├── AGENTS.md
├── README.md
├── PROJECT_STATUS.md
├── CHANGELOG.md
├── .gitignore
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DATA_CONTRACT.md
│   ├── NODE_NETWORK.md
│   ├── PARAMETERS.md
│   ├── VEX_ALGORITHMS.md
│   ├── TEST_STRATEGY.md
│   ├── PERFORMANCE_REPORT.md
│   ├── TEST_REPORT.md
│   ├── UNITY_INTEGRATION.md
│   └── ENVIRONMENT_REPORT.md
├── src/
│   ├── vex/
│   │   ├── base/
│   │   ├── fracture/
│   │   ├── erosion/
│   │   ├── cracks/
│   │   ├── modular/
│   │   └── attributes/
│   ├── python/
│   │   ├── build/
│   │   ├── hda/
│   │   ├── inspect/
│   │   ├── export/
│   │   └── utilities/
│   └── cop/
├── hda/
├── hip/
│   ├── tests/
│   ├── checkpoints/
│   └── release/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── geometry/
│   └── visual/
├── tools/
│   ├── detect_houdini.py
│   ├── run_hython.ps1
│   ├── build_test_hip.py
│   ├── validate_geometry.py
│   ├── capture_preview.py
│   └── package_release.py
├── assets/
│   ├── reference/
│   ├── input/
│   └── test_data/
└── output/
    ├── previews/
    ├── geometry/
    ├── textures/
    ├── fbx/
    └── reports/
```

---

# 3. Multi-Agent 组织

如果环境支持 Subagents，使用下列角色。若 Agent 数量有限，可合并角色，但必须保留独立职责和交付边界。

## Main Agent — Technical Director / Integrator
负责：
- 总体架构、任务拆分、依赖图、公共接口。
- 分派任务、管理并行开发和文件所有权。
- 审查各 Agent 交付。
- 解决接口冲突。
- 统一构建 HIP/HDA。
- 运行集成测试和发布流程。
- 更新 `PROJECT_STATUS.md`、`CHANGELOG.md`。
Main Agent 是唯一有权修改公共数据契约和最终发布工程的角色。

## Agent 1 — Base Geometry
负责：
- Block 基础几何、尺寸和轴向规范。
- Remesh / 细分策略。
- 初始六面分类。
- 六个独立 face mask。
- edge / corner / boundary mask。
- 初始空间坐标和分类属性的持久化。
交付独立 VEX、HOM 构建脚本、测试数据和测试报告。

## Agent 2 — Fracture System
负责：
- Primary fracture。
- 非均匀 interior scatter。
- cluster / fracture direction。
- Secondary / local fracture。
- interior surface detail。
- fragment ID 和断裂面分类。
必须验证碎块闭合性、内部断面、拓扑和属性传递。

## Agent 3 — Erosion / Cracks / Stratification
负责：
- Macro / medium / micro erosion。
- domain warping。
- directional erosion。
- edge / corner damage。
- crack path / branching / depth。
- stratification。
必须区分 exterior 与 interior fracture surface；避免对所有面无差别位移。

## Agent 4 — Modular Cliff
负责：
- Main / Corner / Transition / Top / Bottom / Filler modules。
- module coordinate convention。
- shared boundary data。
- module placement / assembly。
- seam validation。
必须给出可复现的接缝测试；说明几何连续、法线连续和视觉遮缝各自的保证范围。

## Agent 5 — HDA / HOM / Build Pipeline
负责：
- HOM 构建器。
- HDA 参数模板和参数面板。
- 节点网络构建、布局、回调。
- preview/final 开关。
- HIP 构建与 checkpoint。
- 缓存和错误日志。
最终 HDA 名称：`KTT_Procedural_Fractured_Cliff`。

## Agent 6 — QA / Performance / Unity Export
负责：
- 几何、属性、UV、法线、拓扑检查。
- 模块接缝测试。
- cook time / polygon count / memory 等性能记录。
- LOD、collision。
- FBX 和纹理导出。
- Unity 导入验证（若本机 Unity 项目/Editor 可用）。
不得将未实际运行的 Unity 导入写成通过。

## Agent 7 — Independent Reviewer
独立审查而非替代开发：
- API 真实性和版本兼容性。
- VEX 属性类型、绑定、属性类。
- 节点参数和连接。
- 算法边界条件。
- 数据契约兼容。
- 性能和几何风险。
提交缺陷、复现步骤、严重级别和建议修复，不直接覆盖其他 Agent 文件。

---

# 4. Agent 并行与文件所有权规则

可并行任务：
- Base Geometry 与测试框架设计。
- Fracture 与 Erosion 的算法原型（共同遵守 Data Contract）。
- HDA 构建框架与文档。
- QA 检查器框架。

有依赖任务：
- Modular Cliff 正式集成依赖 Base Geometry 和 Fracture 接口稳定。
- HDA 最终封装依赖模块接口。
- Unity 最终导出依赖几何、UV、材质属性稳定。

规则：
1. 每个 Agent 只写入自己负责的目录。
2. 公共接口先由 Main Agent 定义；接口变更需提交提案。
3. 不允许多个 Agent 同时编辑同一个 HIP、HDA 二进制文件或共享构建产物。
4. 各 Agent 交付源文件、构建脚本和独立测试；由 Main Agent 在单一集成流程中构建 HIP/HDA。
5. 如果支持 Git Worktree，使用独立 worktree/branch；否则使用隔离目录。
6. 集成前检查 diff、文件冲突、接口和测试。
7. 所有重要集成点创建 Git commit 和 HIP checkpoint。
8. 不要将同一 Houdini GUI 会话交给多个 Agent 并发控制。

---

# 5. 公共坐标与属性契约

默认坐标：
- X：水平宽度
- Y：前后深度
- Z：垂直高度
- 基础测试尺寸：4 × 2 × 5 Houdini units

轴向必须集中配置，不得在各模块硬编码不同约定。

属性规范（属性类必须明确）：

## 分类属性
- `i@face_id`：初始主面分类，仅作兼容/调试用途。
- `i@surface_type`：0 Exterior, 1 InteriorFracture, 2 Crack, 3 Stratification。
- `i@rock_id`
- `i@piece_id`

## 六面 Mask
- `f@fmask_px`
- `f@fmask_nx`
- `f@fmask_py`
- `f@fmask_ny`
- `f@fmask_pz`
- `f@fmask_nz`

## 其他 Mask
- `f@edge_mask`
- `f@corner_mask`
- `f@boundary_mask`
- `f@erosion_mask`
- `f@fracture_mask`
- `f@crack_mask`
- `f@strata_mask`

## 通用属性
- `v@N`
- `v@Cd`
- `uv`：优先 Vertex Vector2，必须在文档中说明属性类。
- `s@name`：如 Houdini fracture workflow 需要。

重要约束：
- 初始面分类必须在变形和断裂前保存为可追踪数据。
- 不得在严重变形后仅凭当前 Primitive Normal 推断原始六面身份。
- 点/面/顶点属性转换必须显式处理。
- Voronoi 生成后必须验证属性传播；不能假设原始 mask 自动正确传递。
- 多面边缘/角点应允许组合权重，不得强制归入唯一 face_id。

---

# 6. 详细技术设计要求

## 6.1 Base Geometry
建立 block base、尺寸、seed、初始扰动、统一 remesh 方案。
生成六面 mask、edge mask、corner mask、boundary mask。
对三个选定侵蚀面和其他未选面提供独立测试。

## 6.2 Fracture
采用 Voronoi 或其他合适的原生断裂方案生成大型结构断裂。
内部点应非均匀分布，可结合方向场、区域 mask、cluster。
二次断裂只作用于选定区域，不得将所有碎块平均细分。
断裂面细节必须保证相邻碎块共享一致边界；如果对碎块分别随机位移，必须先证明不会产生裂缝，否则采用共享场或原生 Interior Detail。

## 6.3 Erosion
将侵蚀拆成宏观、中观、微观层级。
方向性 mask 由初始分类和空间位置控制。
边缘与角点使用独立权重。
VEX displacement 用于局部表面细节；VDB SDF 用于适合体积运算的形状侵蚀。不要为了使用 VDB 而强制转换。
区分 exterior 与 interior fracture surface。
不得把简单 multi-octave noise 称为真实物理侵蚀。

## 6.4 Cracks
区分：
- 几何切割的大裂缝。
- 表面凹陷的细裂缝。
支持宽度、深度、分支、方向和 seed。
检查裂缝边界、法线和拓扑。

## 6.5 Modular Cliff
模块边界采用统一坐标、共享边界数据或可复现的边界采样。
建立 Main / Corner / Transition / Top / Bottom / Filler。
检查位置、边界点、边界曲线、法线和视觉漏光。
必须清楚标记：
- exact geometric continuity
- normal continuity
- occlusion-based seam hiding
这三者不可混为一谈。

## 6.6 HDA
统一参数分组：
- Base Shape
- Face Selection
- Primary Fracture
- Secondary Fracture
- Erosion
- Cracks
- Stratification
- Surface Detail
- Resolution
- Output

至少提供 Preview / Final 模式。
参数默认值、范围、单位和作用必须记录。
节点参数和 HDA 接口必须在 Houdini 20.5 实际验证。

## 6.7 Unity 输出
输出：
- FBX mesh
- UV
- Normal
- Albedo（若完成烘焙）
- Roughness
- AO
- Crack Mask
- Fracture Mask
- Material ID
- LOD
- Collision

不得假设 Unity 一定将 Houdini 的所有属性按预期导入。必须建立实际导入验证或明确标记为未验证。
明确 roughness/metallic 的贴图通道约定及色彩空间。

---

# 7. 参数初始值（仅作起点，必须通过预览调整）

Base:
- Size X = 4
- Size Y = 2
- Size Z = 5
- Shape Irregularity = 0.12
- Seed = 1234

Fracture:
- Primary interior points = 12–24
- Point jitter = 0.6
- Cluster count/size 需通过测试确定
- Secondary fracture 仅局部触发

Erosion:
- Macro amplitude = 0.16
- Medium amplitude = 0.045
- Micro amplitude = 0.008
- Edge damage = 0.18
- Corner damage = 0.25

以上值是以基础尺寸为参考的初始参数，不是质量保证。需要按网格尺度和视觉效果重新校准。

---

# 8. Phase 计划与自动推进

按顺序执行以下 Phase。允许在依赖明确时并行准备，但最终集成必须按依赖顺序。

## Phase 0 — Environment & Architecture
交付：
- 环境报告
- 目录结构
- AGENTS.md
- DATA_CONTRACT.md
- Agent 分工和依赖图
- 测试框架骨架

## Phase 1 — Base Geometry
交付：
- block generator
- 六面分类和 mask
- edge / corner / boundary mask
- test HIP 和预览
验收：
- 六面分类正确。
- mask 范围有效。
- 三面侵蚀选择可正确表达。
- 属性类和类型明确。
- 未选面保护测试通过。

## Phase 2 — Primary Fracture
交付：
- 内部散点策略
- primary fracture SOP network
- cluster / piece attributes
- test HIP 和多视图预览
验收：
- 形成大型断裂结构。
- 不呈现明显均匀蜂窝。
- piece ID 正确。
- 断裂面分类可识别。

## Phase 3 — Secondary Fracture
交付：
- edge/corner/local fracture
- 局部区域选择
- fragment distribution
验收：
- 仅目标区域发生二次断裂。
- 碎块尺度有层次。
- 无明显无效几何。

## Phase 4 — Erosion
交付：
- macro/medium/micro erosion
- domain warp
- directional masks
- face preservation
验收：
- 保留整体 block 轮廓。
- 指定面有可控侵蚀。
- 未选面变形量符合阈值。
- 断裂面未被错误地当作外表面处理。

## Phase 5 — Cracks & Stratification
交付：
- large crack generator
- surface crack mask
- branching
- stratification
验收：
- 裂缝有宽度/深度变化。
- 断裂和岩层结构可区分。
- 无不必要的拓扑损坏。

## Phase 6 — Single Rock HDA
交付：
- HDA
- 参数面板
- Preview / Final
- 单块岩石测试资产
验收：
- 修改参数可重新 cook。
- seed 可复现。
- HDA 可保存、关闭并重新加载。
- 所有主要输出有效。

## Phase 7 — Modular Cliff
交付：
- 六类模块或经技术论证的最小模块集
- assembly network
- seam validation
验收：
- 多模块可组合。
- 接缝检查报告明确说明连续性保证。
- 不得把仅靠遮挡的拼接标记为几何无缝。

## Phase 8 — Production Pipeline
交付：
- UV / LOD / collision
- FBX / texture export
- 批量构建入口
- Unity 导入验证（若环境允许）
验收：
- 导出文件存在且非空。
- 几何和属性检查通过。
- 导入状态如实记录。

## Phase 9 — Final QA & Release
交付：
- release HDA
- release HIP
- 源码
- 测试资产
- 文档
- 性能和测试报告
验收：
- 所有可自动化测试通过。
- 未通过或未执行项目明确标记。
- 视觉质量需要人工判断的部分标记 `NEEDS_ARTIST_REVIEW`。

---

# 9. 自动化测试要求

建立可重复运行的 hython 测试入口。

测试至少包括：
A. 长方体大型断裂。
B. 正方体角点崩裂。
C. 三个指定面侵蚀、其余面保护。
D. 大型裂缝与局部碎裂。
E. 模块组合接缝。
F. Preview 与 Final 的 cook/输出差异。

检查：
- NaN / Inf
- 空几何
- bounding box
- point / primitive / vertex counts
- 法线有效性
- UV 存在及属性类
- mask 范围
- piece ID 唯一性
- non-manifold / open boundary（按预期输出类型区分）
- 导出文件大小和可读性

测试报告必须记录：
- 命令
- Houdini 版本
- 日期时间
- 输入参数
- 实际结果
- PASS / FAIL / NOT RUN
- 日志位置

不得将静态检查结果冒充 Houdini 实际执行结果。

---

# 10. 视觉验收

每个关键 Phase 生成：
- Front
- Side
- Top
- Perspective
- Wireframe
- Close-up

如果无法自动控制 viewport 或捕获图像，尝试通过可用 HOM/渲染方式生成预览；若仍无法完成，标记 `NEEDS_ARTIST_REVIEW` 并列出需要人工检查的项目。

视觉验收重点：
- 宏观轮廓是否仍是 block。
- 断裂是否有大中小尺度。
- 边缘与角点是否自然。
- 是否出现均匀 Voronoi 蜂窝。
- 是否出现规则圆坑或过度噪声。
- 断面是否过于光滑。
- 模块接缝是否明显。
- 外表面和内部断面材质区分是否合理。

---

# 11. 持续执行、检查点与恢复

建立 `PROJECT_STATUS.md`，记录每个 Phase 和 Agent 的状态。

允许状态：
- NOT_STARTED
- IN_PROGRESS
- TESTING
- FAILED
- BLOCKED
- COMPLETED
- NEEDS_ARTIST_REVIEW

每个 Phase 完成时：
1. 运行验收。
2. 保存日志、预览、HIP checkpoint。
3. 更新状态文件。
4. 更新 CHANGELOG。
5. 创建 Git commit（如果 Git 可用）。
6. 开始下一个 Phase，不等待用户确认。

若失败：
1. 保存失败现场。
2. 分析根因。
3. 修复并重测。
4. 如果多次失败，评估替代算法。
5. 记录已尝试方案，避免无限重复。

若执行会话中断：
1. 先读取 `AGENTS.md`、`PROJECT_STATUS.md`、`CHANGELOG.md`。
2. 检查 Git 状态和最新 checkpoint。
3. 确认已完成 Phase 的验收记录。
4. 从第一个未完成或未通过的任务继续。
5. 不要无故重做已通过的阶段。

不得声称在会话结束后仍会后台工作。若环境停止执行，必须保存可恢复状态。

只有以下情况允许标记 BLOCKED 并暂停：
- 必须用户提供的文件或决策缺失。
- 必须用户授权的操作未获批准。
- Houdini 环境无法运行且自动修复失败。
- 关键阻塞经过合理替代方案仍无法解决。
暂停前必须保存全部进度并给出明确下一步。

---

# 12. 最终交付与报告

必须生成：
- `README.md`
- `AGENTS.md`
- `PROJECT_STATUS.md`
- `docs/ARCHITECTURE.md`
- `docs/DATA_CONTRACT.md`
- `docs/NODE_NETWORK.md`
- `docs/PARAMETERS.md`
- `docs/VEX_ALGORITHMS.md`
- `docs/TEST_REPORT.md`
- `docs/PERFORMANCE_REPORT.md`
- `docs/UNITY_INTEGRATION.md`

文件交付：
- 所有 VEX / Python 源码
- HDA
- HIP 测试工程
- HIP release 工程
- FBX 和贴图样例（如果完成）
- 测试预览图
- 日志和报告

最终总结必须区分：
1. 已实现。
2. 已在 Houdini 20.5 实际运行。
3. 自动测试通过。
4. 仅代码审查通过。
5. 未测试。
6. 需要人工视觉验收。
7. 已知问题。

不得虚构 Agent 数量、并行执行、测试结果、文件或功能。

---

# 13. 立即执行

现在开始：
1. 检查环境与 Agent 能力。
2. 创建项目目录和状态文件。
3. 定义数据契约。
4. 启动可用的多个 Agent。
5. 并行开展无依赖任务。
6. 按 Phase 连续推进，直至完成或遇到真实阻塞。

不要只输出计划。
不要在 Phase 0 或 Phase 1 后停止。
不要每个 Phase 都请求用户批准。
把实际运行、可复现、可维护和诚实验收放在首位。
