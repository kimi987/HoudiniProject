# 断裂悬崖架构

数据从 Z-up 的规则 Block 开始。初始 `rest`、六面分类和遮罩随几何进入主断裂。次断裂只处理选中的主碎块。表面阶段使用共享 `rest` 空间变形，保留正向三面侵蚀选择和原始面身份。材质和 UV 在最终几何接口生成。关闭开裂间距时，同一碎块界面的副本应保留同一坐标。

```text
Block → Primary → Secondary → Erosion → Crack / Strata → Normals / UV → Single Rock
                                                               └──────→ Modular / Assembly
Both outputs → Houdini SOP HDA → previews / FBX / validation report / release
```

Main 拥有公共坐标和属性契约、HDA 集成、发布和检查点。三个实际工作代理并行开发 Base、Fracture、Surface，并随后分别承担 FBX/Unity、模块/独立审查、COP 等职责。模块源码分属各代理，发布二进制由 Main 单进程写入。QA 在隔离输出中复跑并核对发行哈希。[公共契约](DATA_CONTRACT.md) · [阶段与代理状态](../PROJECT_STATUS.md)
