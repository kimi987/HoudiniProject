# SOP 节点与输出

在发行 HIP 中选择 `/obj/cliff/asset`。资产类型为 `KTT_Procedural_Fractured_Cliff`，没有外部 SOP 输入。以下输出由内嵌 VEX 和原生节点计算。

| 节点 | 用途 |
| --- | --- |
| `OUT_BASE` | Z-up 等距采样 Block，记录六面、边、角和 `rest` |
| `primary_voronoi` | 非均匀内部散点驱动的主断裂 |
| `secondary_voronoi` | 对选中的父块进行局部切分 |
| `directional_weathering` | 在原始面选择上计算风化、边缘和角点损伤 |
| `crack_relief_and_beds` | 计算宽度变化的分支裂缝、岩层和颜色 |
| `OUT_SINGLE_ROCK` | 独立闭合碎片、UV、顶点法线和可控水平开裂 |
| `OUT_MODULE_MAIN` 到 `OUT_MODULE_FILLER` | 六类模块单体，以各自的具名 Null 发布 |
| `OUT_MODULAR_CLIFF` | 两个镜像 Main 模块组成的默认悬崖 |
| `OUT` | 根据 Output 页选择单体或组合 |

`tools/export_assets.py` 在资产外的临时分支生成用于 FBX 和烘焙的三角网格和 UV。发行业务路径及验证入口列于项目首页。[README](../README.md)
