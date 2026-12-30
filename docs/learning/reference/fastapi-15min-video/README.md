# FastAPI 15 分钟入门视频总结

<details class="fold-list">
<summary>视频信息与读法</summary>

- 视频：[Python FastAPI Tutorial: Build a REST API in 15 Minutes](https://www.youtube.com/watch?v=iWS9ogMPOI0)（pixegami，YouTube）
- 整理日期：2026-12-29，2026-12-30 按学习线路重构章节
- 一句话：15 分钟用一个待办清单应用，把 FastAPI 入门核心过一遍，适合学阶段 1 之前先看一遍当预告。
- 读法：按学习线路分章（安装→第一个接口→路由→参数→模型→文档），不是按播放时间流水账；共 85 张截图归到对应章节，每张图下方有图标题，标题下小字是视频时间戳，再往下写清画面内容（代码/命令/页面文字转录），方便回原片定位。

</details>

<details class="fold-list">
<summary>学习线路</summary>

- 导览：为什么用 FastAPI
- 1. 安装与启动
- 2. 第一个接口：根路径
- 3. 路由与 POST：往清单里加东西
- 4. 路径参数：按 id 取单项
- 5. 错误处理：500 改 404
- 6. 查询参数：limit 控制条数
- 7. 请求体与 Pydantic 模型校验
- 8. 响应模型 response_model
- 9. 自动文档 /docs：Swagger UI
- 10. ReDoc 文档
- 11. openapi.json：文档的源头
- 12. FastAPI vs Flask / Django
- 13. 小结：下一步学什么

</details>

## 导览：为什么用 FastAPI

![讲者开场：用 FastAPI 建 API 应用](images/01-0000.jpg)

<small>视频 00:00</small>

讲者真人出镜开场，介绍本期要用 FastAPI 建一个 API 应用。画面无字幕、PPT 或代码。

![FastAPI 三个好处：易学、开发快、性能高](images/02-0018.jpg)

<small>视频 00:18</small>

PPT 列出 FastAPI 三个好处，讲者逐条讲：易学、开发快、性能高（默认异步）。

```text
✅ BENEFITS

👉 Easy To Learn
👉 Fast Development
👉 High Performance
```

![FastAPI 专为构建 API 设计](images/03-0032.jpg)

<small>视频 00:32</small>

讲者继续真人出镜，说明 FastAPI 是专为构建 API 设计的框架、性能在 Python 框架里靠前。画面无文字。

![预告：uvicorn 启动命令](images/04-0038.jpg)

<small>视频 00:38</small>

预告画面：终端里输入启动命令（还没执行）。这是后面会用到的 uvicorn 启动方式。

```bash
uvicorn main:app --reload
```

![预告：main.py 成品代码三个接口](images/05-0040.jpg)

<small>视频 00:40</small>

预告画面：VS Code 里的 `main.py` 成品代码，三个接口已经写好——根路径、POST 添加、GET 按 id 取并抛 404。最后一行被讲者小窗遮住尾部。

```python
@app.get("/")
def root():
    return {"Hello": "World"}



@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items



@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    if item_id < len(items):
        return items[item_id]
    else:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not f...
```

![预告：Swagger UI 自动文档](images/06-0042.jpg)

<small>视频 00:42</small>

预告画面：浏览器打开 `127.0.0.1:8000/docs` 的 Swagger UI，自动列出四个接口和 Schemas，鼠标停在第二个 GET 上。

```text
FastAPI  0.1.0  OAS3
/openapi.json

default

GET   /                  Root
GET   /items             List Items
POST  /items             Create Item
GET   /items/{item_id}   Get Item

Schemas
HTTPValidationError  >
Item                 >
ValidationError      >
```

![本期目标：安装、建应用、看交互文档](images/07-0045.jpg)

<small>视频 00:45</small>

讲者真人出镜收尾开场，说本期目标：安装 FastAPI、建第一个应用、看自带交互文档。画面无文字。

![频道片头过场](images/08-0046.jpg)

<small>视频 00:46</small>

频道片头过场：黑底粉紫折纸 Logo + `pixegami` 字样，无讲解内容。

## 1. 安装与启动

![安装命令：fastapi 与 uvicorn](images/09-0049.jpg)

<small>视频 00:49</small>

PPT 示意安装命令：装 FastAPI 本体和 uvicorn 服务器两个包。

```bash
pip install fastapi
pip install uvicorn
```

![终端输入安装命令](images/10-0102.jpg)

<small>视频 01:02</small>

终端实操：在 `fastapi-tutorial` 项目目录输入安装命令（尚未执行出输出）。

```bash
→ pip install fastapi
```

![安装输出：依赖早已装好](images/11-0103.jpg)

<small>视频 01:03</small>

安装输出：`Requirement already satisfied` 一串，说明 fastapi 0.94.0 及依赖 starlette、pydantic 1.10.5 等早已装好，所以没有真下载。

## 2. 第一个接口：根路径

![新建空白 main.py](images/12-0106.jpg)

<small>视频 01:06</small>

VS Code 新建空白 `main.py`，光标在第 2 行，还没写代码。左侧 Explorer 有 `__pycache__`、`.git`、`.gitignore`、`main.py`、`README.md`。

![第一个应用写完：根路径路由](images/12a-0120.jpg)

<small>视频 01:20</small>

补截 01:20：`main.py` 第一个应用写完，导入 FastAPI、创建 `app`、根路径路由返回字典，`@app.get("/")` 一行被选中讲解。

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def root():
    return {"Hello": "World"}
```

![终端清屏，准备启动](images/13-0137.jpg)

<small>视频 01:37</small>

终端清屏后只剩提示符，准备输入启动命令。画面无命令输出。

![uvicorn 启动完整输出](images/13a-0158.jpg)

<small>视频 01:58</small>

补截 01:58：终端执行启动命令后的完整输出，uvicorn 在 127.0.0.1:8000 运行、热重载进程启动、应用启动完成。

```bash
→ uvicorn main:app --reload
INFO:     Will watch for changes in these directories: ['/Users/pixegami/tutorials/fastapi-tutorial']
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [27822] using StatReload
INFO:     Started server process [27824]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

![浏览器访问根路径返回 JSON](images/14-0200.jpg)

<small>视频 02:00</small>

浏览器访问 `127.0.0.1:8000`，页面以 JSON 显示根路径返回值，第一个接口通了。

```json
{
    "Hello": "World"
}
```

## 3. 路由与 POST：往清单里加东西

![章节页：创建路由](images/15-0221.jpg)

<small>视频 02:21</small>

章节标题页：`CREATING ROUTES`（创建路由），进入加路由一节。

![最小应用：根路径 GET 路由](images/16-0237.jpg)

<small>视频 02:37</small>

`main.py` 最小应用写好：导入 FastAPI、创建 `app`、根路径 GET 路由返回字典。

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def root():
    return {"Hello": "World"}
```

![POST 路由刚写好，app.post 签名提示](images/16a-0254.jpg)

<small>视频 02:54</small>

补截 02:54：POST 路由刚写好，编辑器悬停提示展开 `app.post` 的完整签名（path、response_model、status_code、tags 等参数）；此时函数最后一行还是 `return item`（只返回单个 item，后面才改成返回整个列表）。

```python
@app.post("/items")
def create_item(item: str):
    items.append(item)
    return item
```

![curl 向 /items 发 POST](images/17-0314.jpg)

<small>视频 03:14</small>

终端用 curl 向 `/items` 发 POST，item 用查询参数传 `item=apple`，画面还没显示响应。

```bash
→ curl -X POST -H "Content-Type: application/json" 'http://127.0.0.1:8000/items?item=apple'
```

![curl POST 响应：列表已有 apple](images/17a-0328.jpg)

<small>视频 03:28</small>

补截 03:28：curl POST 执行后的响应，列表里已有第一个待办项 apple。

```bash
→ curl -X POST -H "Content-Type: application/json" 'http://127.0.0.1:8000/items?item=apple'
["apple"]
```

![POST 路由：追加到内存列表](images/18-0341.jpg)

<small>视频 03:41</small>

代码新增 POST 路由：把传入的 `item` 追加到内存列表 `items` 并返回整个列表。

```python
@app.get("/")
def root():
    return {"Hello": "World"}


@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items
```

![连续 POST 添加 apple、orange](images/19-0422.jpg)

<small>视频 04:22</small>

终端连续两次 POST 添加 apple、orange，响应列表逐步累积，验证数据存在内存列表里。

```bash
→ curl -X POST -H "Content-Type: application/json" 'http://127.0.0.1:8000/items?item=apple'
["apple"]

→ curl -X POST -H "Content-Type: application/json" 'http://127.0.0.1:8000/items?item=orange'
["apple", "orange"]
```

## 4. 路径参数：按 id 取单项

![三个路由同屏全貌](images/18a-0416.jpg)

<small>视频 04:16</small>

补截 04:16：三个路由同屏全貌——根路径、POST 添加、GET 按 `item_id` 取单项，内存列表 `items = []` 在顶部。

```python
items = []


@app.get("/")
def root():
    return {"Hello": "World"}


@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items


@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    item = items[item_id]
    return item
```

![路径参数 {item_id} 取单项](images/20-0442.jpg)

<small>视频 04:42</small>

代码新增按索引取单项的 GET 路由，花括号 `{item_id}` 是路径参数，标 `int` 自动转换类型。

```python
@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items


@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    item = items[item_id]
    return item
```

![按索引取 item 验证路径参数](images/21-0502.jpg)

<small>视频 05:02</small>

终端按索引取 item：`/items/0` 返回 apple、`/items/1` 返回 orange，路径参数生效。

```bash
→ curl -X GET http://127.0.0.1:8000/items/0
"apple"

→ curl -X GET http://127.0.0.1:8000/items/1
"orange"
```

## 5. 错误处理：500 改 404

![章节页：抛出错误](images/22-0527.jpg)

<small>视频 05:27</small>

章节标题页：`RAISING ERRORS`（抛出错误），进入错误处理一节。

![请求不存在索引返回 500](images/23-0532.jpg)

<small>视频 05:32</small>

终端请求不存在的索引 `/items/3`（列表只有 2 项），没做错误处理时直接返回 500 文本，对用户毫无信息量。

```bash
→ curl -X GET http://127.0.0.1:8000/items/3
Internal Server Error
```

![MDN HTTP 状态码总览](images/24-0541.jpg)

<small>视频 05:41</small>

浏览器打开 MDN 的 HTTP 状态码总览页，讲者介绍五大类状态码。

```text
HTTP response status codes
1. Informational responses (100 – 199)
2. Successful responses (200 – 299)
3. Redirection messages (300 – 399)
4. Client error responses (400 – 499)
5. Server error responses (500 – 599)
```

![MDN 客户端错误 400、401、402](images/25-0559.jpg)

<small>视频 05:59</small>

MDN 页滚动到 Client error responses 小节，展示 400 Bad Request、401 Unauthorized、402 Payment Required 的定义。讲者要找的是客户端错误类里的 404。

![MDN 滚到 404 Not Found](images/26-0600.jpg)

<small>视频 06:00</small>

MDN 页继续下滚，402、403 Forbidden 之后露出 404 Not Found 标题，定义被画面底部截断。

![404 定义：找不到请求的资源](images/27-0604.jpg)

<small>视频 06:04</small>

404 定义完整露出：服务器找不到请求的资源；API 里也表示接口存在但资源本身不存在。讲者选 404 表示 item 不存在。

```text
404 Not Found
The server cannot find the requested resource. In the browser, this means the URL
is not recognized. In an API, this can also mean that the endpoint is valid but the
resource itself does not exist.
```

![终端停在 Internal Server Error](images/28-0606.jpg)

<small>视频 06:06</small>

切回终端，仍停在 `/items/3` 返回 `Internal Server Error` 的画面，准备回代码里改。

![导入 HTTPException 改代码](images/29-0608.jpg)

<small>视频 06:08</small>

回 VS Code 改代码：第 1 行已导入 `HTTPException`，内存列表 `items = []` 和三个接口都在，`get_item` 下半部分被画面截断。

```python
from fastapi import FastAPI, HTTPException

app = FastAPI()


items = []


@app.get("/")
def root():
    return {"Hello": "World"}


@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items


@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    item = items[item_id]
```

![错误处理第一版：抛 404 写死 detail](images/29a-0632.jpg)

<small>视频 06:32</small>

补截 06:32：错误处理第一版写好，下标越界时抛 404，`detail` 先写死 `Item not found`（后面才改成带 id 的 f-string）。

```python
@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    if item_id < len(items):
        return items[item_id]
    else:
        raise HTTPException(status_code=404, detail="Item not found")
```

![再请求 /items/3 返回 404 JSON](images/30-0639.jpg)

<small>视频 06:39</small>

改完再请求 `/items/3`：不再是 Internal Server Error，返回带 detail 的 JSON，说明抛 `HTTPException(404, detail=...)` 生效。

```bash
→ curl -X GET http://127.0.0.1:8000/items/3
Internal Server Error

→ curl -X GET http://127.0.0.1:8000/items/3
{"detail":"Item 3 not found"}
```

![detail 改成 f-string 带 item_id](images/32a-0713.jpg)

<small>视频 07:13</small>

补截 07:13：`detail` 已改成 f-string 带上具体的 `item_id`，三个路由同屏。

```python
@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    if item_id < len(items):
        return items[item_id]
    else:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
```

## 6. 查询参数：limit 控制条数

![章节页：请求与路径参数](images/31-0648.jpg)

<small>视频 06:48</small>

章节标题页：`REQUEST & PATH PARAMETERS`（请求与路径参数）。

![代码现状：三个接口尚无列表接口](images/32-0657.jpg)

<small>视频 06:57</small>

代码现状：根路径、POST 添加、GET 按 id 取（带 404）三个接口，此时还没有 list 接口。

```python
@app.get("/")
def root():
    return {"Hello": "World"}


@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items


@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    if item_id < len(items):
        return items[item_id]
    else:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
```

![再 POST apple，列表累积 8 个](images/33-0727.jpg)

<small>视频 07:27</small>

终端再 POST 一次 `item=apple`，返回列表已有 8 个 apple——前面反复测试累积的内存数据。

![列表接口查询参数 limit 默认 10](images/34-0730.jpg)

<small>视频 07:30</small>

代码新增列表接口：查询参数 `limit: int = 10` 控制返回条数，标 int 自动把 URL 字符串转整数，不传用默认值 10。

```python
@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items


@app.get("/items")
def list_items(limit: int = 10):
    return items[0:limit]


@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    if item_id < len(items):
        return items[item_id]
    else:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
```

![再 POST apple 为测 limit 备数据](images/35-0751.jpg)

<small>视频 07:51</small>

终端再 POST `item=apple`，列表涨到 9 个 apple，为测 limit 准备数据。

![list_items 默认值写在函数签名里](images/36-0803.jpg)

<small>视频 08:03</small>

代码再次展示含 `limit` 的 `list_items`，光标停在空行，讲者强调默认值写在函数签名里。

![输入带 limit=3 的 GET 命令](images/37-0807.jpg)

<small>视频 08:07</small>

终端已输入带 `limit=3` 的 GET 命令，还没显示执行结果。

```bash
→ curl -X GET 'http://127.0.0.1:8000/items?limit=3'
```

![不带 limit 用默认值返回全部](images/38-0818.jpg)

<small>视频 08:18</small>

终端不带 limit 调用 `GET /items`，用默认值 10 返回全部 9 个 apple，输出被高亮选中。

```bash
→ curl -X GET 'http://127.0.0.1:8000/items'
["apple","apple","apple","apple","apple","apple","apple","apple","apple"]
```

## 7. 请求体与 Pydantic 模型校验

![代码全貌，引出模型定义结构](images/39-0820.jpg)

<small>视频 08:20</small>

代码全貌：根路径返回值 + POST/GET 列表/GET 单项三个 items 接口，最后一行尾部被讲者小窗遮挡。讲者由此引出：待办项不该只是字符串，要用模型定义结构。

![导入 BaseModel 做准备](images/39a-0850.jpg)

<small>视频 08:50</small>

补截 08:50：为请求体模型做准备，顶部新增 `from pydantic import BaseModel`，`HTTPException` 也已并入 FastAPI 导入行；下方已有 `list_items(limit: int = 10)` 查询参数路由。

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()


items = []
```

![Item 模型定义完成](images/39b-0902.jpg)

<small>视频 09:02</small>

补截 09:02：`Item` 模型定义完成，两个字段带默认值，之后 POST 改收这个模型。

```python
class Item(BaseModel):
    text: str = None
    is_done: bool = False
```

![旧传法 POST item=apple 待演示失效](images/40-0919.jpg)

<small>视频 09:19</small>

终端已输入 POST `item=apple` 的 curl 命令，尚未显示输出，准备演示改模型后旧传法失效。

![create_item 改收 Item 模型](images/41-0927.jpg)

<small>视频 09:27</small>

代码已升级：`create_item(item: Item)` 接收 Pydantic 模型，`get_item` 返回类型也改成 `Item`。

```python
items = []


@app.get("/")
def root():
    return {"Hello": "World"}


@app.post("/items")
def create_item(item: Item):
    items.append(item)
    return items


@app.get("/items")
def list_items(limit: int = 10):
    return items[0:limit]


@app.get("/items/{item_id}")
def get_item(item_id: int) -> Item:
    if item_id < len(items):
```

![查询参数传法校验失败，改 JSON body](images/42-0936.jpg)

<small>视频 09:36</small>

终端对比：还用查询参数传 item 直接校验失败（缺 body）；改用 `-d` 发 JSON body 的命令已输入待执行。

```bash
→ curl -X POST -H "Content-Type: application/json" 'http://127.0.0.1:8000/items?item=apple'
{"detail":[{"loc":["body"],"msg":"field required","type":"value_error.missing"}]}

→ curl -X POST -H "Content-Type: application/json" -d '{"text":"apple"}' 'http://127.0.0.1:8000/items'
```

![JSON body POST 成功补默认值](images/43-0950.jpg)

<small>视频 09:50</small>

JSON body 的 POST 成功：只传 `text`，返回对象自动补上 `is_done: false` 默认值。

```bash
→ curl -X POST -H "Content-Type: application/json" -d '{"text":"apple"}' 'http://127.0.0.1:8000/items'
[{"text":"apple","is_done":false}]
```

![回代码讲 create_item](images/44-0957.jpg)

<small>视频 09:57</small>

回代码讲 `create_item`，与 41 号图相同。Explorer 里多了两个误生成的文件名条目 `{'item':'apple'}` 等（标记 U），是之前 curl 引号没处理好产生的。

![强调 is_done 默认值自动填上](images/45-0959.jpg)

<small>视频 09:59</small>

终端同一条成功命令与输出，光标停在 `is_done` 处，强调默认值被自动填上。

![Item 模型字段与默认值](images/46-1007.jpg)

<small>视频 10:07</small>

滚动到文件顶部看模型定义：`Item` 继承 `BaseModel`，`text` 带 `= None` 默认、`is_done` 默认 False。

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()


class Item(BaseModel):
    text: str = None
    is_done: bool = False


items = []
```

![终端清屏准备下一条命令](images/47-1017.jpg)

<small>视频 10:17</small>

终端清屏，只剩空提示符，准备下一条命令。画面无命令输出。

![传错字段名 title 的校验错误](images/47a-1029.jpg)

<small>视频 10:29</small>

补截 10:29：故意传错字段名 `title`（模型要的是 `text`），FastAPI 自动返回校验错误，指出 body 里 `text` 字段缺失。

```bash
→ curl -X POST -H "Content-Type: application/json" -d '{"title":"apple"}' 'http://127.0.0.1:8000/items'
{"detail":[{"loc":["body","text"],"msg":"field required","type":"value_error.missing"}]}
```

![text 改必填字段](images/48-1033.jpg)

<small>视频 10:33</small>

模型改动：删掉 `text` 的 `= None`，`text: str` 变必填字段，为演示校验失败做准备。

```python
class Item(BaseModel):
    text: str
    is_done: bool = False
```

## 8. 响应模型 response_model

![章节页：响应模型](images/49-1038.jpg)

<small>视频 10:38</small>

章节标题页：`RESPONSE MODELS`（响应模型）。

![响应同样能用模型声明](images/50-1046.jpg)

<small>视频 10:46</small>

响应模型一节开头回到代码，`Item.text` 又显示 `text: str = None`，光标在 `items = []`。讲者说明请求能建模、响应同样能用同一模型声明。

![加响应模型前的代码全貌](images/50a-1056.jpg)

<small>视频 10:56</small>

补截 10:56：加响应模型之前的代码全貌，POST 收 `Item`、`list_items` 切片返回、`get_item` 返回标注 `-> Item`。

```python
@app.post("/items")
def create_item(item: Item):
    items.append(item)
    return items


@app.get("/items")
def list_items(limit: int = 10):
    return items[0:limit]


@app.get("/items/{item_id}")
def get_item(item_id: int) -> Item:
    if item_id < len(items):
        return items[item_id]
    else:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
```

![单项 GET 加 response_model=Item](images/50b-1113.jpg)

<small>视频 11:13</small>

补截 11:13：先给单项 GET 加上 `response_model=Item`，列表 GET 还没加。

```python
@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int) -> Item:
```

![列表 GET 加 response_model 为 Item 列表](images/50c-1128.jpg)

<small>视频 11:28</small>

补截 11:28：列表 GET 也加上 `response_model=list[Item]`，两个 GET 的响应模型都声明完（最后一行尾部被讲者小窗遮住）。

```python
@app.get("/items", response_model=list[Item])
def list_items(limit: int = 10):
    return items[0:limit]


