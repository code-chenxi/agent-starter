# 修改响应状态码（清单 阶段2 09-response-change-status-code）

> 官方：https://fastapi.tiangolo.com/advanced/response-change-status-code/
> 提炼版：`docs/learning/stages/stage2/提炼版/09-response-change-status-code.md`，示例：`examples/stage2/09_response_change_status_code.py`

## 这节解决什么问题

状态码不必写死在装饰器：注入 Response 后按运行时结果改，如新建 201、已存在 200，同一接口两种结局。

对照 agent-starter：保存会话时新建 201/覆盖 200；工具调用结果已缓存时可回 200 并带头说明，别全用一个码糊弄前端。

## 核心要点展开

- **response.status_code 可改**：注入 Response 参数，逻辑分支里赋值。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **文档默认仍是装饰器值**：运行时改的码不自动进 OpenAPI，要用 responses 补声明（06节）。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **典型场景：upsert**：新建返回 201、更新已有返回 200，客户端据此提示。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **直接返回 Response 也能定码**：JSONResponse(..., status_code=...) 是另一条路，但绕过 response_model。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **改码别改语义**：成功别改成 4xx，错误仍应 raise HTTPException。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. upsert 双结局

先查存在性：不存在则创建并把 status_code 改 201，存在则更新保持 200。返回值仍走 response_model，这是注入 Response 的好处。

```python
@app.put('/items/{id}')
def upsert(id: int, response: Response):
    if id not in DB:
        response.status_code = 201
    DB[id] = ...
    return DB[id]
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. 与直接返回的区别

注入 Response 改码：body 仍经 response_model 过滤。直接 return JSONResponse：全接管。只想改码时用前者。

```python
# 只改码: response.status_code = 201; return data
# 全接管: return JSONResponse(data, status_code=201)
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. 补文档声明

responses={201: {...}} 把第二种结局写进契约，否则前端只知道 200。

```python
@app.put('/items/{id}', responses={201: {'description': '新建'}})
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **改了运行时状态码却没补 responses 文档**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **用改码代替抛异常，错误响应格式不一致**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **装饰器写 201 又在分支改回 200，文档默认误导**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter：保存会话时新建 201/覆盖 200；工具调用结果已缓存时可回 200 并带头说明，别全用一个码糊弄前端。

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

- [ ] 能写 upsert 双状态码
- [ ] 知道改码不影响 response_model
- [ ] 会用 responses 补声明
- [ ] 示例 `examples/stage2/09_response_change_status_code.py` 能独立跑通并看懂每条断言
