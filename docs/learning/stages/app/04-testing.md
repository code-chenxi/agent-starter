# 04 接口测试（pytest 与 TestClient）

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套参考：`app-lab/04-testing/main.py`（`python app-lab/04-testing/main.py`）。动手对象：`tests/` 全目录与 `app/` 接口。

> 本篇是任务单，不讲概念：TestClient 与依赖覆盖已在阶段 1 学完（回链见下）。本篇的任务是给自己的项目补齐测试：盘点缺口、先红后绿修一个真问题、把坏输入成表参数化。

## 目标

- 盘清 `tests/` 现有覆盖，找出没有用例守着的接口与坏输入；
- 用先红后绿的节奏修掉一个真实问题：先写失败用例复现，再改代码；
- 坏输入成表参数化，同时断言状态码与响应体；
- 测试离线、隔离：注入假依赖与内存库，任意顺序跑结果一致。

## 动手任务

在 `app/` 自己的项目上做，按顺序执行：

1. **跑参考示例与全量测试**：`python app-lab/04-testing/main.py`；再在仓库根跑 `.venv/bin/python -m pytest -q`，记录收集到的用例数与耗时，作为补测试前的基线。
2. **盘点缺口**：列出 `app/api/` 的全部路由，逐条对照 `tests/` 找对应 `test_*`；把「无正常路径用例」「无坏输入用例」「只断言状态码不断言响应体」三类缺口列成清单，按风险排序。
3. **先红后绿修一个问题**：从缺口清单挑一个你怀疑的坏输入（如纯空白文本、bool 冒充数字、非有限值、超长输入、未知工具、模型输出缺字段），先写失败用例并确认它红、且红的原因正是你预期的；再改 `app/` 代码修复（校验放对层：请求模型、业务、工具各自管一段），每改一处跑一遍相关测试文件。
4. **坏输入参数化**：把同类坏输入收进参数化表（参照代码示例的坏输入表形状），每组同时断言状态码与响应体里的错误信息；工具/业务失败必须返回明确错误码（如 422），不许包装成 200。
5. **依赖覆盖**：用 `app.dependency_overrides`（或 `create_app()` 注入）把模型客户端、repository 换成假实现，补一条「模型返回坏结构（未知工具/缺字段/参数类型错误）时接口明确报错」的用例；确认测试不连真实服务、不碰真实数据库文件。
6. **查隔离**：全量测试连跑两遍、再随机顺序跑一遍（如装了 `pytest-randomly`），结果必须一致；不一致就找共享状态污染并修掉，不许靠固定顺序掩盖。

## 回链原文（阶段 1 为主）

卡住时回看原文，不在本篇重复讲：

- [测试：用 TestClient 锁住接口行为](../stage1/49-testing.md)——TestClient 基本接法；
- [测试依赖覆盖](../stage2/25-testing-dependencies.md)——`dependency_overrides` 的用法；
- [异步测试](../stage2/26-async-tests.md)——异步接口/后台任务的测法；
- [错误处理](../stage1/24-handling-errors.md)——状态码与错误响应形状的约定。

## 代码示例（任务参考）

以下代码块保留自原文配套示例/项目代码，动手时对照着改。

项目测试 `tests/test_app.py` 节选：

```python
def make_client(model=None, registry=None):
    application = create_app(
        Settings(model_mode="mock", database_path=":memory:"),
        model_client=model or MockModelClient(),
        tool_registry=registry or build_default_registry(),
    )
    return TestClient(application), application


def test_health_reports_active_mode_and_registered_tools():
    client, _ = make_client()

    response = client.get("/health")

    assert response.status_code == 200
```

项目代码 `app/main.py` 节选：

```python
class AgentRequest(BaseModel):
    text: str = Field(
        min_length=1,
        max_length=500,
        description="User message for this turn (1-500 characters, "
        "surrounding whitespace stripped, must not be blank).",
        examples=["multi 23*4 -> review plan"],
    )
    conversation_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        description="Existing conversation to continue; omit to "
        "start a new conversation (its id is returned).",
    )

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text must not be blank")
        return value
```

