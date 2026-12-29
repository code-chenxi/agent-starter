# FastAPI 15 分钟入门视频总结

- 视频：[Python FastAPI Tutorial: Build a REST API in 15 Minutes](https://www.youtube.com/watch?v=iWS9ogMPOI0)（pixegami，YouTube）
- 整理日期：2026-12-29
- 一句话：15 分钟用一个待办清单应用，把 FastAPI 入门核心过一遍，适合学阶段 1 之前先看一遍当预告。
- 截图说明：用 ffmpeg 场景检测（2fps 采样、scene 阈值 0.08）提取每次画面/代码屏切换后的稳定帧，感知哈希去重后共 70 张，1080p 全画面不裁剪，按时间顺序排列在各章节内。


## 00:00 为什么用 FastAPI

FastAPI 是专为构建 API 应用设计的 Python Web 框架，作者总结三个卖点：**易学**（写法直观）、**开发快**（自带很多好用的抽象）、**默认异步**（性能在 Python 框架里靠前）。因此它是做 Python 后端的稳妥选择。本视频目标：安装 FastAPI、建第一个应用、看它自带的交互式文档。

![00:00 00:00 为什么用 FastAPI](images/01-0000.jpg)

*图：00:00 00:00 为什么用 FastAPI*

![00:18 00:00 为什么用 FastAPI](images/02-0018.jpg)

*图：00:18 00:00 为什么用 FastAPI*

![00:32 00:00 为什么用 FastAPI](images/03-0032.jpg)

*图：00:32 00:00 为什么用 FastAPI*

![00:38 00:00 为什么用 FastAPI](images/04-0038.jpg)

*图：00:38 00:00 为什么用 FastAPI*

![00:40 00:00 为什么用 FastAPI](images/05-0040.jpg)

*图：00:40 00:00 为什么用 FastAPI*

![00:42 00:00 为什么用 FastAPI](images/06-0042.jpg)

*图：00:42 00:00 为什么用 FastAPI*

![00:45 00:00 为什么用 FastAPI](images/07-0045.jpg)

*图：00:45 00:00 为什么用 FastAPI*

![00:46 00:00 为什么用 FastAPI](images/08-0046.jpg)

*图：00:46 00:00 为什么用 FastAPI*

## 00:49 安装与启动

安装两个包：`fastapi` 本体和 `uvicorn` 服务器（用来运行/测试应用）。新建项目目录，在编辑器里建 `main.py`：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"Hello": "World"}
```

`@app.get("/")` 是装饰器，声明「GET 请求访问根路径 `/` 时调用下面这个函数」，返回值字典会自动转成 JSON。启动命令（视频旧写法）：

```bash
uvicorn main:app --reload
```

`main` 是文件名，`app` 是文件里的 FastAPI 对象，`--reload` 表示改代码自动重启。浏览器打开 `http://127.0.0.1:8000` 能看到 `{"Hello":"World"}`，第一个接口就通了。

![00:49 00:49 安装与启动](images/09-0049.jpg)

*图：00:49 00:49 安装与启动*

![01:02 00:49 安装与启动](images/10-0102.jpg)

*图：01:02 00:49 安装与启动*

![01:03 00:49 安装与启动](images/11-0103.jpg)

*图：01:03 00:49 安装与启动*

![01:06 00:49 安装与启动](images/12-0106.jpg)

*图：01:06 00:49 安装与启动*

![01:37 00:49 安装与启动](images/13-0137.jpg)

*图：01:37 00:49 安装与启动*

![02:00 00:49 安装与启动](images/14-0200.jpg)

*图：02:00 00:49 安装与启动*

![02:21 00:49 安装与启动](images/15-0221.jpg)

*图：02:21 00:49 安装与启动*

## 02:22 GET / POST 路由：待办清单

路由就是应用要响应的不同 URL。做待办清单需要「添加」和「查看」两类路由。先在内存里放一个空列表存待办项：

```python
items = []

@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items

@app.get("/items/{item_id}")
def get_item(item_id: int):
    return items[item_id]
```

