# 测试 lifespan

清单：[阶段2 24-testing-lifespan](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/testing-lifespan/（MIT 许可）

## 本节目标

- 能解释 with 与裸用 TestClient 的区别
- 能写启动可用、关闭释放、启动失败三类断言
- 知道异步测试里 lifespan 要手动触发

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **裸 `TestClient(app)` 不跑 lifespan**：启动时建的资源不存在，接口取 `app.state` 会报错或拿到空。
- 进 `with` = startup 已执行；出 `with` = shutdown 已执行。用计数器/标志位断言各跑一次。
- 测启动失败：让 lifespan 里抛错，断言进 with 时抛异常，而不是接口悄悄 500。
- 每个测试新建 app 或重置状态，避免上个测试的 state 残留污染。
- 异步测试里 lifespan 不随 httpx.AsyncClient 自动触发，要手动跑（见 26-async-tests）。

</details>

## 最小示例

```python
with TestClient(app) as client:   # startup 已跑
    assert client.get("/tools").json()["tools"]
# shutdown 已跑，可断言资源释放
```

## 项目对照（agent-starter）

接真模型后，`/health` 应反映 lifespan 里建好的客户端是否就绪。测试写法：with 内断言 health 正常、出 with 后断言客户端已关闭。示例演示了裸用与 with 的差别：裸用时 cache 为空、started=0，with 内才有数据。

## 一问一答（自测题）

**问**：为什么裸 TestClient 测不出 lifespan 问题？
2. 怎么测「启动失败应用不该起来」？
3. 多个测试共用一个 app 有什么风险？

<details><summary>看答案</summary>
1. 它不发 lifespan 事件，启动/关闭代码根本没执行。
2. 让 lifespan 抛错，断言进入 with 时抛异常。
3. app.state 等残留状态跨测试污染，出现顺序依赖的假失败/假通过。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**`with TestClient(app)` 才触发 lifespan；想测启动/关闭逻辑，就把断言放在 with 内外对比。**

- 症状记忆：接口报 app.state 没属性、缓存为空，先查测试有没有进 with，别先怀疑业务代码。
- 只断言启动不断言关闭，连接泄漏没人发现；started/stopped 计数要成对断言。
- 异步测试（26）里 lifespan 不自动触发，症状和裸 TestClient 一模一样。
