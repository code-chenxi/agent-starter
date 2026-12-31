# 04 API Testing (pytest and TestClient)

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion reference: `app-lab/04-testing/main.py` (`python app-lab/04-testing/main.py`). Hands-on targets: the whole `tests/` directory and the `app/` APIs.

> This article is a task sheet, not a concept lesson: TestClient and dependency overrides were already covered in Stage 1 (see links back below). This article's task is to fill in the tests for your own project: inventory the gaps, fix one real problem red-then-green, and parameterize bad inputs into a table.

## Goals

- Inventory the existing coverage in `tests/` and find APIs and bad inputs that no test case guards;
- Fix one real problem with a red-then-green rhythm: first write a failing test case to reproduce it, then change the code;
- Parameterize bad inputs into a table, asserting both the status code and the response body;
- Tests are offline and isolated: inject fake dependencies and an in-memory database, with consistent results in any order.

## Hands-on Tasks

Do these on your own project in `app/`, in order:

1. **Run the reference example and the full test suite**: `python app-lab/04-testing/main.py`; then at the repository root run `.venv/bin/python -m pytest -q`, and record the number of test cases collected and the time taken, as the baseline before adding tests.
2. **Inventory the gaps**: List all routes in `app/api/` and check each against `tests/` for a corresponding `test_*`; list the three kinds of gaps — "no happy-path test case", "no bad-input test case", "only asserts the status code, not the response body" — into an inventory, sorted by risk.
3. **Fix one problem red-then-green**: From the gap inventory, pick a bad input you suspect (for example, pure-whitespace text, a bool impersonating a number, a non-finite value, overlong input, an unknown tool, a model output missing a field); first write a failing test case and confirm it is red, and red for exactly the reason you expected; then change the `app/` code to fix it (put validation in the right layer: request model, business logic, and tools each own a segment), running the related test file after each change.
4. **Parameterize bad inputs**: Collect bad inputs of the same kind into a parameterized table (refer to the bad-input table shape in the code example); each group asserts both the status code and the error message in the response body; tool/business failures must return a clear error code (for example 422), never wrapped up as a 200.
5. **Dependency overrides**: Use `app.dependency_overrides` (or `create_app()` injection) to replace the model client and repository with fake implementations, and add a test case for "when the model returns a bad structure (unknown tool / missing field / wrong parameter type), the API errors clearly"; confirm tests do not connect to real services or touch real database files.
6. **Check isolation**: Run the full test suite twice in a row, then once more in random order (for example if `pytest-randomly` is installed); the results must be consistent; if they are not, find the shared-state pollution and fix it — do not cover it up by relying on a fixed order.

## Links Back to the Original Text (Mainly Stage 1)

When stuck, review the original text; it is not repeated here:

- [Testing: Locking Down API Behavior with TestClient](../stage1/49-testing.en.md) — the basic TestClient wiring;
- [Testing Dependency Overrides](../stage2/25-testing-dependencies.en.md) — how to use `dependency_overrides`;
- [Async Tests](../stage2/26-async-tests.en.md) — how to test async APIs / background tasks;
- [Error Handling](../stage1/24-handling-errors.en.md) — the conventions for status codes and error response shapes.

## Code Examples (Task Reference)

The following code blocks are kept from the original companion examples / project code; refer to them while making your changes.

Excerpt from the project tests `tests/test_app.py`:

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

Excerpt from the project code `app/main.py`:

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

Excerpt from the companion example `app-lab/04-testing/main.py`:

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

Excerpt from the companion example `app-lab/04-testing/main.py`:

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

## Acceptance Criteria

- [ ] The gap inventory is complete, and the gaps at the top have test cases added;
- [ ] At least one real problem went through red-then-green: you can point to the test case that was red first and the commit/change that fixed it;
- [ ] Bad inputs are parameterized into a table, each group asserting both the status code and the response body; whitespace, bool, non-finite values, overflow, bad parameters, unknown tools, and missing fields each have a rejection test case;
- [ ] Tool/business failures return a clear error code, not a 200;
- [ ] `pytest -q` is fully green, with consistent results across two consecutive runs and random order, and tests do not connect to real services or real databases;
- [ ] Happy-path behavior is unchanged (existing test cases stay green); all assertions in the reference example pass.

## Advanced Tasks

- CI pipeline: run the full test suite + lint in GitHub Actions; a PR must be green before it can merge.
- Coverage threshold: set a floor for core module coverage; below the threshold, CI fails.
- Create stand-ins for external dependencies (databases, third-party APIs), so tests can run without network access.

Acceptance: push a deliberately wrong commit and CI blocks it; tests still all pass locally with the network disconnected.

## Common Pitfalls

- Only checking inputs, not results: an overflow inf slips through; both constants and results go through `math.isfinite`.
- The bool check in the wrong order: check numeric first and `True` has already participated in the computation as 1.
- Whitespace checked only as an empty string: `"   "` is non-empty but contentless; strip whitespace first, then check.
- Failures returning 200: callers treat bad results as success, and the problem is deferred to somewhere harder to locate.
- Changing multiple places at once before running tests: when it turns red, you can't tell which change caused it.
- Taking fields directly from model output: a missing field becomes a 500 instead of a predictable, clear error.
- Only asserting the status code, not the response body; using `eval` to compute expressions to save effort.
- Tests depending on order or shared state: green when run alone, red in the full suite — usually the previous test polluted a shared object.
- Writing `nan` into an expected value for comparison: `nan != nan`; assert "rejected" rather than equality with some value.
- Tests connecting to real services / real databases: results are nondeterministic and burn quota; inject fake dependencies and an in-memory database.
