# 额外状态码（清单 阶段2 03-additional-status-codes）

> 官方：https://fastapi.tiangolo.com/advanced/additional-status-codes/
> 提炼版：`docs/learning/stages/stage2/提炼版/03-additional-status-codes.md`，示例：`examples/stage2/03_additional_status_codes.py`

## 这节解决什么问题

默认 200 不是唯一答案：创建 201、无内容 204、已接受 202，用 status_code 参数声明，用 Response 返回无体响应。

对照 agent-starter：新建会话 201、删除会话 204、提交长任务（如批量评估）202 返回 job_id；聊天成功才是 200。

## 核心要点展开

- **status_code 写在装饰器**：@app.post(..., status_code=201) 同时进文档，客户端一看便知。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **204 不能带响应体**：删除成功返回 Response(status_code=204)，带 body 会被客户端/代理嫌弃。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **202 表示已受理未完成**：异步任务入队返回 202+任务 id，轮询或回调拿结果。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **状态码是契约不是装饰**：前端按状态码分支，乱用 200 包错误会让所有调用方写特判。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **from fastapi import status**：用 status.HTTP_201_CREATED 常量比裸数字可读、好搜索。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. 201 与 Location

创建资源返回 201，最好带 Location 头指向新资源地址，REST 客户端可直接跳转。

```python
from fastapi import status
@app.post('/sessions', status_code=status.HTTP_201_CREATED)
def create(): return {'id': 1}
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. 204 的正确姿势

204 语义是成功但无内容。函数 return None 时框架默认还是 200，要显式返回 Response(status_code=204) 或装饰器声明加空返回。

```python
from fastapi import Response
@app.delete('/sessions/{sid}', status_code=204)
def delete(sid: int): return Response(status_code=204)
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. 202 与异步任务

耗时活别让 HTTP 连接干等：入队后 202 返回任务 id，另开 GET /jobs/{id} 查状态。这和后台任务、队列是配套设计。

```python
@app.post('/jobs', status_code=202)
def submit(): return {'job_id': 'j1', 'state': 'queued'}
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **删除接口返回 200+{'ok':true}，与团队约定不一致**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **204 还塞 JSON body**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **错误也用 200，靠 body 里 code 区分（除非团队统一约定）**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **装饰器写 201 函数里又返回 Response 改 200，文档与实际不符**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter：新建会话 201、删除会话 204、提交长任务（如批量评估）202 返回 job_id；聊天成功才是 200。

动手顺序：先跑通示例，再把同样的写法搬到 agent-starter 的一个真实接口上，跑现有测试确认不回归，最后在清单打勾。

## 与前后节的关系

本节不是孤立技巧：往前它复用阶段1的路径操作、依赖注入与响应模型，往后它会被安全、中间件、子应用与代理部署反复用到。学的时候把接口分层想清楚——装饰器管契约、依赖管前置、函数管业务、响应管输出——后面每一节都是在某一层上做文章。

如果本节与项目当前进度暂时无关，先理解概念与坑，示例跑通即可；等真正用到时回看详细版对应小节，不要提前把复杂写法塞进主干代码。

## 验收标准

1. 不看示例，能口头讲清本节解决的问题与不用它的代价。
2. 示例独立跑通，且能解释每条断言在验证什么。
3. 能指出本节写法搬进 agent-starter 时改哪个接口、影响哪些现有测试。
4. 常见坑至少能复述两条，并知道各自的排查入口。

## 本章自检

- [ ] 能为增删异步三场景选对状态码
- [ ] 知道 204 不能带 body
- [ ] 会用 status 常量
- [ ] 示例 `examples/stage2/03_additional_status_codes.py` 能独立跑通并看懂每条断言
