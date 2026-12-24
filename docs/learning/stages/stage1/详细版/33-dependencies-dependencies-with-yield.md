# yield 依赖⭐

清单：[阶段1 33-dependencies-dependencies-with-yield](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-dependencies-with-yield/

## 本节目标

- 会用 yield 依赖管理连接、会话、文件等需释放的资源。
- 理解获取/注入/释放的时机与异常路径保证。
- 会写事务型依赖（成功提交、失败回滚）。

## 核心要点速览

- 结构：`db = get_conn(); try: yield db; finally: db.close()`，与 `with` 上下文管理器同一思想。
- 时机：yield 前在接口执行前跑，yield 后在**响应发出之后**跑，接口里拿到的资源在整个处理期间有效。
- **finally 保证释放**：接口正常返回、抛 HTTPException、抛未预料异常，释放代码都执行，连接不会泄漏。
- 事务型依赖：`try: yield; except: rollback; else: commit; finally: close`，成功提交、失败回滚一处写清。
- 只能 yield 一次：依赖函数里出现第二个 yield 是错误，框架按上下文管理器协议处理。
- 异步版用 `async def` + yield，获取/释放里可 await，如异步数据库会话。
- 子依赖链中每层可各自 yield，释放顺序与获取相反（内层先释放），像栈一样。
- 释放阶段抛错要小心：响应已发出，此时异常只能记录日志，改不了已返回的结果。
- 类比 Spring：像 `@Transactional` 的环绕通知，或请求作用域 Bean 的销毁回调。

## 1. 问题：资源谁来关

普通依赖只能「给」不能「收」：`get_db` 返回连接，接口用完谁负责关？写在每个接口末尾必然漏，抛异常时更漏。
yield 依赖把生命周期写进一个函数，框架负责在正确时机推进它：

```python
def get_db():
    db = FakeDB()
    events.append("db opened")
    try:
        yield db
    finally:
        db.close()
        events.append("db closed")

@app.get("/items/{name}")
def get_item(name: str, db: Annotated[FakeDB, Depends(get_db)]):
    return db.query(name)
```

这与 `with` 上下文管理器是同一思想（阶段0 0.6）：进入时获取、退出时释放，FastAPI 把它接进了依赖系统。类比 Spring，像 `@Transactional` 环绕通知或请求作用域 Bean 的销毁回调。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
async def get_db():<br>
&nbsp;&nbsp;&nbsp;&nbsp;db = DBSession()<br>
&nbsp;&nbsp;&nbsp;&nbsp;try:<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">yield db</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">finally:</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;db.close()<br>
<br>
@app.get(&quot;/items/&quot;)<br>
def read_items(db: Annotated[Session, <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Depends(get_db)</span>]): ...
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">yield</b>：官方：yield 前是准备、yield 的值注入接口、yield 后是清理</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">finally 清理</b>：响应发完后执行关闭，异常时也执行，约等于 Spring 的资源释放</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">Depends</b>：用法和普通依赖一样，框架管生命周期</span></div>
</div>
</div>

**问**：yield 后的代码在什么时候执行？

<details><summary>看答案</summary>
响应发出之后，接口处理完成才执行释放。
</details>

## 2. 时机与顺序

示例用事件列表把顺序钉死并断言：

- 正常路径：`db opened → handler running → db closed`。yield 前在接口前执行，yield 值注入接口，**yield 后在响应发出后执行**。
- 异常路径：接口抛 500，事件仍是 `opened → handler boom → closed`。靠 `try/finally` 包住 yield，任何退出方式都释放。
- 子依赖链中多层 yield 时，释放顺序与获取相反（后获取的先释放），像栈的进出，不必手动编排。
- 只能 yield 一次：第二次 yield 违反上下文管理器协议，框架会报错；要给多个资源就拆多个依赖或 yield 一个组合对象。

**问**：接口抛异常时资源还释放吗，靠什么保证？

<details><summary>看答案</summary>
释放，靠 try/finally 包住 yield。
</details>

## 3. 事务型依赖

```python
def get_tx():
    events.append("tx begin")
    try:
        yield {"tx": True}
    except Exception:
        events.append("tx rollback")
        raise
    else:
        events.append("tx commit")
    finally:
        events.append("tx end")
```

- 接口正常完成走 `else` 提交；抛异常走 `except` 回滚并重新抛出（不吞错误）；`finally` 关连接。
- 示例分别断言了成功事件 `begin → commit → end` 与失败含 `rollback`。
- 注意 HTTPException 也算异常：业务校验失败抛 422 会触发回滚，这通常正是想要的——没成功就不落库。
- 释放/提交阶段本身抛错时响应可能已发出，只能记录日志告警，改不了结果；提交逻辑要尽量可靠，关键写入考虑在接口内显式提交。

**问**：事务依赖成功与失败分别走哪条分支？

<details><summary>看答案</summary>
成功走 else 提交，异常走 except 回滚，finally 都关连接。
</details>

## 4. 异步与上下文管理器复用

- `async def` + yield 是异步生成器依赖，获取/释放里可 await，异步数据库会话（如 SQLAlchemy async）就用这形态。
- 已有 `@contextmanager`/`@asynccontextmanager` 写好的资源管理，可直接在依赖里 `with` 使用再 yield，复用既有代码。
- 依赖里捕获异常时只处理自己关心的类型并重新抛出，吞掉异常会让接口误以为成功。

## 5. 落到 agent-starter ⭐

- 数据库会话：41 节 SQL 数据库的 `get_db` 正是本节形态，一请求一会话、结束自动关，先学机制再接真库。
- 模型客户端连接、临时文件、工具执行的工作目录，都用 yield 依赖获取与清理，异常路径不留残留。
- Agent 事务边界：工具写操作与会话记录同事务，成功提交、失败回滚，避免「工具执行了但记录没存」或反之的半截状态。
- 测试照示例写事件断言：正常与异常两条路径都验证释放发生，连接泄漏在测试期就暴露。

## 6. 常见坑

- **yield 不包 try/finally**：接口抛错时释放代码被跳过，连接泄漏。
- **yield 两次或 yield 后再 return 值**：违反协议，只 yield 一次。
- **except 里吞异常**：回滚后不重新抛出，接口误报成功。
- **释放阶段做重活**：响应已发出但连接还占着，重活拖慢资源回收，释放只做关闭。
- **把请求级资源存全局复用**：并发串话，每请求独立获取。

## 总结

一句话：**yield 依赖管资源生命周期：准备 → 注入 → 响应后清理**。数据库会话、事务都用它，清理写 finally。

## 本章自检

- [ ] 能默写 get_db 的 try/yield/finally 结构并说清三段时机。
- [ ] 能写事务依赖并区分 commit/rollback 分支。
- [ ] 能解释为什么释放代码在响应发出后执行。
- [ ] 运行示例，确认正常、异常、事务成功、事务失败四组事件断言通过。
