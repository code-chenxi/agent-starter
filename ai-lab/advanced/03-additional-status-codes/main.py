# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/03-additional-status-codes/main.py
"""阶段 2 / 03-additional-status-codes：额外状态码。

一个接口平时返回主状态码（默认 200），但偶尔想返回别的状态码时，
可以直接返回一个 Response 对象并在里面写明状态码。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/03-additional-status-codes/main.py`
"""

from typing import Annotated

from fastapi import Body, FastAPI, status
from fastapi.responses import JSONResponse

app = FastAPI()

# 内存里假装有个条目表，key 是条目 id。
items = {"foo": {"name": "Fighters", "size": 6}, "bar": {"name": "Tenders", "size": 3}}


# upsert 语义：id 已存在就更新、返回普通 dict，框架按默认状态码 200 回；
# id 不存在就新建，此时想回 201，就不能只 return dict 了，
# 要自己拼一个 JSONResponse，把 status_code 写进去再返回。
# status.HTTP_201_CREATED 是具名常量，比裸写 201 好读。
@app.put("/items/{item_id}")
async def upsert_item(
    item_id: str,
    name: Annotated[str | None, Body()] = None,
    size: Annotated[int | None, Body()] = None,
):
    if item_id in items:
        item = items[item_id]
        item["name"] = name
        item["size"] = size
        # 普通返回值：走框架的默认处理，状态码是默认的 200。
        return item
    else:
        item = {"name": name, "size": size}
        items[item_id] = item
        # 直接返回 Response 时框架原样发出，不再过响应模型序列化，
        # 所以 content 里必须已经是合法的 JSON 数据；好处是状态码随你定。
        # 代价是这种额外状态码不会自动出现在 OpenAPI 文档里，
        # 想让它进文档要看 06-additional-responses 的 responses 声明。
        return JSONResponse(status_code=status.HTTP_201_CREATED, content=item)
