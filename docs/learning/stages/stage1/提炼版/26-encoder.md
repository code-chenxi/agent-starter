# JSON 编码器 jsonable_encoder（清单 阶段1 26-encoder）

提炼版。详细版见 `../详细版/26-encoder.md`。
配套代码：`examples/stage1/26_encoder.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/encoder/

## 一句话

**`jsonable_encoder` 把模型、datetime、UUID、Decimal、set 等递归转成 JSON 兼容类型**，存进只认 JSON 的存储前先过一遍它。

## 要点

- JSON 只认 dict/list/str/int/float/bool/None；`datetime`、`UUID`、`Decimal`、`set`、Pydantic 模型都不能直接 `json.dumps`。
- `jsonable_encoder(obj)` 递归转换：datetime→ISO 字符串、UUID→字符串、set→list、模型→dict，嵌套结构一并处理。
- 典型场景：存进文档型/NoSQL 存储（只接受 JSON 类型）、写 JSON 文件、拼日志、传给只认 JSON 的下游。
- 接口直接 `return` 模型或含 datetime 的 dict 时框架自动编码，**不需要手动调**；手动调是给「不经响应通道」的场合。
- 细节：裸 `Decimal` 编成 float，模型里的 `Decimal` 字段编成字符串保精度——金额场景要留意，别默认 float。
- 转换是单向的：编码后 datetime 变字符串，读回来要靠模型校验还原（`Model.model_validate(stored)`）。
- 可传 `exclude`/`by_alias` 等参数控制字段，与 `model_dump` 的选项相通。
- 它解决的是「类型兼容」不是「校验」：数据合不合法仍靠 Pydantic 模型把关。
- 类比 Java：Jackson 的 `ObjectMapper.convertValue` 把对象转 Map，思路相同。

## 最小代码

```python
from fastapi.encoders import jsonable_encoder

task = Task(id=uuid.uuid4(), title="写周报",
            created_at=datetime.now(timezone.utc),
            price=Decimal("19.90"), tags={"work"})
stored = jsonable_encoder(task)   # 纯 dict/str/list，可 json.dumps
fake_db[stored["id"]] = stored
```

## 项目对照（agent-starter）

- Agent 会话/任务若存 JSON 文件或文档型存储，落盘前用它编码，读回用模型 `model_validate` 还原。
- 工具结果里常混 datetime、Decimal 等类型，写日志或回前端前统一编码，避免序列化报错。
- 与 `model_dump(mode="json")` 的分工：纯模型用后者，混合结构（dict 里嵌模型、set、UUID）用 jsonable_encoder 更顺手。
- 不要在每个 return 前手动编码，框架已自动做，重复编码只添乱。

## 自测题

1. 接口 return 含 datetime 的 dict，为什么不用手动编码？
2. 什么场合必须手动调 jsonable_encoder？
3. 编码后的数据读回来怎么还原成模型？

<details><summary>答案</summary>

1. 框架响应通道自动做 JSON 编码，手动调是重复劳动。
2. 不经响应通道时：存 JSON 型存储、写文件、拼日志、传下游。
3. `Model.model_validate(stored)`，字符串会被校验转换回 datetime/UUID 等类型。

</details>

## 延伸

官方链接：https://fastapi.tiangolo.com/tutorial/encoder/
下一节 27 讲 PUT 全量替换与 PATCH 部分更新的区别。
