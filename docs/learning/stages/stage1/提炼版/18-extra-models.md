# 额外模型（清单 阶段1 18-extra-models）⭐

提炼版。详细版见 `../详细版/18-extra-models.md`。
配套代码：`examples/stage1/18_extra_models.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/extra-models/

## 一句话

**同一个资源按用途拆多个模型：入参收密码、出参不露密码、存库只存哈希**，靠 `response_model` 做最后一道过滤。

## 要点

- **入参、出参、存库三模型分离**：`UserIn`（含 `password`）、`UserOut`（无密码）、`UserInDB`（含 `hashed_password`），不要一个模型走天下。
- **继承消重复**：公共字段放 `UserBase`，子类只加差异字段；改公共字段只改一处。
- **`response_model=UserOut` 会过滤**：函数就算返回了带 `hashed_password` 的对象，对外也只剩 `UserOut` 的字段，多余字段被丢弃、缺失字段按模型补默认值或报错。
- **明文密码只在入参出现一次**：立刻哈希后丢弃，日志、响应、数据库里都不该再有明文。
- **Union 响应**：`response_model=Union[Cat, Dog]` 表示二选一，FastAPI 按字段匹配选模型；带 `Literal` 判别字段（如 `pet_type`）时匹配最稳。
- **列表响应**：`response_model=list[UserOut]`，逐项过滤，写法与单对象一致。
- 返回字典或模型对象都可以，过滤逻辑相同；**过滤是安全边界，不是装饰**，别指望前端自己藏字段。
- `response_model` 同时决定 OpenAPI 文档里展示的响应结构，文档与实际返回不会脱节。
- 出参模型里没声明的字段永远出不去；想新增对外字段，必须先加进出参模型，这是刻意的显式放行。

## 最小代码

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

## 项目对照（agent-starter）

- 现在 `/agent` 返回裸 `dict`，字段全靠手写；下一步应拆 `AgentRequest`（入）与 `AgentResponse`（出），内部调试字段（如原始模型输出）只进不出。
- 工具调用结果里若带密钥、内部路径，靠出参模型过滤比在每个 return 处手动删字段可靠。
- Agent 回复可能是「文本」或「工具调用」两种结构，正适合 Union 响应 + `Literal` 判别字段。
- 类比 Spring：入参 DTO、出参 VO、实体 Entity 三分，`response_model` 相当于框架自动做的 VO 转换。

## 自测题

1. 函数返回的对象带 `hashed_password`，但 `response_model=UserOut` 没这个字段，响应里会有它吗？
2. 为什么不能只用一个 `User` 模型同时当入参和出参？
3. Union 响应里两个模型字段很像时，靠什么避免匹配错？

<details><summary>答案</summary>

1. 不会，`response_model` 过滤掉未声明字段。
2. 入参要收密码、出参不能露密码，一个模型无法同时满足；且存库存的是哈希，形状也不同。
3. 给每个模型加 `Literal` 判别字段（如 `pet_type: Literal["cat"]`），按判别值精确匹配。

</details>

## 延伸

官方链接：https://fastapi.tiangolo.com/tutorial/extra-models/
下一节 19-response-status-code 讲创建成功为什么该回 201 而不是 200。
