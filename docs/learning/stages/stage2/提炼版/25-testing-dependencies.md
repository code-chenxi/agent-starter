# 测试依赖覆盖 ⭐

清单：[阶段2 25-testing-dependencies](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/testing-dependencies/（MIT 许可）

## 本节目标

- 能默写覆盖+清理并解释 key 必须是函数对象
- 能设计成功/失败/记录调用三类假依赖
- 能说出本项目 /agent 的重构步骤与四种假模型测试

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>



</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**测试时用 `app.dependency_overrides[原依赖] = 假依赖` 把真模型/真数据库换掉，测完清掉。**

- 覆盖没生效先查三件事：key 是不是同一个函数对象、接口是不是真走 Depends、clear 是不是提前执行了。
- 假依赖返回结构要和真的一致，否则测的是假象。