配套示例 `app-lab/04-testing/main.py` 节选：

```python
class FakeClient:
    """TestClient 的等价物：不起端口，直接调应用并返回状态码+JSON。"""

    def post(self, path: str, json: dict) -> tuple[int, dict]:
        if path != "/agent":
            return 404, {"detail": "not found"}
        text = json.get("text", "")
        if not isinstance(text, str) or not text.strip():
            return 422, {"detail": "text 不能为空"}  # 纯空白也拒绝
        if text.startswith("calc "):
            try:
                left, right = text[5:].split("+")
                values = tuple(
                    True if part.strip() == "True" else float(part)
                    for part in (left, right)
                )
                return 200, {"result": str(calculator(values))}
            except (ValueError, ZeroDivisionError) as exc:
                # 工具失败显形：422 + detail，不包装成 200 成功
                return 422, {"detail": f"工具执行失败: {exc}"}
        return 200, {"result": f"echo: {text.strip()}"}
```

配套示例 `app-lab/04-testing/main.py` 节选：

```python
def main() -> None:
    client = FakeClient()
    # 正常路径先钉住：修坏路径时不能把好路径改坏
    assert client.post("/agent", {"text": "calc 12+8"}) == (
        200, {"result": "20.0"})
    # 参数化坏输入表：每组自带期望（pytest 里就是 parametrize）
    bad_cases = [
        ("   ", 422),                 # 纯空白
        ("", 422),                    # 空字符串
        ("calc True+1", 422),         # bool 冒充数字
        ("calc 1e999+1", 422),        # inf 输入
        ("calc nan+1", 422),          # nan 输入
        ("calc 1e308+1e308", 422),    # 结果溢出
    ]
    for text, expected_status in bad_cases:
        status, body = client.post("/agent", {"text": text})
        assert status == expected_status, (text, status, body)
        assert body["detail"]  # 同时断言响应体，不只看状态码
    assert client.post("/nope", {"text": "hi"})[0] == 404
```

## 验收标准

- [ ] 缺口清单完成，排在前面的缺口已补上用例；
- [ ] 至少一个真实问题走完先红后绿：能指出先红的用例与修复的提交/改动；
- [ ] 坏输入参数化成表，每组同时断言状态码与响应体；空白、bool、非有限值、溢出、坏参数、未知工具、缺字段各有拒绝用例；
- [ ] 工具/业务失败返回明确错误码，不返回 200；
- [ ] `pytest -q` 全量全绿，连跑两遍与随机顺序结果一致，测试不连真实服务与真实库；
- [ ] 正常路径行为不变（原有用例保持绿）；参考示例断言全过。

## 进阶任务

- CI 流水线：在 GitHub Actions 里跑全量测试 + lint，PR 必须绿灯才能合。
- 覆盖率门槛：核心模块覆盖率设下限，低于门槛 CI 失败。
- 给外部依赖（数据库、第三方 API）做替身，测试不联网也能跑。

验收：推一个故意写错的提交，CI 能拦下来；本地断网测试仍全过。

## 常见坑

- 只查输入不查结果：溢出 inf 漏过；常量与结果都过 `math.isfinite`。
- bool 检查顺序写反：先数值判断，`True` 已经作为 1 参与运算。
- 空白只判空字符串：`"   "` 非空无内容，先去空白再判断。
- 失败返回 200：调用方按成功处理坏结果，问题推迟到更难定位处暴露。
- 一次改多处再跑测试：变红时分不清哪处引起的。
- 模型输出直接取字段：缺字段变 500，而不是可预期的明确错误。
- 只断言状态码不断言响应体；用 `eval` 算表达式图省事。
- 测试依赖顺序或共享状态：单独跑绿、全量跑红，多半是前一条污染了共享对象。
- 把 `nan` 写进期望值比较：`nan != nan`，应断言「被拒绝」而非等于某值。
- 测试连真实服务/真实库：结果不确定还花额度；注入假依赖、内存库。
