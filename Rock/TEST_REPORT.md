# Houdini 自动验收报告

阶段状态和验收条件见 [PROJECT_STATUS.md](PROJECT_STATUS.md)。已有测试按原始退出码和产物采纳，恢复或回归只执行新增的检查以及受变更影响的验证。

验证环境为 Windows、Houdini 20.5.487、Python 3.11.7。期望失败的命令按记录中的预期退出码判定。

## 检查点与缓存

`checkpoints/terrain.hip` 是前序完整自动化测试保存的 HIP。`checkpoints/geometry.json` 和 `checkpoints/preview.png` 保存报告与渲染缓存。阶段证据保存在 `checkpoints/evidence/`，原始运行日志在 `artifacts/`。Phase 0 已核对基线运行目录、HIP 检查点和缓存哈希。

## Phase 1

采纳已有环境探测。HOM 返回 20.5.487，Python 3.11.7，Grid 生成 4 点 1 面，退出码 0。[环境报告](docs/environment-report.md) · [原始日志和数据](checkpoints/evidence/phase-01.json)

## Phase 2

采纳六个独立 CLI 的运行证据。校验 CLI 成功退出、检查与导出 JSON 一致，以及缺失 HIP、错误 SOP、VEX 编译失败和拒绝覆盖的诊断。Mantra 许可失败后验证了 Karma CPU。[退出码、标准输出和错误日志](checkpoints/evidence/phase-02.json)

## Phase 3

采纳已通过的完整烟雾测试，包含六个独立进程、全部原始日志、441 点、400 个四边形、1600 个顶点，以及 PNG 640×480 解码结果。HIP 实际 SHA-256 与原始记录相同。[运行结果](checkpoints/evidence/phase-03.json) · [HIP](checkpoints/terrain.hip)

## Phase 4

在当前文档集合上复验 Python 3.11 语法、PowerShell 解析和 Markdown 本地链接。可运行规范所记录的清洁会话 smoke 命令已在 Phase 3 成功退出，探测和 smoke 实验沿用原始运行。[静态验收](checkpoints/evidence/phase-04.json)

## Phase 5

从 Phase 3 提交恢复 HIP、JSON、PNG 与哈希清单。Git archive 的子 shell 被沙箱拒绝后改用 git cat-file，并按 SHA-256 解析旧提交继承的本地 Git LFS 对象。新的 hython 在无外部 VEX 的快照中成功验证几何和预览，恢复件哈希保持一致。Rock 检查点此后直接保存为 Git blob。[恢复验收与原始日志](checkpoints/evidence/phase-05.json)

## Phase 6

并行验证 4×6 Grid 的 24 点、15 个四边形和 60 个顶点，覆盖点、面、顶点和 detail Wrangle 的属性所有者与赋值。含中文与空格的 HIP、VEX 和 JSON 路径测试通过。空 SOP 返回零计数和空包围盒，错误节点与同路径输出保留异常日志，检查点哈希一致。[两组回归结果和日志](checkpoints/evidence/phase-06.json)

## Phase 7

失败 VEX 退出 1 且无残留，修正后同路径保存成功，重开读回 441 个标记值。两个发布者均完成暂存后竞争同一文件，最终只有一个胜者，产物逐字节与胜者一致。恢复命令核对 Git，并验证已通过但待提交等六种状态选择。[重试、并发和恢复证据](checkpoints/evidence/phase-07.json)

## Phase 8

已提交 PNG 可解码为 640×480。按 alpha ≥128 计前景覆盖 13.39%，前景暖色像素 49.74%、冷色像素 36.77%。实际 PNG 与提交对象的 SHA-256 一致。构图、布光和美术呈现另列为 NEEDS_ARTIST_REVIEW。[像素计数、阈值与日志](checkpoints/evidence/phase-08.json) · [待审预览](checkpoints/preview.png)

## Phase 9

审计 Phase 0–8 的逐阶段提交、Git 对象与工作区证据的一致性，并核对 HIP、JSON、PNG 的 SHA-256。静态检查通过 15 个 Python 文件、2 个 PowerShell 文件和 9 份 Markdown 的本地链接。首次 Git 空白检查检出哈希清单的 CRLF，统一为 LF 后复验通过。构图、布光和美术呈现仍为 NEEDS_ARTIST_REVIEW。[最终验收与诊断](checkpoints/evidence/phase-09.json)

## 视觉审查

`NEEDS_ARTIST_REVIEW`。构图、布光和美术呈现需要单独人工判断，自动检查以几何契约和 PNG 像素证据为准。
