# 额外模型⭐

清单：[阶段1 18-extra-models](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/extra-models/

## 本节目标

- 能说清为什么一个资源要拆入参、出参、存库三个模型。
- 会用继承组织模型族，会用 Union 表达二选一响应。
- 理解 `response_model` 的过滤是安全边界，并能落到 agent-starter。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **入参、出参、存库三模型分离**：`UserIn`（含 `password`）、`UserOut`（无密码）、`UserInDB`（含 `hashed_password`），不要一个模型走天下。
- **继承消重复**：公共字段放 `UserBase`，子类只加差异字段；改公共字段只改一处。
- **`response_model=UserOut` 会过滤**：函数就算返回了带 `hashed_password` 的对象，对外也只剩 `UserOut` 的字段，多余字段被丢弃、缺失字段按模型补默认值或报错。
- **明文密码只在入参出现一次**：立刻哈希后丢弃，日志、响应、数据库里都不该再有明文。
- **Union 响应**：`response_model=Union[Cat, Dog]` 表示二选一，FastAPI 按字段匹配选模型；带 `Literal` 判别字段（如 `pet_type`）时匹配最稳。
- **列表响应**：`response_model=list[UserOut]`，逐项过滤，写法与单对象一致。
- 返回字典或模型对象都可以，过滤逻辑相同；**过滤是安全边界，不是装饰**，别指望前端自己藏字段。
- `response_model` 同时决定 OpenAPI 文档里展示的响应结构，文档与实际返回不会脱节。
- 出参模型里没声明的字段永远出不去；想新增对外字段，必须先加进出参模型，这是刻意的显式放行。

</details>

## 最小示例

```python
class UserBase(BaseModel):
    username: str
    email: str

class UserIn(UserBase):
    password: str            # 只进不出

class UserOut(UserBase):
    pass                     # 对外形状

@app.post("/users/", response_model=UserOut)
def create_user(user: UserIn):
    return save_user(user)   # 返回对象含哈希也无妨，会被过滤
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">class UserBase(BaseModel):</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;username: str<br>
&nbsp;&nbsp;&nbsp;&nbsp;email: str<br>
<br>
<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">class UserIn(UserBase):</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;password: str<br>
<br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">class UserOut(UserBase):</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;pass<br>
<br>
@app.post(&quot;/users/&quot;, <span style="border:2.5px dashed #f97316;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(249,115,22,.16);color:#f97316">response_model=UserOut</span>)<br>
def create_user(user: UserIn): ...
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">UserBase</b>：公共字段放基类，子类只加差异，约等于 DTO/VO/Entity 三分</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">UserIn</b>：入参子类多一个 password</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">UserOut</b>：出参子类不加字段，密码天然出不去</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #f97316;border-radius:5px;margin-top:4px;background:rgba(249,115,22,.25)"></span><span><b style="color:#f97316">response_model</b>：过滤 + 文档响应结构都由它决定</span></div>
</div>
</div>

## 项目对照（agent-starter）

- 现在 `/agent` 返回裸 `dict`，字段全靠手写；下一步应拆 `AgentRequest`（入）与 `AgentResponse`（出），内部调试字段（如原始模型输出）只进不出。
- 工具调用结果里若带密钥、内部路径，靠出参模型过滤比在每个 return 处手动删字段可靠。
- Agent 回复可能是「文本」或「工具调用」两种结构，正适合 Union 响应 + `Literal` 判别字段。
- 类比 Spring：入参 DTO、出参 VO、实体 Entity 三分，`response_model` 相当于框架自动做的 VO 转换。

## 增补：一问一答（自测题）

1. 函数返回的对象带 `hashed_password`，但 `response_model=UserOut` 没这个字段，响应里会有它吗？
   <details><summary>看答案</summary>
   不会，`response_model` 过滤掉未声明字段。
   </details>
2. 为什么不能只用一个 `User` 模型同时当入参和出参？
   <details><summary>看答案</summary>
   入参要收密码、出参不能露密码，一个模型无法同时满足；且存库存的是哈希，形状也不同。
   </details>
3. Union 响应里两个模型字段很像时，靠什么避免匹配错？
   <details><summary>看答案</summary>
   给每个模型加 `Literal` 判别字段（如 `pet_type: Literal["cat"]`），按判别值精确匹配。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**同一资源按用途拆入参、出参、存库三模型，继承消重复**。明文密码只在入参出现一次，立刻哈希丢弃。

## 延伸

下一节 19-response-status-code 讲创建成功为什么该回 201 而不是 200。
