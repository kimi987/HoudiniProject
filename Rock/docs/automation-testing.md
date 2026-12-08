# 自动化测试规范

## 启动与环境探测

从工作区根目录用 PowerShell 7 执行。启动器默认找 `Program Files` 下的 Houdini 20.5.487，可在当前会话用 `HOUDINI_HYTHON_EXE` 指定同一版本的其他安装路径。它在每次启动时将首选项隔离到 `artifacts/houdini-preferences/`，关闭 Houdini 包处理和 `houdini.env`。这些设置只传给子进程。[SideFX 环境变量参考](https://www.sidefx.com/docs/houdini/ref/env.html)

```powershell
$probeDirectory = Join-Path 'artifacts' ('environment-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $probeDirectory | Out-Null
pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 check_environment.py --report "$probeDirectory\environment.json" 1> "$probeDirectory\stdout.log" 2> "$probeDirectory\stderr.log"
$LASTEXITCODE
```

## 完整测试

```powershell
pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 run_smoke_test.py
```

默认输出到 `artifacts/smoke/run-*/`。可传入 `--output-root` 指定输出目录，每次执行会创建新的子目录。控制台会打印 `result.json` 的完整路径。

| 产物 | 内容 |
| --- | --- |
| `terrain.hip` | Grid → 高度 Wrangle → Normal → 颜色 Wrangle → OUT |
| `geometry.json` | `/obj/terrain/OUT` 的计数、包围盒、属性和诊断 |
| `preview.png` | 640×480 的 Karma CPU 预览 |
| `result.json` | 各步骤的命令、退出码、耗时、日志文件名、校验结果和 HIP SHA-256 |
| `*.stdout.log`、`*.stderr.log` | 每个 `hython` 子进程的完整原始输出 |

通过标准包括 441 个点、400 个四边形、1600 个顶点、包围盒 `[-1,0,-1]` 到 `[1,0.25,1]`，以及逐点验证高度、向上的单位法线和颜色。重新打开后的报告要与创建时一致，HIP 内容哈希要保持一致。预览需可解码、尺寸正确且中心存在可见几何。无效 VEX 必须返回 `1`、输出节点路径和语法错误，并保持无 HIP 产物。整体通过时返回 `0`，意外退出或断言失败时返回 `1`。

## 单独运行工具

以下命令依次执行，全部使用新的 `$out` 目录。各工具也接受自己的 `--help`。

```powershell
$out = Join-Path 'artifacts' ('manual-' + [guid]::NewGuid().ToString('N'))
pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 create_test_hip.py --output "$out\terrain.hip"
pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 create_sop_network.py --rows 5 --cols 7 --output "$out\network.hip"
pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 execute_vex.py --vex .\vex\height.vex --output-hip "$out\vex.hip"
pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 inspect_geometry.py --hip "$out\terrain.hip" --node /obj/terrain/OUT
pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 export_geometry_report.py --hip "$out\terrain.hip" --node /obj/terrain/OUT --output "$out\geometry.json"
pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 render_preview.py --hip "$out\terrain.hip" --node /obj/terrain/OUT --output "$out\preview.png"
```

维护时先在目标版本探测环境，再验证受影响的工具入口，最后运行完整测试。失败时从 `result.json` 找到命令和对应日志。无法运行的渲染器或部署环境在测试记录中单独标明。

## 阶段验收和恢复

在 Rock 根目录运行 `python -B tools/check_phase.py` 查找最早待恢复的阶段。指定阶段号可验证对应的保存证据，例如 `python -B tools/check_phase.py 7`。这个入口读取回归产物和 Git 提交，每次调用都可复核已保存的证据。

| 需要重新验证的范围 | 命令 |
| --- | --- |
| 从既有提交恢复检查点 | `pwsh -NoProfile -File .\tools\Test-CheckpointRestore.ps1 -Commit <提交哈希>` |
| Grid 与 Wrangle CLI | `pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 check_cli_geometry.py` |
| 空 SOP、路径和输入保护 | `pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 check_cli_io.py` |
| 失败重试和并发发布 | `pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 check_retry_and_publish.py` |
| 缓存 PNG 技术指标 | `pwsh -NoProfile -File .\tools\Invoke-Hython.ps1 check_preview_delivery.py` |

阶段证据与检查点路径见 [项目状态](../PROJECT_STATUS.md)，验收结果见 [测试报告](../TEST_REPORT.md)。