@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int) -> Item:
```

## 9. 自动文档 /docs：Swagger UI

![章节页：交互式文档](images/51-1141.jpg)

<small>视频 11:41</small>

章节标题页：`INTERACTIVE DOCUMENTATION`（交互式文档）。

![curl 传错字段名校验错误](images/52-1159.jpg)

<small>视频 11:59</small>

终端用 curl 只传 `title`（字段名写错），返回缺少必填 `text` 的校验错误。讲者借此说：终端敲 curl 麻烦，引出交互文档。

```bash
→ curl -X POST -H "Content-Type: application/json" -d '{"title":"apple"}' 'http://127.0.0.1:8000/items'
{"detail":[{"loc":["body","text"],"msg":"field required","type":"value_error.missing"}]}
```

![Swagger UI 列出全部接口](images/53-1207.jpg)

<small>视频 12:07</small>

浏览器打开 `127.0.0.1:8000/docs`，Swagger UI 自动列出全部 4 个接口和 3 个 Schemas。

```text
FastAPI  0.1.0  OAS3
/openapi.json

default
GET   /                  Root
GET   /items             List Items
POST  /items             Create Item
GET   /items/{item_id}   Get Item

Schemas
HTTPValidationError  >
Item                 >
ValidationError      >
```

![展开 GET /items/{item_id} 详情](images/54-1222.jpg)

<small>视频 12:22</small>

展开 `GET /items/{item_id}` 详情：路径参数 `item_id` 必填整数、Try it out 按钮、200/422 响应说明，200 示例就是 Item 结构。

```text
Parameters                                  [Try it out]
Name        Description
item_id * required      [item_id          ]
integer
(path)

