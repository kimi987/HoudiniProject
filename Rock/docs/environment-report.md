# Houdini 20.5.487 环境检测报告

检测日期为 2026-12-08。Houdini、hython 和 HOM 检查通过。

| 检查 | 实测结果 |
| --- | --- |
| Windows 安装目录 | `C:\Program Files\Side Effects Software\Houdini 20.5.487`，注册表显示版本 `20.5.487` |
| Python 启动器 | `C:\Program Files\Side Effects Software\Houdini 20.5.487\bin\hython.exe`，通过绝对路径启动，当前 `PATH` 未解析到 `hython.exe` |
| Python | `3.11.7`，Windows x64 |
| HOM | `import hou` 成功，`hou.applicationVersion()` 返回 `(20, 5, 487)`，`hou.isUIAvailable()` 为 `False` |
| 许可 | 客户端返回 `Commercial`，`HoudiniServer` 和 `HoudiniLicenseServer` 服务均在运行 |
| SOP cook | `/obj/environment_probe/grid` 成功 cook，有 4 个点、1 个面，无错误或警告 |
| 执行结果 | 退出码 `0`，stdout 记录通过，stderr 为空 |

首次读取 `hconfig` 帮助时，默认用户目录的帮助缓存写入被工作区沙箱拒绝。正式检测将 Houdini 首选项指向工作区，并在子进程环境中关闭包处理和 `houdini.env` 加载。检测只创建内存中的 SOP，没有打开或保存 HIP。

原始报告、退出码和日志见 [Phase 1 证据](../checkpoints/evidence/phase-01.json)。
