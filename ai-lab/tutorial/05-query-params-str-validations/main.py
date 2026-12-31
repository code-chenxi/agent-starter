# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/05-query-params-str-validations/main.py
"""阶段 1 / 05-query-params-str-validations：查询参数字符串校验。

用 Annotated + Query 给查询参数加长度/正则/元数据等约束。
文档里每个变体都挂在 GET /items/ 上，这里给每个变体一条独立路由共存；
纯片段（如单独一行的参数声明）都补成了完整路由。
"""

import random
from typing import Annotated

from fastapi import FastAPI, Query
from pydantic import AfterValidator

app = FastAPI()


def _results(q: str | None) -> dict:
    # 多个例子共用的返回拼装：有 q 就把 q 一并带回，方便核对传参。
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
    if q:
        results.update({"q": q})
    return results


# --- 起点：没有任何额外校验的可选查询参数 ---
@app.get("/items/")
async def read_items(q: str | None = None):
    # q 可传可不传，传多长都行。
    return _results(q)


# --- 用 Annotated + Query 加最大长度 ---
@app.get("/items/max-length")
async def read_items_max_length(
    q: Annotated[str | None, Query(max_length=50)] = None,
):
    # Annotated[类型, 元数据]：真实类型仍是 str | None，
    # Query(max_length=50) 是附加给框架的校验规则，超长直接 422。
    # 默认值仍写在等号后面（= None），与普通参数一致。
    return _results(q)


# --- 片段补全：Annotated 不带校验元数据时，与普通声明等价 ---
@app.get("/items/annotated-empty")
async def read_items_annotated_empty(q: Annotated[str | None, Query()] = None):
    # 文档演示的 q: Annotated[str | None] = None 只是换了种写法；
    # 注意裸 Annotated[类型] 单参数在当前 Python 里会直接报错，
    # 至少要带一个元数据，所以这里放空的 Query()——不加任何约束，
    # 行为和 q: str | None = None 相同。
    return _results(q)


# --- 旧写法：把 Query 放在默认值位置（仍可用，但推荐 Annotated） ---
@app.get("/items/old-style")
async def read_items_old_style(q: str | None = Query(default=None, max_length=50)):
    # 效果与 Annotated 版一样；缺点是默认值被 Query 包住，
    # 类型检查工具容易误判，复用参数定义也不方便。
    return _results(q)


# --- 片段补全：Query(default=None) 与直接 = None 等价 ---
@app.get("/items/query-default-none")
async def read_items_query_default_none(q: str | None = Query(default=None)):
    # 不加任何约束时，包一层 Query 没有实际差别。
    return _results(q)


# --- 片段补全：Query 里写 default 与等号后写默认值（反例，不挂路由） ---
async def read_items_default_precedence(
    q: Annotated[str, Query(default="rick")] = "morty",
):
    # 文档特意提醒的坑：Annotated 里再写 Query(default=...) 是错的。
    # 文档说法是它会被忽略、只认等号后的 "morty"；实测当前 FastAPI
    # 更严格——把这个函数注册成路由会直接抛 AssertionError
    # （"Query default value cannot be set in Annotated"）。
    # 所以这里只保留函数定义不挂路由，正确写法见下面两条。
    return _results(q)


@app.get("/items/default-annotated")
async def read_items_default_annotated(q: Annotated[str, Query()] = "rick"):
    # 推荐写法：校验放 Annotated，默认值放等号后，职责分明。
    return _results(q)


@app.get("/items/default-old-style")
async def read_items_default_old_style(q: str = Query(default="rick")):
    # 旧写法里默认值只能写进 Query(default=...)。
    return _results(q)


# --- 同时限制最小与最大长度 ---
@app.get("/items/min-max-length")
async def read_items_min_max_length(
    q: Annotated[str | None, Query(min_length=3, max_length=50)] = None,
):
    # 传了 q 就必须在 3~50 个字符之间；不传仍然可以（默认 None）。
    return _results(q)


# --- 再叠加正则：pattern 要求整个字符串匹配该模式 ---
@app.get("/items/pattern")
async def read_items_pattern(
    q: Annotated[
        str | None, Query(min_length=3, max_length=50, pattern="^fixedquery$")
    ] = None,
):
    # ^...$ 把字符串钉死，只接受恰好等于 fixedquery 的值。
    return _results(q)


# --- 带默认值的校验参数：不传时用默认值，且默认值本身也要过校验 ---
@app.get("/items/with-default")
async def read_items_with_default(
    q: Annotated[str, Query(min_length=3)] = "fixedquery",
):
    # q 类型是 str（不含 None），不传就用 "fixedquery"。
    return _results(q)


