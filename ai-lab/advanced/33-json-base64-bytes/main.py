# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/33-json-base64-bytes/main.py
"""阶段 2 / 33-json-base64-bytes：在 JSON 里塞二进制数据。

JSON 本身只能装 UTF-8 字符串，原始字节进不去，只能先 base64 编码成字符串。
但 base64 会让体积变大，所以能用文件上传/下载（UploadFile、FileResponse）
就别走 JSON；只有确实必须把二进制嵌进 JSON 时才用这一招。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/33-json-base64-bytes/main.py`
"""

from fastapi import FastAPI
from pydantic import BaseModel


class DataInput(BaseModel):
    description: str
    data: bytes

    # val_json_bytes 管「进」：告诉 Pydantic，JSON 里这个 bytes 字段
    # 收到的是 base64 字符串，验证时先解码成原始字节再存进字段。
    model_config = {"val_json_bytes": "base64"}


class DataOutput(BaseModel):
    description: str
    data: bytes

    # ser_json_bytes 管「出」：生成 JSON 响应时，把字节编码成 base64 字符串。
    model_config = {"ser_json_bytes": "base64"}


class DataInputOutput(BaseModel):
    description: str
    data: bytes

    # 两个配置一起开，同一个模型就能同时处理进和出。
    model_config = {
        "val_json_bytes": "base64",
        "ser_json_bytes": "base64",
    }


app = FastAPI()


@app.post("/data")
def post_data(body: DataInput):
    # 到这里 body.data 已经是解码后的 bytes 了。
    # 例如请求 {"description": "Some data", "data": "aGVsbG8="}，
    # 其中 aGVsbG8= 是 hello 的 base64，解出来再按 UTF-8 还原成文本。
    content = body.data.decode("utf-8")
    return {"description": body.description, "content": content}


@app.get("/data", response_model=DataOutput)
def get_data() -> DataOutput:
    # 返回模型时 data 是原始字节，序列化成 JSON 时自动变成 base64，
    # 客户端看到的 data 会是 "aGVsbG8="。
    data = "hello".encode("utf-8")
    return DataOutput(description="A plumbus", data=data)


@app.post("/data-in-out", response_model=DataInputOutput)
def post_data_in_out(body: DataInputOutput) -> DataInputOutput:
    # 原样返回：进的时候解码、出的时候编码，客户端发什么 base64 就收回什么。
    return body
