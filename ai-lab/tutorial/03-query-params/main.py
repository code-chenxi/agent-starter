# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/03-query-params/main.py
"""阶段 1 / 03-query-params：查询参数。

函数参数里没出现在路径中的，就自动成为查询参数（?a=1&b=2）。
文档的几个版本都挂在 /items 上互相冲突，这里给每个变体一条独立路由：
分页默认值、可选参数、bool 类型转换、多路径+多查询、必填查询参数。
"""

from fastapi import FastAPI

app = FastAPI()

# 假装的数据库：一串商品 dict，分页例子就从这里切片。
fake_items_db = [{"item_name": "Foo"}, {"item_name": "Bar"}, {"item_name": "Baz"}]


# --- 带默认值的查询参数：不传就用默认值，传了就覆盖 ---
@app.get("/items/")
async def read_items_paged(skip: int = 0, limit: int = 10):
    # skip/limit 不在路径里，所以是查询参数，如 /items/?skip=1&limit=2；
    # 标注 int 后字符串 "1" 会被自动转成整数，传非数字则 422。
    return fake_items_db[skip : skip + limit]


# --- 可选参数：类型写 str | None 且默认 None，表示可以不传 ---
@app.get("/items-optional/{item_id}")
async def read_item_optional(item_id: str, q: str | None = None):
    # item_id 在路径中是路径参数；q 是可选查询参数。
    if q:
        return {"item_id": item_id, "q": q}
    return {"item_id": item_id}


# --- 类型转换：bool 查询参数能识别多种写法 ---
@app.get("/items-bool/{item_id}")
async def read_item_bool(item_id: str, q: str | None = None, short: bool = False):
    # short 传 true/1/yes/on 等都会被转成 True，false/0/no/off 转成 False。
    item = {"item_id": item_id}
    if q:
        item.update({"q": q})
    if not short:
        # 没要求简短版时，附带一段长描述。
        item.update(
            {"description": "This is an amazing item that has a long description"}
        )
    return item


# --- 多个路径参数 + 多个查询参数混排，框架按名字对号入座 ---
@app.get("/users/{user_id}/items/{item_id}")
async def read_user_item(
    user_id: int, item_id: str, q: str | None = None, short: bool = False
):
    # user_id/item_id 从路径取（user_id 还会被转成 int），q/short 从查询串取；
    # 参数声明顺序不影响识别，靠的是名字与路径占位符对应。
    item = {"item_id": item_id, "owner_id": user_id}
    if q:
        item.update({"q": q})
    if not short:
        item.update(
            {"description": "This is an amazing item that has a long description"}
        )
    return item


# --- 必填查询参数：没给默认值，就必须传，缺了返回 422 ---
@app.get("/items-required/{item_id}")
async def read_user_item_required(item_id: str, needy: str):
    # needy 没有默认值，所以 /items-required/x?needy=y 才能调通。
    item = {"item_id": item_id, "needy": needy}
    return item


# --- 必填与可选混排：必填的写前面，带默认值的写后面（Python 语法要求） ---
@app.get("/items-required-mixed/{item_id}")
async def read_user_item_required_mixed(
    item_id: str, needy: str, skip: int = 0, limit: int | None = None
):
    # needy 必填；skip 默认 0；limit 可选、默认 None。
    item = {"item_id": item_id, "needy": needy, "skip": skip, "limit": limit}
    return item
