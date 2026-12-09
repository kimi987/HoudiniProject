# 资产参数

| 页签 | 参数与默认值 | 约定 |
| --- | --- | --- |
| Base Shape | Size X/Y/Z 4/2/5，Seed 1234，Shape Irregularity 0.12 | 尺寸 0.25–50 Houdini units，Z 向上，种子 0–65535 |
| Face Selection | PX、PY、PZ 勾选，NX、NY、NZ 关闭 | 与未选原始面接触的点保持固定。模块组合额外保护 X 接缝 |
| Primary Fracture | 16 个散点，Jitter 0.6 | 数量 4–32，散点扰动 0–1 |
| Secondary Fracture | Enable 开启，Local Sites 5 | 在一个选定父块中生成 3–12 个内点 |
| Erosion | Macro 0.16、Medium 0.045、Micro 0.008、Edge 0.18、Corner 0.25 | Houdini 单位，三个空间频率与独立边角权重 |
| Cracks | Width 0.08、Depth 0.10、Branch 0.65、Direction 0.26 | 宽度 0.005–0.25，深度 0–0.2，方向为弧度，分支 0–1 |
| Stratification | Layer Influence 0.12 | 控制岩层凹陷与颜色的有效权重 |
| Surface Detail | Fragment Separation 0.13 | 单体碎片水平移开，范围 0–0.8。组合模式保持接缝位置 |
| Resolution | Preview 8，Final 18 | 每边基础采样，修改后重新 cook |
| Output | Single Rock | 切换至 Modular Cliff 返回主模块和镜像同源配对 |
