# 子应用挂载（清单 阶段2 17-sub-applications）

> 官方：https://fastapi.tiangolo.com/advanced/sub-applications/

## 一句话

app.mount 把另一个 FastAPI（或任意 ASGI）应用挂到路径前缀下：多服务拼一个进程，文档与路由各自独立。

## 核心要点

- **mount 前缀隔离**：子应用路由自动带前缀，内部路径不用写前缀
- **文档各一份**：主应用 /docs 只含自己的路由，子应用有自己的 /子路径/docs
- **适合拼装老服务**：把旧 Flask/WSGI 或独立模块挂进来渐进迁移
- **中间件不共享**：子应用有自己的中间件栈，主应用的不会自动罩住它
- **依赖与状态隔离**：app.state 各一份，共享资源要显式传递
- **与 APIRouter 区别**：同项目拆模块用 Router；独立应用拼装才用 mount

## 项目对照

对照 agent-starter：将来车联网模拟服务与 Agent 服务同进程演示时，可把模拟服务 mount 到 /vehicle；日常拆模块仍用 APIRouter，别滥用子应用。

## 最小示例

```python
sub = FastAPI()
@sub.get('/ping')
def ping(): return {'sub': True}

app.mount('/api/v1', sub)
```

完整可运行示例：`examples/stage2/17_sub_applications.py`

## 易错提醒

- 同项目拆模块误用 mount，文档碎成多份
- 以为主应用中间件罩住子应用

## 自测题

1. 子应用文档在哪？
   <details><summary>答案</summary>挂载前缀下的 /docs。</details>
2. 同项目拆模块用什么？
   <details><summary>答案</summary>APIRouter。</details>
3. 主应用中间件罩子应用吗？
   <details><summary>答案</summary>不，各自独立。</details>
