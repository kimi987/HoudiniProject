# Python 编码规范

- 目标解释器为 Houdini 20.5.487 自带的 Python 3.11.7。使用该解释器自带的标准库、`hou` 和已验证的随附模块。用 `tools/Invoke-Hython.ps1` 建立本项目的进程环境。
- 命令行入口用 `argparse`、`main()` 和 `if __name__ == "__main__"`。参数用 `pathlib.Path` 表示路径，函数使用清晰的名称及类型注解。保持导入可复用，避免导入时创建节点或读写 HIP。
- 用 `houdini_common.py` 统一版本检查、加载、cook 和文件发布。使用 `inspect_geometry.geometry_report()` 生成同一份统计结构，终端检查和 JSON 导出使用相同数据。
- 新输出写入同卷暂存路径，成功后用 Windows 的排他重命名发布。CLI 遇到已有输出会失败。用于 VEX 和 JSON 的文本为 UTF-8，VEX 读取接受 UTF-8 BOM。
- 正常 CLI 结果写 stdout。诊断写 stderr 并保留异常链。命令行参数解析失败返回 `2`，运行异常返回 `1`。子进程退出码由启动器原样传回。故障定位需要保留完整 traceback 与节点诊断。
