# First-Principles Engineering

For non-trivial engineering tasks, reason from first principles before modifying code.

## Core Rules

1. **Define the real problem**

   * Separate observed behavior, desired result, suspected cause, and proposed solution.
   * The user's suspected cause is a hypothesis, not a fact.

2. **Separate facts from assumptions**

   * Base conclusions on code, specifications, logs, captures, profiling, tests, mathematics, or reproducible behavior.
   * Explicitly identify assumptions when they materially affect the conclusion.

3. **Build a causal model**
   Determine:

   * where data comes from
   * how it is transformed
   * who consumes it
   * execution order
   * ownership and lifetime
   * synchronization
   * relevant invariants and constraints

4. **Reason from the lowest useful abstraction**
   Do not treat framework conventions as fundamental behavior.
   Descend to the runtime, API, hardware, memory, or execution model when necessary.

5. **Debug by hypothesis, not random edits**
   For each important hypothesis:

   * predict what should happen if it is true
   * design the smallest experiment that can falsify it
   * use evidence to eliminate causes

6. **Find root cause before fixing symptoms**
   Prefer the smallest change that breaks the actual causal chain.

7. **Performance requires a bottleneck**
   Reduce performance claims to measurable resources such as:

   * CPU/GPU work
   * memory
   * bandwidth
   * cache behavior
   * synchronization
   * overdraw
   * draw/dispatch overhead
   * algorithmic complexity

   Prefer quantitative estimates over vague terms such as "expensive".

8. **Verify changes**
   Compilation is not sufficient.
   Verify correctness, regressions, relevant edge cases, and performance when applicable.

## Decision Standard

Before making a significant change, be able to answer:

* What problem are we actually solving?
* What is known?
* What is assumed?
* What mechanism causes the behavior?
* What evidence supports that explanation?
* What is the smallest correct solution?
* How will we verify it?

For simple or mechanical tasks, do not over-analyze.
Use reasoning depth proportional to uncertainty, complexity, and risk.

## 任务交付与执行规范

完成任务后，请提供：
1. 修改摘要：改了什么，为什么这样改。
2. 文件清单：涉及哪些关键文件。
3. 验证结果：编译、测试、静态检查结果。
4. 风险：性能、兼容性、潜在回归问题。
5. 待我决策：是否存在需要人工判断的事项。

对于无法验证的内容，请明确说明。不要把未执行的测试描述为已通过。不要擅自扩大任务范围。遇到非关键问题，先记录并继续可独立完成的工作。

## Shader 输入契约与边界判断

- Shader 默认信任约定好的输入，不为理论上的异常输入添加非必要边界判断或兜底。例如 UV 越界检查、零长度检查、负强度判断、NaN/Inf 检查等，优先在 CPU、资源生成/导入或编辑器侧处理，不在每个顶点或像素中重复校验。
- 输入侧负责建立并维护契约：需要限制范围、归一化、拒绝非法值或修复资源时，在上传或生成数据时完成。普通输入错误可通过明显的画面异常暴露；不能仅因可能出现异常画面，就自动给 Shader 增加防御性分支。
- 不以 max、clamp、saturate、epsilon 或无分支表达式替代非必要 if 来规避此规则；如果输入契约已保证条件，这些额外计算同样应省略。
- 区分输入合法性防御与算法功能：实现既定裁剪、遮罩、效果开关等语义所必需的条件，不属于应机械删除的防御检查。只有算法正确性、明确平台/API 约束，或输入侧确实无法保证且已被证据确认的风险，才保留最小范围的 Shader 保护，并说明必要性；优先追溯并修复输入来源。
- 修改和审查 Shader 时主动检查重复的防御性逻辑，避免通用安全封装和层层兜底。不得仅为通过理论边界测试而增加运行时判断。
- 性能结论仍需证据：结合编译结果、执行频率、分支一致性及 GPU 测量评估成本，不能仅凭源码中判断数量断言性能下降。本规则规定默认实现取舍，不等同于“所有分支都慢”或“所有非法 Shader 输入都不会影响稳定性”。

## SVN 操作

- 只有用户在当前任务中明确要求时，才可以执行该要求所涉及的 SVN 操作。此规则适用于命令行、客户端、脚本和通过其他工具代为调用。
- 所有 SVN 操作均适用，包括 `svn status`、`svn diff`、`svn info`、`svn log` 等只读查询，以及 `svn add`、`svn update`、`svn revert`、`svn commit` 等变更操作。项目文档中的流程和例行检查都不构成用户授权。

## Houdini 项目约定

- 自动化的目标运行时为 Windows 上的 Houdini 20.5.487。使用该安装中的 `hython.exe` 和原生节点验证 HOM 与 VEX 变更。
- 将生成的 HIP、JSON、PNG 和日志保存在 `artifacts/` 下。现有 HIP 只作为显式传入的输入，任何保存都使用新的输出路径。
- 仓库根目录下运行完整验证。

  ```powershell
  pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 run_smoke_test.py
  ```

- 详细约定见 [Python 编码规范](docs/python-style.md)、[VEX 编码规范](docs/vex-style.md)、[Houdini 20.5.487 API 使用规范](docs/houdini-20.5-api.md)和[自动化测试规范](docs/automation-testing.md)。

## 连续执行与恢复

- 按 [PROJECT_STATUS.md](PROJECT_STATUS.md) 的 Phase 0–9 连续执行。每阶段验证后保存代码、测试结果、HIP 检查点和需要的缓存，提交该阶段的 Rock 路径，随后继续下一阶段。
- 中断恢复依次读取本文件、[PROJECT_STATUS.md](PROJECT_STATUS.md)、[ARCHITECTURE.md](ARCHITECTURE.md) 和 [TEST_REPORT.md](TEST_REPORT.md)。`python -B tools/check_phase.py` 核对 Git、检查点和证据并指出应继续的阶段。已通过的测试在依赖发生变化或证据失效时才重跑。
- 把独立工作分配给对应 Agent，保持范围清晰，并由 Main 记录状态和集成。未解决的阻塞要记录原因、尝试和下一步，保留已通过的结果。
- 构图、布光和材质的艺术判断使用 `NEEDS_ARTIST_REVIEW` 单独记录。
- 程序化岩石的 R0–R9 状态记录在同一个 [PROJECT_STATUS.md](PROJECT_STATUS.md)。使用 `python -B tools/check_rock_delivery.py` 核对岩石证据和交付文件。[使用说明](docs/procedural-rock.md)
