"""阶段2 33-json-base64-bytes：JSON 里传二进制用 Base64Bytes。

普通 bytes 字段不会做 base64 解码（原样存字符串字节），要用 pydantic 的
Base64Bytes（入参解码、出参编码）。图片/音频给多模态模型时常用。
运行：.venv-learning/bin/python examples/stage2/33_json_base64_bytes.py
"""
import base64

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import Base64Bytes, BaseModel


class ImageIn(BaseModel):
    data: Base64Bytes  # JSON 里是 base64 字符串，函数里是真 bytes


class ImageOut(BaseModel):
    data: Base64Bytes
    size: int


app = FastAPI()


@app.post("/image", response_model=ImageOut)
def image(body: ImageIn):
    # 返回模型实例：data 已是 bytes，序列化时自动编码回 base64
    return ImageOut(data=base64.b64encode(body.data), size=len(body.data))


if __name__ == "__main__":
    c = TestClient(app)
    payload = base64.b64encode(b"\x89PNG fake").decode()
    r = c.post("/image", json={"data": payload})
    print("往返结果:", r.json())
    # 长度非法才报错；"!!!" 这类非字母表字符会被忽略成空字节，是个坑
    print("非法 base64 状态码:", c.post("/image", json={"data": "a"}).status_code)
