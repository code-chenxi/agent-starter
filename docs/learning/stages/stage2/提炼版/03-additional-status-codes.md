# 额外状态码（清单 阶段2 03-additional-status-codes）

> 官方：https://fastapi.tiangolo.com/advanced/additional-status-codes/

## 一句话

默认 200 不是唯一答案：创建 201、无内容 204、已接受 202，用 status_code 参数声明，用 Response 返回无体响应。

## 核心要点

- **status_code 写在装饰器**：@app.post(..., status_code=201) 同时进文档，客户端一看便知
- **204 不能带响应体**：删除成功返回 Response(status_code=204)，带 body 会被客户端/代理嫌弃
- **202 表示已受理未完成**：异步任务入队返回 202+任务 id，轮询或回调拿结果
- **状态码是契约不是装饰**：前端按状态码分支，乱用 200 包错误会让所有调用方写特判
- **from fastapi import status**：用 status.HTTP_201_CREATED 常量比裸数字可读、好搜索

## 项目对照

对照 agent-starter：新建会话 201、删除会话 204、提交长任务（如批量评估）202 返回 job_id；聊天成功才是 200。

## 最小示例

```python
from fastapi import status
@app.post('/sessions', status_code=status.HTTP_201_CREATED)
def create(): return {'id': 1}
```

完整可运行示例：`examples/stage2/03_additional_status_codes.py`

## 易错提醒

- 删除接口返回 200+{'ok':true}，与团队约定不一致
- 204 还塞 JSON body

## 自测题

1. 创建成功用哪个码？
   <details><summary>答案</summary>201 Created。</details>
2. 202 和 200 区别？
   <details><summary>答案</summary>202 已受理未完成，200 已完成。</details>
3. 204 能带 JSON 吗？
   <details><summary>答案</summary>不能，无响应体。</details>
