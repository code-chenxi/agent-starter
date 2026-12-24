# 装饰器中的依赖

清单：[阶段1 31-dependencies-dependencies-in-path-operation-decorators](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/dependencies/dependencies-in-path-operation-decorators/

## 本节目标

- 会把纯校验依赖放进装饰器 dependencies 列表。
- 理解执行顺序与短路语义，能与参数依赖正确分工。
- 会用路由器级 dependencies 给一组接口统一加校验。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 写法：`@app.get("/items/", dependencies=[Depends(verify_token), Depends(verify_key)])`，列表里可放多个。
- 执行顺序：按列表顺序依次跑，任一抛 `HTTPException` 立即短路，后面的依赖与接口函数都不执行。
- 与参数依赖的区别：参数依赖把返回值注入接口；装饰器依赖返回值被丢弃，纯为副作用（校验、日志、限流）。
- **需要返回值就别放装饰器**：当前用户对象这类要用的数据，仍写参数依赖（28/30 节）。
- 依赖函数的参数规则不变：照样声明 `Header/Query`，校验失败回对应错误码，参数进 OpenAPI 文档。
- 路由器级同理：`APIRouter(prefix="/admin", dependencies=[...])`，组内接口共享校验，不必逐个声明。
- 三个层级别混：接口装饰器管单个、路由器管一组、应用全局管全部（32 节）。
- 典型用途：token/key 双头校验、IP 白名单、请求日志、维护模式开关。
- 类比 Spring：像方法上的 `@PreAuthorize` 注解，只管放行与否、不传数据。

</details>

## 最小示例

```python
def verify_token(x_token: Annotated[str | None, Header()] = None):
    if x_token != "secret-token":
        raise HTTPException(status_code=403, detail="X-Token header invalid")

def verify_key(x_key: Annotated[str | None, Header()] = None):
    if x_key != "secret-key":
        raise HTTPException(status_code=403, detail="X-Key header invalid")

@app.get("/items/", dependencies=[Depends(verify_token), Depends(verify_key)])
def list_items():
    return [{"name": "item-1"}]
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
async def verify_token(<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">x_token: Annotated[str, Header()]</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;if x_token != &quot;fake-super-secret-token&quot;:<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">raise HTTPException(status_code=400,</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;detail=&quot;X-Token header invalid&quot;)<br>
<br>
@app.get(&quot;/items/&quot;, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">dependencies=[Depends(verify_token)]</span>)<br>
async def read_items():<br>
&nbsp;&nbsp;&nbsp;&nbsp;return [{&quot;item&quot;: &quot;Foo&quot;}]
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">装饰器 dependencies</b>：官方：只执行不注入返回值，纯校验/拦截场景用它</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">抛异常短路</b>：校验不过直接抛，接口函数不执行</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">依赖参数</b>：依赖自己的参数照常从请求头取</span></div>
</div>
</div>

## 项目对照（agent-starter）

- 工具管理、会话删除等敏感接口加装饰器校验，不污染业务签名。
- admin 组接口用路由器级依赖统一拦，新增接口自动受保护，不怕漏加。
- 需要当前用户数据的接口仍用参数依赖；只判放行的用装饰器，两者可同接口并存。
- 校验错误码保持一致：凭证问题 401/403 按 30 节分工，别每个依赖自创。

## 增补：一问一答（自测题）

1. 装饰器依赖与参数依赖的核心区别？
   <details><summary>看答案</summary>
   装饰器依赖返回值被丢弃、纯校验；参数依赖把返回值注入接口使用。
   </details>
2. 列表里第一个依赖抛错，第二个还执行吗？
   <details><summary>看答案</summary>
   不执行，抛错即短路，接口函数也不执行。
   </details>
3. 路由器级 dependencies 管哪些接口？
   <details><summary>看答案</summary>
   该路由器下全部接口，共享同一组校验。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**不需要依赖返回值时，把 Depends 写进装饰器 dependencies 列表**。路由器级 dependencies 可整组接口共用校验。

## 延伸

下一节 32 把依赖提到应用全局。
