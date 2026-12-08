# Houdini 20.5.487 API 使用规范

以目标安装的 `hou.applicationVersion() == (20, 5, 487)` 为验收条件。节点类型、参数内部名和菜单 token 用目标 `hython` 的 `node.type()`、`node.parms()`、`node.parmTuples()` 和 `parm.menuItems()` 核对。SideFX 在线参考会更新，运行时检查结果以 20.5.487 为准。[HOM 版本接口](https://www.sidefx.com/docs/houdini/hom/hou/applicationVersion.html)

| 操作 | 本项目验证的接口与参数 |
| --- | --- |
| 建网 | `/obj` 下用 `createNode("geo", run_init_scripts=False)` 建容器。SOP 节点用 `createNode(..., exact_type_name=True)` 和 `setInput(0, source)` |
| Grid | `grid` 的 `type=poly`、`orient=zx`、`size=(2, 2)`、`rows`、`cols` |
| VEX | `attribwrangle` 的 `class` 菜单和 `snippet` 源码。已验证的菜单含 `point`、`vertex`、`primitive`、`detail` |
| 法线 | `normal` 的 `type=typepoint`。末端 Null 设置显示和渲染标志 |
| Cook 与检查 | `hou.SopNode.cook(force=True)`，读取 `errors()`、`warnings()` 和 `geometry()`。用 Geometry 的计数 intrinsic、`boundingBox()` 以及点、顶点、面和 detail 属性接口生成统计 |
| HIP I/O | `hou.hipFile.load(..., suppress_save_prompt=True)` 打开输入。新输出用 `hou.hipFile.save(..., save_to_recent_files=False)` 和显式路径 |
| 预览 | 用 `geometry.freeze()` 持有 SOP 本地几何，清空内存场景后把副本交给 Stash。以正交相机、固定布光和 Karma CPU ROP 生成 PNG。Karma 参数 `override_camerares`、`resolutionx` 和 `resolutiony` 决定输出尺寸 |

SOP 几何引用与节点的 cook 生命周期关联。跨场景清理时用 `freeze()` 固定副本，场景清理后重新获取当前节点。输入 HIP 的对象变换与灯光不用于本项目的 SOP 本地预览。项目验证覆盖多边形测试场景，其他几何类型按项目实际素材验证。[HOM SOP 接口](https://www.sidefx.com/docs/houdini/hom/hou/SopNode.html) · [HOM Geometry 接口](https://www.sidefx.com/docs/houdini/hom/hou/Geometry.html)

Karma CPU 使用目标安装随附的 ROP 和 `husk`，需要该机器能够取得对应的渲染许可。当前机器已用 Karma CPU 实测成功。Mantra 曾返回不可用的渲染许可诊断，因此默认预览选用 Karma CPU。[SideFX 许可说明](https://www.sidefx.com/faq/question/which-license-strings-are-required-for-each-houdini-product/)
