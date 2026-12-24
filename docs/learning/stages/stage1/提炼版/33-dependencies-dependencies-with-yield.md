# yield 依赖⭐

清单：[阶段1 33-dependencies-dependencies-with-yield](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/dependencies/dependencies-with-yield/

## 本节目标

- 会用 yield 依赖管理连接、会话、文件等需释放的资源。
- 理解获取/注入/释放的时机与异常路径保证。
- 会写事务型依赖（成功提交、失败回滚）。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 结构：`db = get_conn(); try: yield db; finally: db.close()`，与 `with` 上下文管理器同一思想。
- 时机：yield 前在接口执行前跑，yield 后在**响应发出之后**跑，接口里拿到的资源在整个处理期间有效。
- **finally 保证释放**：接口正常返回、抛 HTTPException、抛未预料异常，释放代码都执行，连接不会泄漏。
- 事务型依赖：`try: yield; except: rollback; else: commit; finally: close`，成功提交、失败回滚一处写清。
- 只能 yield 一次：依赖函数里出现第二个 yield 是错误，框架按上下文管理器协议处理。
- 异步版用 `async def` + yield，获取/释放里可 await，如异步数据库会话。
- 子依赖链中每层可各自 yield，释放顺序与获取相反（内层先释放），像栈一样。
- 释放阶段抛错要小心：响应已发出，此时异常只能记录日志，改不了已返回的结果。
- 类比 Spring：像 `@Transactional` 的环绕通知，或请求作用域 Bean 的销毁回调。

</details>

## 最小示例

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

## 项目对照（agent-starter）

- 将来数据库会话、模型客户端连接、文件句柄都用 yield 依赖管理，一请求一获取一释放。
- Agent 执行的事务边界：工具写操作成功才提交会话记录，失败回滚，避免半截状态。
- 示例用事件列表验证顺序：opened → handler → closed，异常路径同样 closed，可搬进项目测试。
- 与 41 节 SQL 数据库衔接：那里的 `get_db` 正是本节形态，先学机制再接真库。

## 增补：一问一答（自测题）

1. yield 后的代码在什么时候执行？
   <details><summary>看答案</summary>
   响应发出之后，接口处理完成才执行释放。
   </details>
2. 接口抛异常时资源还释放吗，靠什么保证？
   <details><summary>看答案</summary>
   释放，靠 try/finally 包住 yield。
   </details>
3. 事务依赖成功与失败分别走哪条分支？
   <details><summary>看答案</summary>
   成功走 else 提交，异常走 except 回滚，finally 都关连接。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**yield 依赖管资源生命周期：准备 → 注入 → 响应后清理**。数据库会话、事务都用它，清理写 finally。

## 延伸

34 安全总览。
