# KTT Procedural Fractured Cliff — Codex Project Pack

## 使用方法
1. 将整个文件夹放入 Codex 可访问的本地工作区。
2. 确认 Houdini 20.5.487 已安装。
3. 打开 Codex 项目，并确保工作区根目录为本目录。
4. 将 `prompts/MASTER_PROMPT.md` 的完整内容交给 Codex。
5. 要求 Codex 先检查环境、Agent 能力和现有文件，再开始执行。
6. 让 Codex 按 `PROJECT_STATUS.md` 持续推进；会话中断后从状态文件恢复。

## 文件说明
- `prompts/MASTER_PROMPT.md`：完整长任务提示词。
- `AGENTS.md`：项目级开发约束和 Agent 文件所有权。
- `docs/DATA_CONTRACT.md`：模块间共享属性契约。
- `PROJECT_STATUS.md`：Phase 和 Agent 进度状态。
- `CHANGELOG.md`：集成与版本变更记录。

## 重要说明
该项目包是执行规范，不是已完成的 Houdini 工具。HDA、HIP、VEX 和 Python 源码需要由 Codex 在实际 Houdini 20.5 环境中开发和测试。
Codex 能否启动真实 Subagents、并行工作及运行长任务，取决于当前版本、配置和可用额度。若不支持，必须如实使用隔离任务方式并记录限制。
