# 测试依赖覆盖 ⭐

清单：[阶段2 25-testing-dependencies](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/testing-dependencies/（MIT 许可）

## 本节目标

- 能默写覆盖+清理并解释 key 必须是函数对象
- 能设计成功/失败/记录调用三类假依赖
- 能说出本项目 /agent 的重构步骤与四种假模型测试

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 前提：**外部资源必须走 Depends 注入**，接口里直接 import 全局客户端就没法覆盖——可测性是设计出来的。
- key 是**原函数对象本身**，不是函数名字符串；写错 key 不报错、只是不生效，是最阴的坑。
- 假依赖签名要兼容：可以无参返回固定值，也可以带参数模拟分支（成功/超时/报错）。
- **用完必须 `app.dependency_overrides.clear()`**，最好放 fixture 的 finally/yield 后，否则污染后续测试。
- 覆盖对子依赖同样生效：覆盖底层 `get_db`，上层依赖链自动用假的。
- 鉴权依赖也能覆盖：测试里直接返回假当前用户，跳过真登录流程（但要另留一条真鉴权测试）。

</details>

## 最小示例

```python
app.dependency_overrides[get_llm] = fake_llm
try:
    assert client.post("/agent").json()["mode"] == "mock"
finally:
    app.dependency_overrides.clear()
```

## 项目对照（agent-starter）

本项目现在 mock 模型写死在 `agent_tools.mock_llm`，接口直接调用，没法在测试里换成「返回非法结构/未知工具」的假模型来测兜底逻辑。正确改造：`get_llm()` 依赖返回模型客户端，`/agent` 用 Depends 拿；测试覆盖成各种假实现，验证 422 兜底。这正是第 2 周接真模型前该做的重构。

## 一问一答（自测题）

**问**：为什么接口里直接调用全局客户端就没法覆盖？
2. overrides 的 key 写成字符串会怎样？
3. 不 clear 有什么后果？

<details><summary>看答案</summary>
1. 覆盖机制只拦截依赖注入的解析过程，硬编码调用绕过了它。
2. 不报错也不生效，测试悄悄走真依赖，可能真发请求。
3. 后续测试继续用假依赖，出现顺序依赖的假通过/假失败。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**测试时用 `app.dependency_overrides[原依赖] = 假依赖` 把真模型/真数据库换掉，测完清掉。**

- 覆盖没生效先查三件事：key 是不是同一个函数对象、接口是不是真走 Depends、clear 是不是提前执行了。
- 假依赖返回结构要和真的一致，否则测的是假象。
