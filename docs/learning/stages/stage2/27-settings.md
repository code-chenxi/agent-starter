# 配置与环境变量 ⭐

清单：[阶段2 27-settings](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/settings/（MIT 许可）

## 本节目标

- 能用 pydantic-settings 的 BaseSettings 读环境变量
- 能写 Settings 加 get_settings 加 Depends 全套
- 知道用 lru_cache 缓存 get_settings 避免重复读配置
- 能用 .env 文件提供配置
- 能在测试里覆盖 get_settings 换测试配置
