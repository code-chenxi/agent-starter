# 配置与环境变量 ⭐

清单：[阶段2 27-settings](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/settings/（MIT 许可）

## 本节目标

- 能写 Settings + get_settings + Depends 全套
- 能说清 .env/.env.example/真实环境变量的优先级与提交规则
- 能列出本项目接真模型时的配置清单与密钥卫生动作

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 官方方案：`pydantic-settings` 的 `BaseSettings`，字段自动从同名环境变量读，类型自动转换校验。
- **本机未装 pydantic-settings**，示例用 BaseModel + 手动读 `AGENT_` 前缀环境变量模拟，校验逻辑一致；装好后换基类即可。
- 配置对象用 `@lru_cache` 的 `get_settings()` 做依赖注入，全进程只读一次；测试可覆盖依赖或清缓存换配置。
- **密钥字段加 `repr=False` / 用 SecretStr**，防日志和报错把 key 打出来；接口只报「有没有 key」永不回显。
- `.env` 文件只放本地，**绝不提交仓库**；仓库只放 `.env.example` 占位说明。
- 环境变量全是字符串，数字/布尔靠模型转换；转换失败启动即报错，这是好事。

</details>

## 最小示例

```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="AGENT_")
    api_key: str = ""
    model_name: str = "mock"
```

## 项目对照（agent-starter）

第 2 周接真模型需要 base_url、api_key、model、timeout——全部进 Settings，本地 `.env` 放真 key，代码只读环境。mock/真模式切换也靠配置项（如 model=mock），不在代码里写 if 分支散落各处。示例已演示 AGENT_MODEL_NAME 覆盖默认值、非法 timeout 被拦、repr 不露 key。

## 一问一答（自测题）

**问**：为什么配置错要在启动时爆而不是请求时？
2. get_settings 为什么加 lru_cache？
3. .env 和 .env.example 分别放什么、提交哪个？

<details><summary>看答案</summary>
1. 启动失败立刻可见、可回滚；带病运行会在用户请求时才以 500 形式暴露。
2. 配置全进程一份、只读一次环境，避免每请求重读且保证一致性。
3. .env 放真值只留本地不提交；.env.example 放占位与说明，提交仓库。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**配置从环境变量读、用模型校验、密钥不进代码不进日志；配置错了启动就爆，别带病运行。**

- 改了环境变量不生效：lru_cache 缓存了旧配置，重启进程或清缓存。
- 把 key 写进代码默认值或提交 .env，等于公开密钥，必须轮换。
