# yield 依赖（清单 阶段1 33-dependencies-dependencies-with-yield）⭐

提炼版。详细版见 `../详细版/33-dependencies-dependencies-with-yield.md`。配套代码：`examples/stage1/33_dependencies_dependencies_with_yield.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-dependencies-with-yield/

## 一句话

**yield 依赖把「获取资源 → 注入接口 → 释放资源」写成一个函数：yield 前获取、yield 值注入、yield 后在响应发出后释放**，异常时也保证释放。

## 要点

- 结构：`db = get_conn(); try: yield db; finally: db.close()`，与 `with` 上下文管理器同一思想。
- 时机：yield 前在接口执行前跑，yield 后在**响应发出之后**跑，接口里拿到的资源在整个处理期间有效。
- **finally 保证释放**：接口正常返回、抛 HTTPException、抛未预料异常，释放代码都执行，连接不会泄漏。
- 事务型依赖：`try: yield; except: rollback; else: commit; finally: close`，成功提交、失败回滚一处写清。
- 只能 yield 一次：依赖函数里出现第二个 yield 是错误，框架按上下文管理器协议处理。
- 异步版用 `async def` + yield，获取/释放里可 await，如异步数据库会话。
- 子依赖链中每层可各自 yield，释放顺序与获取相反（内层先释放），像栈一样。
- 释放阶段抛错要小心：响应已发出，此时异常只能记录日志，改不了已返回的结果。
- 类比 Spring：像 `@Transactional` 的环绕通知，或请求作用域 Bean 的销毁回调。

## 最小代码

```python
def get_db():
    db = FakeDB()
    try:
        yield db
    finally:
        db.close()

@app.get("/items/{name}")
def get_item(name: str, db: Annotated[FakeDB, Depends(get_db)]):
    return db.query(name)

def get_tx():
    try:
        yield {"tx": True}
    except Exception:
        rollback(); raise
    else:
        commit()
    finally:
        close()
```

## 项目对照（agent-starter）

- 将来数据库会话、模型客户端连接、文件句柄都用 yield 依赖管理，一请求一获取一释放。
- Agent 执行的事务边界：工具写操作成功才提交会话记录，失败回滚，避免半截状态。
- 示例用事件列表验证顺序：opened → handler → closed，异常路径同样 closed，可搬进项目测试。
- 与 41 节 SQL 数据库衔接：那里的 `get_db` 正是本节形态，先学机制再接真库。

## 自测题

1. yield 后的代码在什么时候执行？
2. 接口抛异常时资源还释放吗，靠什么保证？
3. 事务依赖成功与失败分别走哪条分支？

<details><summary>答案</summary>

1. 响应发出之后，接口处理完成才执行释放。
2. 释放，靠 try/finally 包住 yield。
3. 成功走 else 提交，异常走 except 回滚，finally 都关连接。

</details>

## 延伸

官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-dependencies-with-yield/，下一节 34 安全总览。