# --- 必填参数：不写默认值，就必须传 ---
@app.get("/items/required")
async def read_items_required(q: Annotated[str, Query(min_length=3)]):
    # 没有等号默认值 => 必填；缺参或长度不足都返回 422。
    return _results(q)


# --- 必填但可为 None：必须出现在查询串里，值却允许是空/None 语义 ---
@app.get("/items/required-none")
async def read_items_required_none(q: Annotated[str | None, Query(min_length=3)]):
    # 类型含 None 但没给默认值：参数本身必填，
    # 只是校验时允许 None 这一侧；与“可选”（= None）是两回事。
    return _results(q)


# --- 列表查询参数：同名参数重复出现，收集成 list ---
@app.get("/items/list")
async def read_items_list(q: Annotated[list[str] | None, Query()] = None):
    # 如 ?q=foo&q=bar 得到 ["foo", "bar"]；
    # 必须显式写 Query()，否则框架不知道要按多值收集。
    return {"q": q}


@app.get("/items/list-default")
async def read_items_list_default(
    q: Annotated[list[str], Query()] = ["foo", "bar"],
):
    # 列表参数也可以带默认值，不传时就是 ["foo", "bar"]。
    return {"q": q}


@app.get("/items/list-plain")
async def read_items_list_plain(q: Annotated[list, Query()] = []):
    # 只写 list 不写元素类型也能用，但元素不会被逐个校验/转换，
    # 文档建议能写 list[str] 就写全。
    return {"q": q}


# --- 元数据：title/description 只影响生成的文档，不影响校验 ---
@app.get("/items/title")
async def read_items_title(
    q: Annotated[str | None, Query(title="Query string", min_length=3)] = None,
):
    # title 会显示在 /docs 的参数说明里。
    return _results(q)


@app.get("/items/title-description")
async def read_items_title_description(
    q: Annotated[
        str | None,
        Query(
            title="Query string",
            description="Query string for the items to search in the database that have a good match",
            min_length=3,
        ),
    ] = None,
):
    # description 是更长的说明，同样只进文档。
    return _results(q)


# --- 别名：对外用带连字符的名字，对内仍用合法变量名 ---
@app.get("/items/alias")
async def read_items_alias(
    q: Annotated[str | None, Query(alias="item-query")] = None,
):
    # 请求时要写 ?item-query=xxx；函数里变量名还是 q。
    # 因为 item-query 不是合法 Python 标识符，才需要 alias 这一招。
    return _results(q)


# --- 弃用标记：deprecated=True 只在文档里划掉参数，功能照常 ---
@app.get("/items/deprecated")
async def read_items_deprecated(
    q: Annotated[
        str | None,
        Query(
            alias="item-query",
            title="Query string",
            description="Query string for the items to search in the database that have a good match",
            min_length=3,
            max_length=50,
            pattern="^fixedquery$",
            deprecated=True,
        ),
    ] = None,
):
    # 这是文档把前面所有选项叠满的综合版：别名+标题+描述+长度+正则+弃用。
    return _results(q)


# --- 从 OpenAPI 中排除：参数能用，但不出现在文档里 ---
@app.get("/items/hidden")
async def read_items_hidden(
    hidden_query: Annotated[str | None, Query(include_in_schema=False)] = None,
):
    # include_in_schema=False 让 /docs 和 openapi.json 里看不到它，
    # 适合内部调试参数；传参方式不变。
    if hidden_query:
        return {"hidden_query": hidden_query}
    else:
        return {"hidden_query": "Not found"}


# --- 自定义校验：用 AfterValidator 挂自己的校验函数 ---
data = {
    "isbn-9781529046137": "The Hitchhiker's Guide to the Galaxy",
    "imdb-tt0371724": "The Hitchhiker's Guide to the Galaxy",
    "isbn-9781439512982": "Isaac Asimov: The Complete Stories, Vol. 2",
}


def check_valid_id(id: str):
    # 校验函数收到已转成 str 的值；不合规就抛 ValueError，
    # 框架会把它变成 422；合规则把值原样返回。
    if not id.startswith(("isbn-", "imdb-")):
        raise ValueError('Invalid ID format, it must start with "isbn-" or "imdb-"')
    return id


@app.get("/items/custom-validation")
async def read_items_custom_validation(
    id: Annotated[str | None, AfterValidator(check_valid_id)] = None,
):
    # id 传了就先过 check_valid_id 再查表；没传就随机挑一条返回。
    if id:
        item = data.get(id)
    else:
        id, item = random.choice(list(data.items()))
    return {"id": id, "name": item}