- POST `/items` 先用查询参数传 item（`curl -X POST "http://127.0.0.1:8000/items?item=apple"`），把 item 加进列表并返回整个列表，方便看结果。
- GET `/items/{item_id}` 里花括号是**路径参数**：访问 `/items/0`、`/items/1`，数字就变成函数参数 `item_id`。给参数标 `int` 类型，FastAPI 会自动把 URL 里的字符串转成整数。
- **踩坑点**：`--reload` 热重载每次改代码都会重启进程，内存列表 `items` 被重置为空。测 GET 之前要先重新 POST 添加，否则取不到。

![02:37 02:22 GET / POST 路由：待办清单](images/16-0237.jpg)

*图：02:37 02:22 GET / POST 路由：待办清单*

![03:14 02:22 GET / POST 路由：待办清单](images/17-0314.jpg)

*图：03:14 02:22 GET / POST 路由：待办清单*

![03:41 02:22 GET / POST 路由：待办清单](images/18-0341.jpg)

*图：03:41 02:22 GET / POST 路由：待办清单*

![04:22 02:22 GET / POST 路由：待办清单](images/19-0422.jpg)

*图：04:22 02:22 GET / POST 路由：待办清单*

![04:42 02:22 GET / POST 路由：待办清单](images/20-0442.jpg)

*图：04:42 02:22 GET / POST 路由：待办清单*

![05:02 02:22 GET / POST 路由：待办清单](images/21-0502.jpg)

*图：05:02 02:22 GET / POST 路由：待办清单*

## 05:27 错误处理：500 改 404

取一个不存在的下标（如 `/items/3` 而列表只有 2 项）会抛异常，返回 500 Internal Server Error，对用户毫无信息量。正确做法是抛带状态码的 `HTTPException`：

```python
from fastapi import FastAPI, HTTPException

@app.get("/items/{item_id}")
def get_item(item_id: int):
    if item_id < len(items):
        return items[item_id]
    raise HTTPException(status_code=404, detail="Item not found")
```

404 是「资源不存在」的通用 HTTP 状态码，`detail` 补充说明原因。改完再请求不存在的项，返回的就是清晰的 404 + 详情，而不是 500。

![05:27 05:27 错误处理：500 改 404](images/22-0527.jpg)

*图：05:27 05:27 错误处理：500 改 404*

![05:32 05:27 错误处理：500 改 404](images/23-0532.jpg)

*图：05:32 05:27 错误处理：500 改 404*

![05:41 05:27 错误处理：500 改 404](images/24-0541.jpg)

*图：05:41 05:27 错误处理：500 改 404*

![05:59 05:27 错误处理：500 改 404](images/25-0559.jpg)

*图：05:59 05:27 错误处理：500 改 404*

![06:00 05:27 错误处理：500 改 404](images/26-0600.jpg)

*图：06:00 05:27 错误处理：500 改 404*

![06:04 05:27 错误处理：500 改 404](images/27-0604.jpg)

*图：06:04 05:27 错误处理：500 改 404*

![06:06 05:27 错误处理：500 改 404](images/28-0606.jpg)

*图：06:06 05:27 错误处理：500 改 404*

![06:08 05:27 错误处理：500 改 404](images/29-0608.jpg)

*图：06:08 05:27 错误处理：500 改 404*

![06:39 05:27 错误处理：500 改 404](images/30-0639.jpg)

*图：06:39 05:27 错误处理：500 改 404*

## 06:48 参数与 Pydantic 模型

先看查询参数：列表接口加 `limit` 参数控制返回条数，带默认值：

```python
@app.get("/items")
def list_items(limit: int = 10):
    return items[:limit]
```

URL 里传的都是字符串，标了 `int` 后 FastAPI 自动转换；不传就用默认值 10。注意同一个路径 `/items`，POST 和 GET 是两个不同路由，靠请求方法区分。

待办项不该只是字符串，用 **Pydantic 模型**定义结构并自带校验：

