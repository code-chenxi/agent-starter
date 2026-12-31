# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/10-body-nested-models/main.py
"""阶段 1 / 10-body-nested-models：嵌套模型。

字段类型可以是 list/set、另一个模型、模型列表，甚至任意 dict；
校验会递归深入每一层。文档里 Item 逐步演进（裸 list → list[str] →
set[str] → 嵌 Image → HttpUrl → images 列表 → Offer 深嵌套），
这里给每个阶段一个独立模型+路由共存，最终版保留文档的 Offer 结构。
"""

from fastapi import FastAPI
from pydantic import BaseModel, HttpUrl

app = FastAPI()


# --- 阶段 1：裸 list 字段，元素是什么类型都不管 ---
class ItemPlainList(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: list = []  # 只说“是列表”，里面塞数字、对象都能过


@app.put("/items-plain-list/{item_id}")
async def update_item_plain_list(item_id: int, item: ItemPlainList):
    return {"item_id": item_id, "item": item}


# --- 阶段 2：list[str] 声明元素类型，逐个校验 ---
# 片段 my_list: list[str] 就是这个意思：方括号里写元素类型。
my_list: list[str] = []


class ItemTypedList(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: list[str] = []  # 每个元素都必须是（或能转成）字符串


@app.put("/items-typed-list/{item_id}")
async def update_item_typed_list(item_id: int, item: ItemTypedList):
    return {"item_id": item_id, "item": item}


# --- 阶段 3：set[str] 自动去重 ---
class ItemSetTags(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()  # 传 ["a", "a", "b"] 进来会变成 {"a", "b"}


@app.put("/items-set-tags/{item_id}")
async def update_item_set_tags(item_id: int, item: ItemSetTags):
    # set 序列化回 JSON 时会变成数组（顺序不保证）。
    return {"item_id": item_id, "item": item}


# --- 阶段 4：嵌套模型——先定义子模型，再把它当字段类型 ---
class Image(BaseModel):
    url: str
    name: str


class ItemNestedImage(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()
    image: Image | None = None  # 字段值是一个完整的 Image 对象（JSON 里是嵌套对象）


@app.put("/items-nested-image/{item_id}")
async def update_item_nested_image(item_id: int, item: ItemNestedImage):
    # 校验递归进行：image 里的 url/name 缺了或类型不对同样 422。
    return {"item_id": item_id, "item": item}


# --- 阶段 5：特殊类型 HttpUrl，顺带校验 URL 格式 ---
class ImageHttpUrl(BaseModel):
    url: HttpUrl  # 不是合法 http(s) URL 就过不了校验，文档里也标成 uri 格式
    name: str


class ItemHttpUrlImage(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()
    image: ImageHttpUrl | None = None


@app.put("/items-httpurl-image/{item_id}")
async def update_item_httpurl_image(item_id: int, item: ItemHttpUrlImage):
    return {"item_id": item_id, "item": item}


# --- 阶段 6：子模型列表 list[Image] ---
class ItemImageList(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()
    images: list[ImageHttpUrl] | None = None  # 一组图片，每张都按 Image 校验


@app.put("/items-image-list/{item_id}")
async def update_item_image_list(item_id: int, item: ItemImageList):
    return {"item_id": item_id, "item": item}


# --- 阶段 7：深度嵌套——Offer 里装 Item 列表，Item 里再装 Image 列表 ---
# 文档最终版的类名就是 Image/Item/Offer，这里保留原名作为“定版”结构；
# 上面各阶段的变体已改名共存，字段演进过程对照着看即可。
class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()
    images: list[ImageHttpUrl] | None = None


class Offer(BaseModel):
    name: str
    description: str | None = None
    price: float
    items: list[Item]  # 必填的商品列表，层层嵌套校验


@app.post("/offers/")
async def create_offer(offer: Offer):
    # 直接 return 模型，嵌套结构原样序列化回去。
    return offer


# --- 纯列表请求体：整个 body 就是一个数组 ---
# 片段 images: list[Image] 补全成路由就是下面这样；
# 文档里 Image 的 url 是 HttpUrl，这里沿用 ImageHttpUrl。
@app.post("/images/multiple/")
async def create_multiple_images(images: list[ImageHttpUrl]):
    # 请求体直接传 [{...}, {...}]，不用再包一层键名。
    return images


# --- 任意 dict 请求体：键值类型固定、键名随意 ---
@app.post("/index-weights/")
async def create_index_weights(weights: dict[int, float]):
    # 如 {"1": 0.5, "2": 1.5}：JSON 的键本来是字符串，
    # 会被转成 int 键，值转成 float；转不了的直接 422。
    return weights
