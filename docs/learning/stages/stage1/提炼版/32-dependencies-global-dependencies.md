# 全局依赖

清单：[阶段1 32-dependencies-global-dependencies](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/dependencies/global-dependencies/

## 本节目标

- 会声明应用级全局依赖，理解它对全部接口生效。
- 能规划公开/用户/admin 三层校验的路由器划分。
- 理解全局、路由器、接口三层依赖的执行顺序。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 写法：`app = FastAPI(dependencies=[Depends(verify_token)])`，未单独声明的接口也受它管，不怕漏加。
- 执行层级自外向内：全局 → 路由器 → 接口装饰器 → 参数依赖链，任一抛错短路。
- 典型用途：全站鉴权、请求日志、租户解析、维护模式、统一限流。
- 全局依赖同样纯校验不要返回值；要数据仍用参数依赖在各接口声明。
- **公开接口的麻烦**：登录、健康检查若也被全局鉴权拦住就死锁，需把它们拆到不受全局管的应用/路由器，或在依赖里按路径放行（下策）。
- 设计顺序：先想清哪些接口必须公开，再决定全局依赖加在哪一层；全站都要鉴权才用应用级。
- 路由器级叠加：admin 组在全局 token 之外再验 key，示例验证了两层都要过。
- 测试覆盖：全局依赖也可被 `dependency_overrides` 替换，测试时关掉鉴权（阶段2）。
- 类比 Spring：全局过滤器/拦截器管全部请求，路由器级像按路径配置的拦截器链。

</details>

## 最小示例

```python
def verify_token(x_token: Annotated[str | None, Header()] = None):
    if x_token != "secret-token":
        raise HTTPException(status_code=403, detail="X-Token header invalid")

app = FastAPI(dependencies=[Depends(verify_token)])

admin_router = APIRouter(prefix="/admin", dependencies=[Depends(verify_key)])
app.include_router(admin_router)
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
async def verify_token(x_token: Annotated[str, Header()]):<br>
&nbsp;&nbsp;&nbsp;&nbsp;if x_token != &quot;fake-super-secret-token&quot;:<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">raise HTTPException(status_code=400)</span><br>
<br>
app = <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">FastAPI(dependencies=[Depends(verify_token)])</span><br>
<br>
@app.get(&quot;/items/&quot;)<br>
async def read_items(): ...
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">全局依赖</b>：官方：写在 FastAPI() 构造里，所有接口都先过它</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">短路</b>：不过校验全站接口都进不去，公开接口要提前规划分域</span></div>
</div>
</div>

## 项目对照（agent-starter）

- 若 Agent 服务整体对内，全局鉴权一处声明全站生效，新增接口自动受保护。
- `/health` 与登录接口必须公开：把它们放独立路由器且不挂全局，或应用级不挂、改路由器级分域挂。
- 请求日志/耗时统计做全局依赖，比每个接口手写埋点可靠；但日志类更适合中间件（39 节），按需选。
- 分层规划先于编码：公开组、用户组、admin 组三层校验强度不同，路由器划分就是权限划分。

## 增补：一问一答（自测题）

1. 全局依赖对未单独声明的接口生效吗？
   <details><summary>看答案</summary>
   生效，应用级依赖管全部接口。
   </details>
2. 全局鉴权时登录接口怎么办？
   <details><summary>看答案</summary>
   拆到不受全局管的路由器/应用，或改用分域路由器级依赖，别在依赖里按路径硬放行。
   </details>
3. 全局、路由器、接口三层依赖的执行顺序？
   <details><summary>看答案</summary>
   自外向内：全局 → 路由器 → 接口装饰器 → 参数依赖链。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**全局依赖写在 FastAPI(dependencies=[...])，全站生效**。适合统一鉴权，但公开接口（健康检查/登录）要分域规划。

## 延伸

下一节 33 讲 yield 依赖的资源释放。
