# Houdini 环境报告

检测日期为 2026-12-09，目标环境为 Windows 上的 Houdini 20.5.487。

- 实际执行 `C:\Program Files\Side Effects Software\Houdini 20.5.487\bin\hython.exe`，HOM 返回 `20.5.487`、Python `3.11.7`、Commercial 许可及无界面状态。
- 原生 Box SOP 实际 cook 出 8 点、6 面，未报告节点警告。已核对 `createDigitalAsset`、几何读取和 ROP 渲染 API 存在。
- 目标运行时确认原生 Voronoi Fracture、Clip 2.0、VDB、UV Flatten 3.0、FBX、COP 和 Karma 节点类型。具体调用在各阶段验证。[探测输出](../output/reports/environment-20.5.487.json)
- 实际启动了三个工作代理，分别负责 Base、Fracture、Surface。父 `HoudiniProject` 仓库支持 `git worktree list`。当前重组保留在 `Rock` 工作区，代理使用独占的源码目录与独立测试输出。父仓库 Git 写入通过运行环境授权。
- 嵌套 PowerShell 重定向在当前沙箱遇到命名管道权限错误。直接调用 `tools/run_hython.ps1` 并由 Python 写入报告已实测成功。