Responses
200     Successful Response                 No links
        Example Value | Schema
        {
          "text": "string",
          "is_done": false
        }
422     Validation Error                    No links
```

![Swagger UI 页首与完整接口列表](images/55-1224.jpg)

<small>视频 12:24</small>

同一展开状态页面上滚，露出页首标题和完整接口列表，鼠标停在该接口标题行。

![展开 POST /items 请求体示例](images/56-1227.jpg)

<small>视频 12:27</small>

展开 `POST /items`：无参数、请求体必填，示例值是 Item 结构，右上角 Try it out。

```text
Parameters                                  [Try it out]
No parameters

Request body required                       [application/json]
Example Value | Schema
{
  "text": "string",
  "is_done": false
}
```

![Try it out 后可编辑请求体](images/57-1229.jpg)

<small>视频 12:29</small>

点 Try it out 后：按钮变 Cancel，请求体变可编辑文本框，下方出现蓝色 Execute 按钮。

![Execute 生成 curl 与 200 响应](images/58-1236.jpg)

<small>视频 12:36</small>

把 text 改成 walk the dog 点 Execute，页面生成等价 curl、Request URL 和 200 响应。

```bash
curl -X 'POST' \
  'http://127.0.0.1:8000/items' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "text": "walk the dog",
  "is_done": false
}'
```

```json
[
  {
    "text": "walk the dog",
    "is_done": false
  }
]
```

![执行结果响应头完整露出](images/59-1236.jpg)

<small>视频 12:36</small>

同一执行结果画面略上移，响应头完整露出：`content-length: 41`、`content-type: application/json`、`server: uvicorn`。

![选中自动生成的 curl 命令](images/60-1240.jpg)

<small>视频 12:40</small>

讲者选中页面自动生成的 curl 命令高亮，强调可直接复制到终端用；下方露出预先声明的 200 响应说明。

![POST 执行结果全貌](images/61-1242.jpg)

<small>视频 12:42</small>

同一 POST 执行结果全貌：curl、Request URL、200 响应体和响应头，下方开始露出 Responses 声明区。

![填好的请求体与执行响应](images/62-1244.jpg)

<small>视频 12:44</small>

页面上半是填好的请求体（text 为 walk the dog、is_done 为 false），下半是执行后的 curl 和 200 响应体。

![Swagger UI 总览 POST 已展开](images/63-1245.jpg)

<small>视频 12:45</small>

Swagger UI 总览，`POST /items` 已展开并填入请求体，Cancel/Reset、Execute/Clear 按钮都在。

![展开 GET 单项接口详情](images/65-1249.jpg)

<small>视频 12:49</small>

展开 `GET /items/{item_id}`，路径参数与 200/422 响应说明，与 54 号图同一详情页。

## 10. ReDoc 文档

![ReDoc 文档三栏布局](images/66-1254.jpg)

<small>视频 12:54</small>

打开 `/redoc` 的 ReDoc 文档：左侧接口导航、中间说明、右侧响应示例。List Items 的查询参数 `limit` 整数默认 10，Root 响应示例为 null。

```text
FastAPI (0.1.0)
Download OpenAPI specification: Download