```python
from pydantic import BaseModel

class Item(BaseModel):
    text: str = None
    is_done: bool = False
```

把 POST 的参数从 `item: str` 换成 `item: Item` 后，数据不再走查询参数，而是走 **JSON 请求体**：

```bash
curl -X POST http://127.0.0.1:8000/items -H "Content-Type: application/json" -d '{"text": "apple"}'
```

返回的是符合模型的对象，`is_done` 没传就用默认值 `false`。把 `text` 的默认值删掉让它必填后，传错字段名（如 `title`）会直接校验失败报错——这就是 Pydantic 校验的价值：入参结构在进函数之前就被把关，文档和 IDE 补全也跟着受益。

![06:48 06:48 参数与 Pydantic 模型](images/31-0648.jpg)

*图：06:48 06:48 参数与 Pydantic 模型*

![06:57 06:48 参数与 Pydantic 模型](images/32-0657.jpg)

*图：06:57 06:48 参数与 Pydantic 模型*

![07:27 06:48 参数与 Pydantic 模型](images/33-0727.jpg)

*图：07:27 06:48 参数与 Pydantic 模型*

![07:30 06:48 参数与 Pydantic 模型](images/34-0730.jpg)

*图：07:30 06:48 参数与 Pydantic 模型*

![07:51 06:48 参数与 Pydantic 模型](images/35-0751.jpg)

*图：07:51 06:48 参数与 Pydantic 模型*

![08:03 06:48 参数与 Pydantic 模型](images/36-0803.jpg)

*图：08:03 06:48 参数与 Pydantic 模型*

![08:07 06:48 参数与 Pydantic 模型](images/37-0807.jpg)

*图：08:07 06:48 参数与 Pydantic 模型*

![08:18 06:48 参数与 Pydantic 模型](images/38-0818.jpg)

*图：08:18 06:48 参数与 Pydantic 模型*

![08:20 06:48 参数与 Pydantic 模型](images/39-0820.jpg)

*图：08:20 06:48 参数与 Pydantic 模型*

![09:19 06:48 参数与 Pydantic 模型](images/40-0919.jpg)

*图：09:19 06:48 参数与 Pydantic 模型*

![09:27 06:48 参数与 Pydantic 模型](images/41-0927.jpg)

*图：09:27 06:48 参数与 Pydantic 模型*

![09:36 06:48 参数与 Pydantic 模型](images/42-0936.jpg)

*图：09:36 06:48 参数与 Pydantic 模型*

![09:50 06:48 参数与 Pydantic 模型](images/43-0950.jpg)

*图：09:50 06:48 参数与 Pydantic 模型*

![09:57 06:48 参数与 Pydantic 模型](images/44-0957.jpg)

*图：09:57 06:48 参数与 Pydantic 模型*

![09:59 06:48 参数与 Pydantic 模型](images/45-0959.jpg)

*图：09:59 06:48 参数与 Pydantic 模型*

![10:07 06:48 参数与 Pydantic 模型](images/46-1007.jpg)

*图：10:07 06:48 参数与 Pydantic 模型*

![10:17 06:48 参数与 Pydantic 模型](images/47-1017.jpg)

*图：10:17 06:48 参数与 Pydantic 模型*

![10:33 06:48 参数与 Pydantic 模型](images/48-1033.jpg)

*图：10:33 06:48 参数与 Pydantic 模型*

## 10:38 响应模型

请求能建模，响应也能。给装饰器加 `response_model` 声明返回结构：

```python
@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int):
    ...

@app.get("/items", response_model=list[Item])
def list_items(limit: int = 10):
    ...
```

这样接口的响应结构被固定下来，前端（React/Next.js 等）对接时有明确契约可依，不用猜字段。

![10:38 10:38 响应模型](images/49-1038.jpg)

*图：10:38 10:38 响应模型*

![10:46 10:38 响应模型](images/50-1046.jpg)

*图：10:46 10:38 响应模型*

## 11:42 交互式文档

FastAPI 自带交互式文档，启动后直接访问：

