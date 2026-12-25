# 子应用挂载

清单：[阶段2 17-sub-applications](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/sub-applications/（MIT 许可）

## 本节目标

- 能 mount 子应用并访问其文档
- 分清 Router 与 mount
- 知道中间件不共享

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **mount 前缀隔离**：子应用路由自动带前缀，内部路径不用写前缀
- **文档各一份**：主应用 /docs 只含自己的路由，子应用有自己的 /子路径/docs
- **适合拼装老服务**：把旧 Flask/WSGI 或独立模块挂进来渐进迁移
- **中间件不共享**：子应用有自己的中间件栈，主应用的不会自动罩住它
- **依赖与状态隔离**：app.state 各一份，共享资源要显式传递
- **与 APIRouter 区别**：同项目拆模块用 Router；独立应用拼装才用 mount

</details>

## 最小示例

```python
sub = FastAPI()
@sub.get('/ping')
def ping(): return {'sub': True}

app.mount('/api/v1', sub)
```

完整可运行示例：`examples/stage2/17_sub_applications.py`

## 项目对照（agent-starter）

对照 agent-starter：将来车联网模拟服务与 Agent 服务同进程演示时，可把模拟服务 mount 到 /vehicle；日常拆模块仍用 APIRouter，别滥用子应用。

## 一问一答（自测题）

**问**：子应用文档在哪？

<details><summary>看答案</summary>
挂载前缀下的 /docs。
</details>

**问**：同项目拆模块用什么？

<details><summary>看答案</summary>
APIRouter。
</details>

**问**：主应用中间件罩子应用吗？

<details><summary>看答案</summary>
不，各自独立。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

app.mount 把另一个 FastAPI（或任意 ASGI）应用挂到路径前缀下：多服务拼一个进程，文档与路由各自独立。

- 同项目拆模块误用 mount，文档碎成多份
- 以为主应用中间件罩住子应用
