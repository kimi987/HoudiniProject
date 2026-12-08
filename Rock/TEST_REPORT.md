# Houdini 自动验收报告

阶段状态和验收条件见 [PROJECT_STATUS.md](PROJECT_STATUS.md)。已有测试按原始退出码和产物采纳，恢复或回归只执行新增的检查以及受变更影响的验证。

验证环境为 Windows、Houdini 20.5.487、Python 3.11.7。期望失败的命令按记录中的预期退出码判定。

## 检查点与缓存

`checkpoints/terrain.hip` 是前序完整自动化测试保存的 HIP。`checkpoints/geometry.json` 和 `checkpoints/preview.png` 保存报告与渲染缓存。阶段证据保存在 `checkpoints/evidence/`，原始运行日志在 `artifacts/`。首次基线审计进行中。

## 视觉审查

`NEEDS_ARTIST_REVIEW`。构图、布光和美术呈现需要单独人工判断，自动检查以几何契约和 PNG 像素证据为准。
