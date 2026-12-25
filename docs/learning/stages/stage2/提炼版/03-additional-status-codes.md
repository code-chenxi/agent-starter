# 额外状态码

清单：[阶段2 03-additional-status-codes](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/additional-status-codes/（MIT 许可）

## 本节目标

- 能为增删异步三场景选对状态码
- 知道 204 不能带 body
- 会用 status 常量

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **status_code 写在装饰器**：@app.post(..., status_code=201) 同时进文档，客户端一看便知
- **204 不能带响应体**：删除成功返回 Response(status_code=204)，带 body 会被客户端/代理嫌弃
- **202 表示已受理未完成**：异步任务入队返回 202+任务 id，轮询或回调拿结果
- **状态码是契约不是装饰**：前端按状态码分支，乱用 200 包错误会让所有调用方写特判
- **from fastapi import status**：用 status.HTTP_201_CREATED 常量比裸数字可读、好搜索

</details>

## 最小示例

```python
from fastapi import status
@app.post('/sessions', status_code=status.HTTP_201_CREATED)
def create(): return {'id': 1}
```

完整可运行示例：`examples/stage2/03_additional_status_codes.py`

## 项目对照（agent-starter）

对照 agent-starter：新建会话 201、删除会话 204、提交长任务（如批量评估）202 返回 job_id；聊天成功才是 200。

## 一问一答（自测题）

**问**：创建成功用哪个码？

<details><summary>看答案</summary>
201 Created。
</details>

**问**：202 和 200 区别？

<details><summary>看答案</summary>
202 已受理未完成，200 已完成。
</details>

**问**：204 能带 JSON 吗？

<details><summary>看答案</summary>
不能，无响应体。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

默认 200 不是唯一答案：创建 201、无内容 204、已接受 202，用 status_code 参数声明，用 Response 返回无体响应。

- 删除接口返回 200+{'ok':true}，与团队约定不一致
- 204 还塞 JSON body
