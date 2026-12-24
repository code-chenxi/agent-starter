# 响应模型 ⭐

清单：[阶段1 17-response-model](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/response-model/

## 本节目标

- 能声明响应模型并验证过滤效果
- 知道响应校验失败是 500 的原因
- 能区分请求/响应模型并用 list/Union 响应

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **两种声明方式**：装饰器 `response_model=UserOut`，或函数返回注解 `-> UserOut`；新版推荐返回注解，编辑器也能检查。
- **过滤是核心价值**：函数返回含 password 的 dict/对象，响应模型没声明 password 就不会出现在 JSON 里，防敏感字段泄露。
- **响应也会被校验**：返回数据不符合响应模型（如缺字段、类型错）会 500 而不是把坏数据发出去——这是保护调用方。
- **`response_model_exclude_unset=True`** 只输出显式赋值的字段，适合 PATCH 后返回部分对象；另有 exclude_defaults、exclude_none。
- **列表响应用 `list[UserOut]`**；多形态响应用 Union（如 `Cat | Dog`），按字段匹配对应模型。
- **请求模型与响应模型要分开**：入参含密码、出参不含，是两个模型，不要共用一个图省事。
- **响应模型进 OpenAPI**：调用方在 /docs 就能看到准确返回结构，不用猜字段。

</details>

## 最小示例

```python
from pydantic import BaseModel

class UserIn(BaseModel):
    name: str
    password: str

class UserOut(BaseModel):
    name: str

@app.post("/users", response_model=UserOut)
def create_user(user: UserIn):
    return user  # password 被响应模型过滤掉
```

完整可运行示例：`examples/stage1/17_response_model.py`（TestClient 自测，直接运行看输出）。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
class UserIn(BaseModel):<br>
&nbsp;&nbsp;&nbsp;&nbsp;name: str<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">password: str</span><br>
<br>
<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">class UserOut(BaseModel):</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;name: str<br>
<br>
@app.post(&quot;/users&quot;, <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">response_model=UserOut</span>)<br>
def create_user(user: UserIn):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return user
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">入参含密码</b>：UserIn 收密码，只进不出</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">出参模型</b>：UserOut 没有 password 字段，想漏都漏不出去</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">response_model</b>：返回值按 UserOut 过滤再序列化，过滤是安全边界</span></div>
</div>
</div>

## 项目对照（agent-starter）

- /agent 的响应应声明 AgentResponse 模型（tool/args/result），内部调试字段不会误发给调用方。
- 以后用户体系里密码、API Key 只进请求模型，响应模型绝不声明，这是防泄露的硬规矩。
- health 接口也可声明响应模型，让监控方有稳定契约。

## 增补：一问一答（自测题）

1. 返回对象含 password 但响应模型没声明，会泄露吗？
   <details><summary>看答案</summary>
   不会，响应按模型过滤，未声明字段不输出。
   </details>
2. 响应数据不符合响应模型会怎样？
   <details><summary>看答案</summary>
   500 错误，坏数据不会发给调用方。
   </details>
3. 请求与响应为什么分两个模型？
   <details><summary>看答案</summary>
   入参含敏感/可写字段，出参只含可公开字段，职责与安全边界不同。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**response_model 决定什么能出去**。入参出参分模型，密码这类字段靠类型声明挡住，不靠手动删除。
