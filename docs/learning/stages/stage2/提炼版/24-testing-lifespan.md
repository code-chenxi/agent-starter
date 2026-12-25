# 测试 lifespan

清单：[阶段2 24-testing-lifespan](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/testing-lifespan/（MIT 许可）

## 本节目标

- 能解释 with 与裸用 TestClient 的区别
- 能写启动可用、关闭释放、启动失败三类断言
- 知道异步测试里 lifespan 要手动触发

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>



</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**`with TestClient(app)` 才触发 lifespan；想测启动/关闭逻辑，就把断言放在 with 内外对比。**

- 症状记忆：接口报 app.state 没属性、缓存为空，先查测试有没有进 with，别先怀疑业务代码。
- 只断言启动不断言关闭，连接泄漏没人发现；started/stopped 计数要成对断言。
- 异步测试（26）里 lifespan 不自动触发，症状和裸 TestClient 一模一样。
