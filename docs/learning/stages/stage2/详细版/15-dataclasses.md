# dataclass 支持（清单 阶段2 15-dataclasses）

> 官方：https://fastapi.tiangolo.com/advanced/dataclasses/
> 提炼版：`docs/learning/stages/stage2/提炼版/15-dataclasses.md`，示例：`examples/stage2/15_dataclasses.py`

## 这节解决什么问题

标准库 dataclass 也能当请求/响应模型：框架借 Pydantic 的适配层给它加校验，适合已有 dataclass 代码的项目渐进接入。

对照 agent-starter：项目模型已是 Pydantic BaseModel，不必换；将来接车载模拟的老代码若满是 dataclass，可直接挂接口不用先改造。

## 核心要点展开

- **dataclass 可作模型**：请求体、响应模型都能用，字段类型注解驱动校验。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **校验强度弱于 BaseModel**：嵌套、约束、别名等高级能力不如 Pydantic 原生模型。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **field(default_factory=...)**：可变默认值照 dataclass 规矩写，别用 =[]。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **与 BaseModel 互转**：新代码优先 BaseModel；老 dataclass 不必为 FastAPI 重写。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **响应过滤同样生效**：response_model=SomeDataclass 时多余字段被挡。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. dataclass 作请求体

@dataclass 定义字段与默认值，接口参数标注该类型，框架完成 JSON 解析与类型校验，错误照样 422。

```python
from dataclasses import dataclass

@dataclass
class Item:
    name: str
    price: float = 0.0

@app.post('/items')
def create(item: Item): return item
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. 什么时候不用

需要 Field 约束、校验器、别名、严格模式时，BaseModel 更顺手。dataclass 适合简单结构与存量代码。

```python
# 简单结构/存量代码: dataclass
# 约束校验/复杂模型: BaseModel
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. 嵌套与列表

dataclass 里嵌 dataclass、list[dataclass] 都能解析，规则与普通类型注解一致。

```python
@dataclass
class Order:
    items: list[Item]
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **可变默认值写 =[] 共享状态**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **以为 dataclass 有 BaseModel 全部校验能力**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **字段没类型注解，框架无从校验**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter：项目模型已是 Pydantic BaseModel，不必换；将来接车载模拟的老代码若满是 dataclass，可直接挂接口不用先改造。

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

- [ ] 能用 dataclass 收请求体
- [ ] 知道与 BaseModel 的取舍
- [ ] 可变默认值用 default_factory
- [ ] 示例 `examples/stage2/15_dataclasses.py` 能独立跑通并看懂每条断言
