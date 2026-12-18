# dataclass 支持（清单 阶段2 15-dataclasses）

> 官方：https://fastapi.tiangolo.com/advanced/dataclasses/

## 一句话

标准库 dataclass 也能当请求/响应模型：框架借 Pydantic 的适配层给它加校验，适合已有 dataclass 代码的项目渐进接入。

## 核心要点

- **dataclass 可作模型**：请求体、响应模型都能用，字段类型注解驱动校验
- **校验强度弱于 BaseModel**：嵌套、约束、别名等高级能力不如 Pydantic 原生模型
- **field(default_factory=...)**：可变默认值照 dataclass 规矩写，别用 =[]
- **与 BaseModel 互转**：新代码优先 BaseModel；老 dataclass 不必为 FastAPI 重写
- **响应过滤同样生效**：response_model=SomeDataclass 时多余字段被挡

## 项目对照

对照 agent-starter：项目模型已是 Pydantic BaseModel，不必换；将来接车载模拟的老代码若满是 dataclass，可直接挂接口不用先改造。

## 最小示例

```python
from dataclasses import dataclass

@dataclass
class Item:
    name: str
    price: float = 0.0

@app.post('/items')
def create(item: Item): return item
```

完整可运行示例：`examples/stage2/15_dataclasses.py`

## 易错提醒

- 可变默认值写 =[] 共享状态
- 以为 dataclass 有 BaseModel 全部校验能力

## 自测题

1. dataclass 能作 response_model 吗？
   <details><summary>答案</summary>能，同样过滤字段。</details>
2. 新项目选 dataclass 还是 BaseModel？
   <details><summary>答案</summary>BaseModel，校验能力完整。</details>
3. list 默认值怎么写？
   <details><summary>答案</summary>field(default_factory=list)。</details>
