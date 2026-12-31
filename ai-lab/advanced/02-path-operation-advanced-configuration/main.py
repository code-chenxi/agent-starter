# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/02-path-operation-advanced-configuration/main.py
"""阶段 2 / 02-path-operation-advanced-configuration：路径操作高级配置。

这一节都是给 OpenAPI 文档做文章的旋钮：自定义 operationId、
把接口藏出文档、用 docstring 写长描述并截断、用 openapi_extra
往生成的方案里塞额外内容。接口本身的业务逻辑几乎不变。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/02-path-operation-advanced-configuration/main.py`
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.routing import APIRoute
from pydantic import BaseModel, ValidationError

# 先定义“用函数名当 operationId”的生成函数：它接收每个路由对象，
# 返回的字符串就是该操作在 OpenAPI 里的 operationId。
# 这里直接返回路由名（也就是路径操作函数名），前提是所有函数名必须唯一，
# 哪怕分布在不同模块里也一样，否则生成的客户端代码会撞名。
def custom_generate_unique_id(route: APIRoute) -> str:
    return route.name


# 把这个函数传给 FastAPI，本应用所有接口的 operationId 就都等于函数名，
# 下面各条路由的函数名因此都取得互不相同。
app = FastAPI(generate_unique_id_function=custom_generate_unique_id)


# 单条接口想用自己指定的 operationId，就在装饰器里写 operation_id，
# 它会盖过上面的生成函数；同样要保证这个 id 全局唯一。
@app.get("/items/", operation_id="some_specific_id_you_define")
async def read_items_with_explicit_id():
    return [{"item_id": "Foo"}]


# 没写 operation_id 的接口，operationId 就来自生成函数，
# 打开 /openapi.json 能看到这条的 operationId 正好是函数名 read_items。
@app.get("/items/by-function-name/")
async def read_items():
    return [{"item_id": "Foo"}]


# 不想让某条接口出现在 OpenAPI 和自动文档里，
# 给装饰器加 include_in_schema=False；接口本身照常能访问，只是文档里查不到。
@app.get("/items/hidden/", include_in_schema=False)
async def read_items_hidden():
    return [{"item_id": "Foo"}]


# docstring 可以当接口的长描述写进文档，summary 是短标题。
# docstring 里单独一行写 \f（换页符），框架只取它前面的部分进 OpenAPI，
# 后面的 :param 之类留给 Sphinx 等其他工具，不会出现在接口文档里。
class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()


@app.post("/items/", summary="Create an item")
async def create_item(item: Item) -> Item:
    """
    Create an item with all the information:

    - **name**: each item must have a name
    - **description**: a long description
    - **price**: required
    - **tax**: if the item doesn't have tax, you can omit this
    - **tags**: a set of unique tag strings for this item
    \f
    :param item: User input.
    """
    return item


# openapi_extra 是往该操作生成的 OpenAPI 方案里塞东西的低层扩展点，
# 传进去的 dict 会和自动生成的方案深度合并。
# 最简单的用法是声明 OpenAPI 扩展（以 x- 开头的键），
# 它会原样出现在 /openapi.json 里对应操作对象中。
@app.get("/items/portal/", openapi_extra={"x-aperture-labs-portal": "blue"})
async def read_items_portal():
    return [{"item_id": "portal-gun"}]


# 更进一步：请求体自己读、自己解析，不用框架的模型校验，
# 但仍想在文档里把请求体长什么样写清楚，就用 openapi_extra 手写 requestBody。
# 下面这个函数假装是某种“魔法”解析器，只看原始字节长度、回一份固定数据。
def magic_data_reader(raw_body: bytes):
    return {
        "size": len(raw_body),
        "content": {
            "name": "Maaaagic",
            "price": 42,
            "description": "Just kiddin', no magic here. ✨",
        },
    }


@app.post(
    "/items/magic/",
    openapi_extra={
        "requestBody": {
            "content": {
                "application/json": {
                    "schema": {
                        "required": ["name", "price"],
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "price": {"type": "number"},
                            "description": {"type": "string"},
                        },
                    }
                }
            },
            "required": True,
        },
    },
)
async def create_item_magic(request: Request):
    # 直接拿原始 bytes，不让框架先把它解析成 JSON，解析全归 magic_data_reader。
    raw_body = await request.body()
    data = magic_data_reader(raw_body)
    return data


# 同样的技巧还能声明非 JSON 的内容类型，比如接收 YAML：
# 文档里 requestBody 的媒体类型写 application/x-yaml，
# schema 借 Pydantic 模型的 model_json_schema() 现生成，省得手写。
# 文档里这个模型也叫 Item，这里改名 YamlItem 以便和上面的 Item 共存。
class YamlItem(BaseModel):
    name: str
    tags: list[str]


def parse_simple_yaml(raw_body: bytes) -> dict:
    """用标准库凑一个只够本例用的极简 YAML 解析。

    文档原例用第三方 yaml 库的 safe_load，但它没声明在本项目的
    pyproject.toml 依赖里，这里不新增依赖，改用标准库手写解析
    本例这种扁平结构：name 是标量、tags 是缩进的列表项或 [a, b] 形式。
    真实项目要解析任意 YAML，请正式引入 PyYAML 再用 yaml.safe_load。
    """
    data: dict = {}
    current_key = None
    for raw_line in raw_body.decode("utf-8").splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            continue
        stripped = line.strip()
        if stripped.startswith("- ") and current_key is not None:
            # 缩进的 "- 值" 是当前键的列表项。
            data.setdefault(current_key, []).append(stripped[2:].strip().strip("'\""))
            continue
        if ":" not in stripped:
            raise ValueError(f"无法解析的 YAML 行: {line!r}")
        key, _, value = stripped.partition(":")
        key, value = key.strip(), value.strip()
        current_key = key
        if value == "":
            # 值为空说明下面跟着列表项，先占个空列表。
            data[key] = []
        elif value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            data[key] = [part.strip().strip("'\"") for part in inner.split(",")] if inner else []
        else:
            data[key] = value.strip("'\"")
    return data


@app.post(
    "/items/yaml/",
    openapi_extra={
        "requestBody": {
            "content": {"application/x-yaml": {"schema": YamlItem.model_json_schema()}},
            "required": True,
        },
    },
)
async def create_item_yaml(request: Request):
    # 请求体以 bytes 拿进来，框架不会尝试按 JSON 解析它；
    # 解析和校验都自己做，但校验仍复用同一个 Pydantic 模型。
    raw_body = await request.body()
    try:
        data = parse_simple_yaml(raw_body)
    except (ValueError, UnicodeDecodeError):
        raise HTTPException(status_code=422, detail="Invalid YAML")
    try:
        item = YamlItem.model_validate(data)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.errors(include_url=False))
    return item
