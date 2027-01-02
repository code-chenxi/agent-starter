# pytest Testing (Checklist: Companion Knowledge 09-pytest)

## 1. What pytest is

pytest is the most mainstream testing framework in the Python ecosystem. Its biggest difference from the standard library's unittest is **less boilerplate**: no inheriting from a TestCase class, no `self.assertEqual` — a plain function plus `assert` is a test. In Java terms: it holds the position of JUnit, but writing it feels more like "writing plain functions".

How to run:

```bash
pytest                # discover and run all tests
pytest tests/ -q      # run only the tests directory, quiet mode
pytest -k health      # run only tests whose name contains health
pytest -x             # stop at the first failure
```

## 2. Discovery rules

pytest collects automatically by naming convention:

- Files: `test_*.py` or `*_test.py`;
- Functions: starting with `test_*`;
- Classes: starting with `Test*` (must not have `__init__`), with `test_*` methods inside.

Tests that do not follow the naming convention **do not error — they are silently ignored**. This is the most common cause of "I wrote a test but it did not run". After a run, check the collected count in the output so you know where you stand.

## 3. Assertions and failure messages

```python
def test_add():
    assert 1 + 2 == 3
    assert "agent" in "agent-starter"
    assert [1, 2] == [1, 2]
```

When an assertion fails, pytest rewrites the expression and shows the actual values on both sides; for example, `assert 3 == 4` tells you the left side evaluated to 3. This "assertion introspection" is what makes it stronger than hand-written assert statements. Test exceptions with `pytest.raises`:

```python
import pytest

def test_divide_by_zero():
    with pytest.raises(ZeroDivisionError):
        1 / 0
```

## 4. Fixtures: injecting prerequisites

When many tests need the same setup (a TestClient, a temporary database, sample data), extract it into a fixture:

```python
import pytest
from fastapi.testclient import TestClient
from app import app

@pytest.fixture
def client():
    return TestClient(app)

def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
```

Write the fixture name as a test function parameter and pytest calls and injects it automatically — this is exactly the dependency injection idea, in the same lineage as FastAPI's `Depends`. Fixtures can also use `yield` for cleanup:

```python
@pytest.fixture
def temp_db(tmp_path):
    db = create_db(tmp_path / "test.db")
    yield db
    db.close()
```

`tmp_path` is a built-in pytest fixture giving each test its own temporary directory — essential for testing files/databases.

Scope: by default one per test function (function scope); you can also set `scope="module"` to share across a file. Share cautiously — tests polluting each other is one of the hardest problems to debug.

## 5. monkeypatch: stubbing and changing the environment

```python
def test_llm_reply(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setattr("app.call_llm", lambda prompt: "模拟回复")
    resp = client.post("/chat", json={"message": "你好"})
    assert resp.json()["reply"] == "模拟回复"
```

monkeypatch changes are **automatically reverted** after the test ends and do not pollute other tests. Testing LLM endpoints requires stubbing: really calling the API is slow, costs money, and returns different results each time, making tests unrepeatable. Choose the stub point well: stub "the layer where your code calls the external service", not the logic under test itself.

## 6. Parametrization: one logic, many data sets

```python
@pytest.mark.parametrize("text,expected", [
    ("", 0),
    ("你好", 2),
    ("agent", 5),
])
def test_length(text, expected):
    assert len(text) == expected
```

Each data set is an independent test case, and failures pinpoint the exact set. Boundary values and abnormal inputs are especially suited to parametrized enumeration.

## 7. Async tests

Testing `async def` functions needs plugin support (pytest-asyncio or anyio); once configured:

```python
import pytest

@pytest.mark.asyncio
async def test_fetch():
    result = await fetch_something()
    assert result is not None
```

For FastAPI endpoints, the synchronous TestClient is the usual choice; it handles the event loop internally, so not every endpoint test needs to be async. What truly needs async tests is async utility functions you wrote yourself (such as async httpx call wrappers).

## 8. Relation to this project

This repository's acceptance rhythm is pytest: each week's task is done when the full test suite passes, runnable in one click in openidea. Suggested order for writing tests: happy path first, then boundaries (empty input, overlong), finally error paths (dependency down, illegal parameters). After connecting an LLM, the mock layer must match the real API's shape, or tests are all green while production is all red.

## Common pitfalls

- **Naming that violates discovery rules**: tests silently do not run, and you think everything is green.
- **Tests depending on each other's order**: running one alone fails — every test must be independent.
- **Fixtures sharing mutable state**: a module-level fixture gets dirtied and later tests fail mysteriously.
- **Really connecting to external services**: tests become slow and flaky and may incur costs; stub all external dependencies.
- **Testing only the happy path**: errors and boundaries are where bugs breed.
- **Assertions too loose**: asserting only the status code and not the content lets wrong response data slip through.

## Chapter self-check

- [ ] Can state the discovery rules and explain how to troubleshoot "the test did not run";
- [ ] Can write tests with fixture injection and yield cleanup;
- [ ] Can stub external calls with monkeypatch and explain why;
- [ ] Can enumerate boundary cases with parametrize;
- [ ] Knows the division of labor between async tests and TestClient.
