# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/12-extra-data-types/main.py
"""阶段 1-12 额外数据类型：注解写什么类型，函数里就拿到什么对象。

运行（在 ai-lab 目录下）：uv run fastapi dev tutorial/12-extra-data-types/main.py
"""

from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import Body, FastAPI

app = FastAPI()


# 路径里的 item_id 声明为 UUID：传进来的字符串会先被校验并转成 UUID 对象，
# 格式不对直接 422，不用自己写解析代码。
@app.put("/items/{item_id}")
async def read_items(
    item_id: UUID,
    # 请求体字段用 Body() 标明来源；datetime 按 ISO 8601 字符串解析。
    start_datetime: Annotated[datetime, Body()],
    end_datetime: Annotated[datetime, Body()],
    # timedelta 在 JSON 里是总秒数（float），进函数后是真正的 timedelta。
    process_after: Annotated[timedelta, Body()],
    # time 是纯时刻（不带日期）；给默认值 None 表示这个字段可不传。
    repeat_at: Annotated[time | None, Body()] = None,
):
    # 拿到的是原生对象，所以可以直接做日期加减，不用先转字符串再算。
    start_process = start_datetime + process_after
    duration = end_datetime - start_process
    # 返回时框架反过来序列化：UUID/datetime/time 变回字符串，
    # timedelta 变回总秒数。
    return {
        "item_id": item_id,
        "start_datetime": start_datetime,
        "end_datetime": end_datetime,
        "process_after": process_after,
        "repeat_at": repeat_at,
        "start_process": start_process,
        "duration": duration,
    }


# 文档里还列了 date / Decimal / bytes / frozenset，这里补一个接口把它们凑齐。
@app.post("/extra-types/")
async def read_extra_types(
    # date 只有年月日，JSON 里写成 "2008-09-15" 这样的字符串。
    event_date: Annotated[date, Body()],
    # Decimal 适合金额这类不能有浮点误差的数，JSON 里按数字传。
    price: Annotated[Decimal, Body()],
    # bytes 在 JSON 里按字符串传，进函数后是 bytes 对象。
    payload: Annotated[bytes, Body()],
    # frozenset 接收一个列表，重复值会被去掉；返回时再转回列表。
    tags: Annotated[frozenset[str], Body()],
):
    return {
        "event_date": event_date,
        "price": price,
        # bytes 不能直接进 JSON 响应，这里解码成字符串再返回看效果。
        "payload": payload.decode(),
        "payload_size": len(payload),
        # 集合没有顺序，排序后返回方便对照。
        "tags": sorted(tags),
    }
