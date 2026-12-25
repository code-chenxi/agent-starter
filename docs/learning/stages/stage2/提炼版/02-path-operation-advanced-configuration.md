# 路径操作高级配置

清单：[阶段2 02-path-operation-advanced-configuration](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/path-operation-advanced-configuration/（MIT 许可）

## 本节目标

- 能给对外接口固定 operation_id
- 知道藏文档≠鉴权
- 能说 deprecated 的正确下线节奏

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **operation_id 要稳定唯一**：客户端代码生成靠它命名方法，改名等于破坏兼容；不写则自动生成但可能撞名
- **deprecated 只标记不下线**：文档里划线提示，接口照常可用；真下线要靠版本与公告
- **include_in_schema=False 藏接口**：健康检查、内部回调不进 OpenAPI，但路由依然存在、依然能被访问
- **summary/description 分工**：summary 一行进列表，description 支持 Markdown 进详情页
- **tags 决定文档分组**：同 tag 归一组，顺序按首次出现；APIRouter 上可统一打
- **openapi_extra 是逃生舱**：标准参数表达不了的 OpenAPI 字段往里塞，慎用以免与框架生成冲突

</details>

## 最小示例

```python
@app.post('/chat', operation_id='chat')
def chat(): ...
```

完整可运行示例：`examples/stage2/02_path_operation_advanced_configuration.py`

## 项目对照（agent-starter）

对照 agent-starter：/healthz 用 include_in_schema=False 藏起来；/chat 给固定 operation_id='chat'，将来生成前端客户端时方法名不乱跳；旧版接口标 deprecated 而不是直接删。

## 一问一答（自测题）

**问**：operation_id 影响什么？

<details><summary>看答案</summary>
OpenAPI 契约与生成客户端的方法名。
</details>

**问**：include_in_schema=False 后接口还能调吗？

<details><summary>看答案</summary>
能，只是不出现在文档里。
</details>

**问**：deprecated 接口还能用吗？

<details><summary>看答案</summary>
能，只是文档标记过时。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

装饰器参数里藏着文档与契约的控制钮：operation_id、deprecated、include_in_schema、openapi_extra，不改逻辑只改契约。

- 以为 include_in_schema=False 就访问不了
- operation_id 随手改名，生成客户端全线报错
