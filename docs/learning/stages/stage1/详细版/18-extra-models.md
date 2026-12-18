# 额外模型（清单 阶段1 18-extra-models）⭐

详细版。提炼版见 `../提炼版/18-extra-models.md`。
配套代码：`examples/stage1/18_extra_models.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/extra-models/

## 学习目标

- 能说清为什么一个资源要拆入参、出参、存库三个模型。
- 会用继承组织模型族，会用 Union 表达二选一响应。
- 理解 `response_model` 的过滤是安全边界，并能落到 agent-starter。

## 1. 问题：一个模型走天下会漏密码

注册接口的入参必须收 `password`，但响应里绝不能把密码原样返回，数据库里存的又应该是哈希而非明文。
如果只定义一个 `User` 模型三处共用，要么响应漏密码，要么每次返回前手动 `del user.password`，漏删一次就出事。
**正确做法是按用途拆模型，让「能不能出去」由类型声明决定，而不是靠自觉。**

```python
class UserBase(BaseModel):
    username: str
    email: str
    full_name: str | None = None

class UserIn(UserBase):
    password: str            # 入参：收明文，仅此一次

class UserOut(UserBase):
    pass                     # 出参：没有密码字段，想漏都漏不出去

class UserInDB(UserBase):
    hashed_password: str     # 存库：只存哈希
```

类比 Spring：这就是 DTO（入）、VO（出）、Entity（存）三分，只是 FastAPI 用 Pydantic 模型 + `response_model` 把转换自动化了。

## 2. response_model 的过滤机制

```python
@app.post("/users/", response_model=UserOut)
def create_user(user: UserIn) -> UserInDB:
    return UserInDB(**user.model_dump(exclude={"password"}),
                    hashed_password=fake_hash(user.password))
```

- 函数实际返回 `UserInDB`（带 `hashed_password`），但装饰器声明了 `response_model=UserOut`。
- FastAPI 把返回值按 `UserOut` 重新校验、序列化：**未声明的字段直接丢弃**，声明了的字段做类型转换。
- 响应因此只有 `username/email/full_name`，示例里用断言验证了 `password` 与 `hashed_password` 都不在响应中。
- 同一个声明还生成 OpenAPI 文档的响应结构，文档和实际返回永远一致，不会写漏。
- 返回字典也一样被过滤：列表接口 `response_model=list[UserOut]` 里混入的 `password` 字段同样被去掉（见示例 `/users/`）。

注意方向：`response_model` 只管出参。入参校验靠参数类型注解（`user: UserIn`），多传的字段默认被 Pydantic 忽略，想严格拒绝要在模型上配 `extra="forbid"`。

## 3. 继承组织模型族

公共字段放基类，子类只声明差异，好处有三：

- 改公共字段（比如 `email` 加校验）只改一处，三模型同步生效。
- 读代码时一眼看出三者的差异正是「密码 / 无 / 哈希」。
- 子类可以覆盖基类字段的约束，如入参把 `username` 收紧长度、出参保持宽松。

但继承不是越多越好：字段差异大到基类只剩一两个字段时，直接各写各的更清楚。判断标准是**公共部分是否真的是同一概念**，而不是字段名碰巧相同。

## 4. Union 响应：一个接口两种形状

有些接口的返回结构二选一，例如宠物可能是猫（`meows`）或狗（`barks`）：

```python
class Cat(BaseModel):
    pet_type: Literal["cat"] = "cat"
    meows: int

class Dog(BaseModel):
    pet_type: Literal["dog"] = "dog"
    barks: float

@app.get("/pets/{pet_id}", response_model=Union[Cat, Dog])
def get_pet(pet_id: str):
    ...
```

- FastAPI 按返回值字段依次尝试匹配 Union 里的模型，匹配上哪个用哪个序列化。
- **两个模型字段相近时容易匹配错**，所以给每个模型加 `Literal` 判别字段（`pet_type`），匹配变成精确分发。
- Python 3.10+ 也可写 `Cat | Dog`，效果相同；判别字段的思路不变。
- Union 顺序有影响：字段更宽松的模型放前面可能先匹配上，把判别字段写好就不用纠结顺序。

## 5. 落到 agent-starter ⭐

当前 `app.py` 的 `/agent` 返回裸 `dict`，`tool/args/result` 全靠手写拼装，没有出参契约。按本节改造的方向：

- 入参已有 `AgentRequest`（含长度校验与去空白），保持不变。
- 新增 `AgentResponse` 作为 `response_model`：只声明 `tool`、`args`、`result`，内部调试信息（如模型原始输出、耗时、内部错误堆栈）即使混进返回对象也出不去。
- Agent 回复天然是两种形状：「直接文本回复」与「工具调用结果」，可用 Union + `Literal` 判别字段（如 `kind: Literal["reply"]` / `kind: Literal["tool"]`）表达，前端按 `kind` 分发渲染。
- 工具执行结果若包含文件路径、密钥片段，出参模型是最后一道闸；但**过滤不等于脱敏**，`result` 字段内部的字符串内容不会被检查，敏感内容仍要在生成处处理。
- 之后接真实模型时，`ToolCall` 是「模型输出」这一内部模型，同样不该直接当响应返回，应映射到 `AgentResponse` 再出去。

## 6. 常见坑

- **只拆模型不写 `response_model`**：返回什么就出去什么，拆了也白拆；过滤发生在装饰器声明处。
- **出参模型继承入参模型**：`class UserOut(UserIn)` 会把 `password` 一并继承，等于没拆。继承方向应是三者都继承基类。
- **以为过滤能脱敏字符串内容**：它只管字段有无，不管字段值里写了什么。
- **Union 不加判别字段**：两模型字段重叠时匹配结果不稳定，测试里偶发串型。
- **哈希用普通快速哈希或自写算法**：示例的 `fake_hash` 仅演示形状，真实项目用 argon2/bcrypt 类慢哈希（后续安全章节展开）。
- **入参多传字段以为会被拒**：默认忽略；需要拒绝时显式配 `model_config = ConfigDict(extra="forbid")`。

## 本章自检

- [ ] 能画出 UserBase / UserIn / UserOut / UserInDB 的继承关系并说清各自字段差异。
- [ ] 能解释为什么函数返回 `UserInDB` 而响应里没有 `hashed_password`。
- [ ] 给 `/agent` 设计 `AgentResponse`，并说清哪些内部字段不该出现在里面。
- [ ] Union 响应里判别字段的作用能举例说明。
- [ ] 运行示例，确认三处断言（单对象过滤、Union 分发、列表过滤）都通过。

官方链接：https://fastapi.tiangolo.com/tutorial/extra-models/
