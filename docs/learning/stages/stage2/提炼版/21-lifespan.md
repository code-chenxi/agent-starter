# 生命周期事件 lifespan ⭐

清单：[阶段2 21-lifespan](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/lifespan/（MIT 许可）

## 本节目标

- 能默写 lifespan 骨架并解释 yield 前后时机
- 能区分 lifespan 与 yield 依赖的粒度
- 能说出本项目接真模型时哪些东西进 lifespan、哪些不进

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>



</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**应用启动时建一次、关闭时释放一次的资源（连接池、模型客户端、缓存），放在 lifespan 里，不要每次请求重建。**