Root
GET /
Response samples 200: null

List Items
QUERY PARAMETERS
limit  integer (Limit)  Default: 10
GET /items
```

![ReDoc 滚动全貌](images/66a-1259.jpg)

<small>视频 12:59</small>

补截 12:59：ReDoc 页面滚动后的全貌，左侧接口导航、中间 Root 与 List Items 说明（`limit` 整数默认 10、422 Validation Error）、右侧响应示例（Root 为 null，List Items 示例含 text/is_done）。

```text
FastAPI (0.1.0)
Download OpenAPI specification: Download

Root
GET /
Response samples 200: null

List Items
QUERY PARAMETERS
limit  integer (Limit)  Default: 10
GET /items
Responses: 200 Successful Response / 422 Validation Error
```

## 11. openapi.json：文档的源头

![指向 /openapi.json 链接](images/67-1303.jpg)

<small>视频 13:03</small>

回 Swagger UI 总览，鼠标指向标题下方 `/openapi.json` 链接，准备打开原始 schema。

![openapi.json 原始 schema](images/68-1307.jpg)

<small>视频 13:07</small>

浏览器打开 `/openapi.json`，FastAPI 自动生成的 OpenAPI 规范 JSON（Parsed 折叠视图），含版本、路径、参数与响应定义，可导出生成客户端。

```json
{
  "openapi": "3.0.2",
  "info": {
    "title": "FastAPI",
    "version": "0.1.0"
  },
  "paths": {
    "/": {
      "get": {
        "summary": "Root",
        "operationId": "root__get",
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {}
              }
            }
          }
        }
      }
    },
    "/items": {
      "get": {
        "summary": "List Items",
        "operationId": "list_items_items_get",
        "parameters": [
          {
            "required": false,
            "schema": {
              "title": "Limit",
              "type": "integer",
              "default": 10
            },
            "name": "limit",
            "in": "query"
          }
        ]
      }
    }
  }
}
```

![openapi.json 的 /items 路径段](images/68a-1320.jpg)

<small>视频 13:20</small>

补截 13:20：`/openapi.json` 滚动到 `/items` 路径段，`list_items` 的 limit 参数、200 响应 schema 引用 `#/components/schemas/Item`、422 引用 HTTPValidationError，下方露出 POST Create Item。

