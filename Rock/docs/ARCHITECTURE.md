# 断裂悬崖架构

数据从 Z-up 的规则 Block 开始。初始 `rest`、六面分类和遮罩随几何进入主断裂。次断裂只处理选中的主碎块。表面阶段使用共享 `rest` 空间变形，保留正向三面侵蚀选择和原始面身份。材质和 UV 在最终几何接口生成。关闭开裂间距时，同一碎块界面的副本应保留同一坐标。

```text
Block → Primary → Secondary → Erosion → Crack / Strata → Normals / UV → Single Rock
                                                               └──────→ Modular / Assembly
Both outputs → Houdini SOP HDA → previews / FBX / validation report / release
```

Main 拥有公共坐标和属性契约、集成、发布和检查点。Base、Fracture、Surface 分开实现和实际 cook。Main 同时承担 HDA、模块和导出集成。QA 和独立审查在模块接口可用后执行。[公共契约](DATA_CONTRACT.md) · [阶段与代理状态](../PROJECT_STATUS.md)
