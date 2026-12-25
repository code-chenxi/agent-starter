# 修改响应状态码

清单：[阶段2 09-response-change-status-code](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/response-change-status-code/（MIT 许可）

## 本节目标

- 能写 upsert 双状态码
- 知道改码不影响 response_model
- 会用 responses 补声明

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **response.status_code 可改**：注入 Response 参数，逻辑分支里赋值
- **文档默认仍是装饰器值**：运行时改的码不自动进 OpenAPI，要用 responses 补声明（06节）
- **典型场景：upsert**：新建返回 201、更新已有返回 200，客户端据此提示
- **直接返回 Response 也能定码**：JSONResponse(..., status_code=...) 是另一条路，但绕过 response_model
- **改码别改语义**：成功别改成 4xx，错误仍应 raise HTTPException

</details>

## 最小示例

```python
@app.put('/items/{id}')
def upsert(id: int, response: Response):
    if id not in DB:
        response.status_code = 201
    DB[id] = ...
    return DB[id]
```

完整可运行示例：`examples/stage2/09_response_change_status_code.py`

## 项目对照（agent-starter）

对照 agent-starter：保存会话时新建 201/覆盖 200；工具调用结果已缓存时可回 200 并带头说明，别全用一个码糊弄前端。

## 一问一答（自测题）

**问**：注入 Response 改状态码还过 response_model 吗？

<details><summary>看答案</summary>
过，只改码不接管 body。
</details>

**问**：运行时改的码进文档吗？

<details><summary>看答案</summary>
不自动进，要 responses 声明。
</details>

**问**：错误情况该改码还是抛异常？

<details><summary>看答案</summary>
抛 HTTPException。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

状态码不必写死在装饰器：注入 Response 后按运行时结果改，如新建 201、已存在 200，同一接口两种结局。

- 改了运行时状态码却没补 responses 文档
- 用改码代替抛异常，错误响应格式不一致
