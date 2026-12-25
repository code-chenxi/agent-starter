# 测试依赖覆盖 ⭐

清单：[阶段2 25-testing-dependencies](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/testing-dependencies/（MIT 许可）

## 本节目标

- 能用 app.dependency_overrides 覆盖依赖做测试
- 知道覆盖的 key 必须是原依赖函数对象
- 能写假依赖替代真实依赖并断言响应
- 知道测试后要清理覆盖恢复原依赖