```json
"get": {
  "summary": "List Items",
  "operationId": "list_items_items_get",
  "parameters": [
    {
      "required": false,
      "schema": {"title": "Limit", "type": "integer", "default": 10},
      "name": "limit",
      "in": "query"
    }
  ],
  "responses": {
    "200": {
      "description": "Successful Response",
      "content": {
        "application/json": {
          "schema": {
            "title": "Response List Items Items Get",
            "type": "array",
            "items": {"$ref": "#/components/schemas/Item"}
          }
        }
      }
    },
    "422": {"description": "Validation Error"}
  }
}
```

## 12. FastAPI vs Flask / Django

![FastAPI vs Flask 对比幻灯片](images/69-1331.jpg)

<small>视频 13:31</small>

对比幻灯片 FastAPI vs Flask：两个优势一个劣势。

```text
⚔️ FASTAPI VS FLASK

✅ Async By Default
✅ Easier To Use
❌ Less Adoption and Support
```

## 13. 小结：下一步学什么

![收尾：下一步接数据库、认证、部署](images/70-1436.jpg)

<small>视频 14:36</small>

讲者全屏出镜收尾，建议下一步学接数据库、JWT 认证、部署上线。画面无文字。

![黑色结尾转场](images/71-1513.jpg)

<small>视频 15:13</small>

黑色结尾转场画面，中央一个带色差的白色 X，无讲解内容。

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

<details class="fold-list">
<summary>过时点提醒</summary>

- 视频用 `uvicorn main:app --reload` 启动，现在用 `uv run fastapi dev`（ai-lab 里要带每节 `main.py` 路径）。
- 视频里 POST 先用查询参数传数据只是演示，正式写法是后面 Pydantic JSON body 那种。

</details>
