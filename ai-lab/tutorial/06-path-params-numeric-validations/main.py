# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/06-path-params-numeric-validations/main.py
"""阶段 1 / 06-path-params-numeric-validations：路径参数数值校验。

用 Annotated + Path 给路径参数加元数据和数值范围约束（ge/gt/le/lt），
Query 同理可用于查询参数。文档的每个变体都挂在 /items/{item_id}，
这里用不同前缀让它们共存；参数排序的几种写法也都保留。
"""

from typing import Annotated

from fastapi import FastAPI, Path, Query

app = FastAPI()


# --- 基础版：Path(title=...) 给路径参数加文档标题，q 用别名 ---
@app.get("/items/{item_id}")
async def read_items(
    item_id: Annotated[int, Path(title="The ID of the item to get")],
    q: Annotated[str | None, Query(alias="item-query")] = None,
):
    # 路径参数默认必填，Path 里主要放元数据和校验；
    # q 对外叫 item-query（?item-query=xxx），对内变量名仍是 q。
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results


# --- 参数排序问题：想把必填 q 写在带 Path 的 item_id 前面 ---
# 旧写法把 Path 放在默认值位置，看起来像“有默认值”，
# Python 才允许必填参数排在它后面；但实际上路径参数仍然必填。
@app.get("/items-order-old/{item_id}")
async def read_items_order_old(
    q: str, item_id: int = Path(title="The ID of the item to get")
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results


# Annotated 写法没有“假默认值”，参数想怎么排就怎么排。
@app.get("/items-order-annotated/{item_id}")
async def read_items_order_annotated(
    q: str, item_id: Annotated[int, Path(title="The ID of the item to get")]
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results


# 文档给的排序小技巧：用裸 * 把后面的参数全变成关键字参数，
# 这样旧写法里必填 q 也能写在 item_id 后面。
@app.get("/items-order-star/{item_id}")
async def read_items_order_star(
    *, item_id: int = Path(title="The ID of the item to get"), q: str
):
    # * 之后的参数调用时必须带名字；对框架传参没有影响。
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results


# 同样是 * 的效果，Annotated 版直接把 item_id 写前面、q 写后面即可。
@app.get("/items-order-better/{item_id}")
async def read_items_order_better(
    item_id: Annotated[int, Path(title="The ID of the item to get")], q: str
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results


# --- 数值校验：ge 表示大于等于（greater than or equal） ---
@app.get("/items-ge/{item_id}")
async def read_items_ge(
    item_id: Annotated[int, Path(title="The ID of the item to get", ge=1)], q: str
):
    # item_id 传 0 或负数会被校验拦下返回 422，函数不执行。
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results


# --- gt 大于、le 小于等于，可以组合成区间 ---
@app.get("/items-gt-le/{item_id}")
async def read_items_gt_le(
    item_id: Annotated[int, Path(title="The ID of the item to get", gt=0, le=1000)],
    q: str,
):
    # 合法范围是 1~1000（含 1000，不含 0）。
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results


# --- 浮点数校验：Query 同样支持 gt/lt，lt 是严格小于 ---
@app.get("/items-float/{item_id}")
async def read_items_float(
    *,
    item_id: Annotated[int, Path(title="The ID of the item to get", ge=0, le=1000)],
    q: str,
    size: Annotated[float, Query(gt=0, lt=10.5)],
):
    # size 是必填查询参数，且必须满足 0 < size < 10.5；
    # 四个约束 ge/gt/le/lt 对 int、float 都适用。
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    if size:
        results.update({"size": size})
    return results