- `/docs`：Swagger UI，列出所有接口和方法，点开能看参数；点 **Try it out** 改请求体、点 Execute 就能真发请求，下方同时给出等价 curl 命令和响应体，不用在终端敲命令。
- `/redoc`：ReDoc 版文档，内容相同，排版不同，用哪个看喜好。
- `/openapi.json`：完整的 API schema JSON，含所有路径、参数 schema 和响应定义，可导出用来生成文档或前端客户端代码。

![11:41 11:42 交互式文档](images/51-1141.jpg)

*图：11:41 11:42 交互式文档*

![11:59 11:42 交互式文档](images/52-1159.jpg)

*图：11:59 11:42 交互式文档*

![12:07 11:42 交互式文档](images/53-1207.jpg)

*图：12:07 11:42 交互式文档*

![12:22 11:42 交互式文档](images/54-1222.jpg)

*图：12:22 11:42 交互式文档*

![12:24 11:42 交互式文档](images/55-1224.jpg)

*图：12:24 11:42 交互式文档*

![12:27 11:42 交互式文档](images/56-1227.jpg)

*图：12:27 11:42 交互式文档*

![12:29 11:42 交互式文档](images/57-1229.jpg)

*图：12:29 11:42 交互式文档*

![12:36 11:42 交互式文档](images/58-1236.jpg)

*图：12:36 11:42 交互式文档*

![12:36 11:42 交互式文档](images/59-1236.jpg)

*图：12:36 11:42 交互式文档*

![12:40 11:42 交互式文档](images/60-1240.jpg)

*图：12:40 11:42 交互式文档*

![12:42 11:42 交互式文档](images/61-1242.jpg)

*图：12:42 11:42 交互式文档*

![12:44 11:42 交互式文档](images/62-1244.jpg)

*图：12:44 11:42 交互式文档*

![12:45 11:42 交互式文档](images/63-1245.jpg)

*图：12:45 11:42 交互式文档*

![12:49 11:42 交互式文档](images/65-1249.jpg)

*图：12:49 11:42 交互式文档*

![12:54 11:42 交互式文档](images/66-1254.jpg)

*图：12:54 11:42 交互式文档*

![13:03 11:42 交互式文档](images/67-1303.jpg)

*图：13:03 11:42 交互式文档*

![13:07 11:42 交互式文档](images/68-1307.jpg)

*图：13:07 11:42 交互式文档*

## 13:31 FastAPI vs Flask / Django

作者对比：FastAPI 默认异步、并发处理强，路由/响应模型/校验/抛 HTTP 异常的写法都极简；Flask 历史久、生态和社区资源更成熟，但做同样的事更繁琐；Django 是重型全栈框架，轻量后端选 FastAPI 更合适。

![13:31 13:31 FastAPI vs Flask / Django](images/69-1331.jpg)

*图：13:31 13:31 FastAPI vs Flask / Django*

## 结尾：下一步学什么

作者建议的进阶方向：接数据库（SQL）、用户系统与 JWT 认证保护接口、部署上线（他另有一期部署到 AWS 的视频）。

![14:36 结尾：下一步学什么](images/70-1436.jpg)

*图：14:36 结尾：下一步学什么*

![15:13 结尾：下一步学什么](images/71-1513.jpg)

*图：15:13 结尾：下一步学什么*

## 与阶段 1 的对应

| 视频内容 | 阶段 1 文档 |
|---|---|
| 安装启动、第一个接口、交互文档 | 01-first-steps |
| 路径参数 `/items/{item_id}` | 02-path-params |
| 查询参数 `limit` | 03-query-params |
| Pydantic 请求体模型 | 04-body、09-body-fields |
| 响应模型 `response_model` | 17-response-model |
| HTTPException 错误处理 | 24-handling-errors |

## 过时点提醒

- 视频用 `uvicorn main:app --reload` 启动，现在用 `uv run fastapi dev`（ai-lab 里要带每节 `main.py` 路径）。
- 视频里 POST 先用查询参数传数据只是演示，正式写法是后面 Pydantic JSON body 那种。
