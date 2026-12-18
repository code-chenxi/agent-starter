# 测试依赖覆盖 ⭐（清单 阶段2 25-testing-dependencies）

官方：https://fastapi.tiangolo.com/advanced/testing-dependencies/
示例：`examples/stage2/25_testing_dependencies.py`

## 一句话
**测试时用 `app.dependency_overrides[原依赖] = 假依赖` 把真模型/真数据库换掉，测完清掉。**

## 要点
- 前提：**外部资源必须走 Depends 注入**，接口里直接 import 全局客户端就没法覆盖——可测性是设计出来的。
- key 是**原函数对象本身**，不是函数名字符串；写错 key 不报错、只是不生效，是最阴的坑。
- 假依赖签名要兼容：可以无参返回固定值，也可以带参数模拟分支（成功/超时/报错）。
- **用完必须 `app.dependency_overrides.clear()`**，最好放 fixture 的 finally/yield 后，否则污染后续测试。
- 覆盖对子依赖同样生效：覆盖底层 `get_db`，上层依赖链自动用假的。
- 鉴权依赖也能覆盖：测试里直接返回假当前用户，跳过真登录流程（但要另留一条真鉴权测试）。

## 和本项目对照
本项目现在 mock 模型写死在 `agent_tools.mock_llm`，接口直接调用，没法在测试里换成「返回非法结构/未知工具」的假模型来测兜底逻辑。正确改造：`get_llm()` 依赖返回模型客户端，`/agent` 用 Depends 拿；测试覆盖成各种假实现，验证 422 兜底。这正是第 2 周接真模型前该做的重构。

## 最小骨架
```python
app.dependency_overrides[get_llm] = fake_llm
try:
    assert client.post("/agent").json()["mode"] == "mock"
finally:
    app.dependency_overrides.clear()
```

## 易错提醒
- 覆盖没生效先查三件事：key 是不是同一个函数对象、接口是不是真走 Depends、clear 是不是提前执行了。
- 假依赖返回结构要和真的一致，否则测的是假象。

## 自测
1. 为什么接口里直接调用全局客户端就没法覆盖？
2. overrides 的 key 写成字符串会怎样？
3. 不 clear 有什么后果？

<details><summary>答案</summary>

1. 覆盖机制只拦截依赖注入的解析过程，硬编码调用绕过了它。
2. 不报错也不生效，测试悄悄走真依赖，可能真发请求。
3. 后续测试继续用假依赖，出现顺序依赖的假通过/假失败。

</details>
