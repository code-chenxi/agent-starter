# JSON 中的 base64 字节（清单 阶段2 33-json-base64-bytes）

官方：https://fastapi.tiangolo.com/advanced/json-base64-bytes/
示例：`examples/stage2/33_json_base64_bytes.py`

## 1. 问题：JSON 里放二进制
JSON 只有文本、数字、布尔、null、数组、对象，没有字节类型。图片、音频、PDF 这类二进制要进 JSON，只能编码成文本，base64 是事实标准：每 3 字节编成 4 个可打印字符，体积膨胀约 33%。多模态模型 API 传图片常用 base64 或 data URL，所以 Agent 项目迟早遇到。

## 2. 大坑：普通 bytes 不解码
直觉上把字段写成 bytes，框架应该自动 base64 解码——实测不是：
- 字段 `data: bytes`，传 {"data": "aGVsbG8="}，函数里拿到的是 b"aGVsbG8="（8 字节字符串本身）。
- 这是 Pydantic 对 bytes 的默认行为：字符串按 utf-8 编成字节，不做 base64。
写错不报错、数据悄悄不对，是最难查的那种 bug。示例与本节结论都经本机实测。

## 3. 正解：Base64Bytes
```python
import base64
from pydantic import Base64Bytes, BaseModel

class ImageIn(BaseModel):
    data: Base64Bytes   # JSON 里 base64 字符串，函数里真 bytes

class ImageOut(BaseModel):
    data: Base64Bytes
    size: int

@app.post("/image", response_model=ImageOut)
def image(body: ImageIn):
    return ImageOut(data=base64.b64encode(body.data), size=len(body.data))
```
入参自动解码、出参自动编码。注意返回构造：ImageOut 的 data 字段期望的是编码后形态，所以示例先 b64encode 再构造；直接把真 bytes 塞给 Base64Bytes 字段会在响应校验时被当作待解码字符串再解一遍，可能报错。还有 Base64UrlBytes（URL 安全字母表）、Base64Str 等变体，按对接方约定选。

## 4. 校验的边界
实测行为：
- 长度非法（如 "a"）：422，base64_decode 错误。
- 非字母表字符（如 "!!!"）：被忽略，解码成空字节，不报错。
- 缺 padding（如 "aGVsbG8" 少一个 =）：报错。
所以 base64 校验只保证「能解码」，不保证「是合法图片」。业务层还要查：解码后大小上限、文件头魔数（PNG 是 89 50 4E 47）、必要时用图片库验完整性。空字节要显式拒绝，别让空图片流进模型调用才失败。

## 5. 与文件上传的取舍
- 小图片/截图、要和 JSON 参数一起传：base64 进 JSON，简单。
- 大文件、多文件、要进度：multipart 上传（阶段1 22-request-files），流式处理不占内存。
- 超大文件：对象存储预签名直传，服务端只收 URL。
base64 的代价除了体积膨胀，还有全量进内存：请求体、解码后字节、再编码字符串同时存在。配合 35 节的请求体大小限制，给图片接口单独设合理上限。

## 6. 联系本项目
多模态扩展时 /agent 增加可选图片字段：`image: Base64Bytes | None = None`，校验大小与文件头后拼 data URL 给模型。或收图片 URL 由服务端拉取——那要防 SSRF（28 节）。两种都行，契约先定死一种，别两个都收造成歧义。

## 7. data URL 形态
很多模型 API 要 `data:image/png;base64,....` 形式。接口层收纯 base64、内部拼 data URL，或接口直接收 data URL 再拆前缀——前者契约更干净。拼的时候 MIME 类型要与真实图片一致，别写死 png 却传 jpeg。

## 8. 测试要点
往返测试（编码→接口→解码一致）、非法长度 422、空数据拒绝、超大拒绝、文件头不符拒绝。示例覆盖往返与非法长度，其余按业务补。

## 9. 大小估算与限制设置
base64 长度 ≈ 原始字节 × 4/3。限制图片原始大小 2MB，则 JSON 里约 2.7MB，35 节的 max_body_size 要按编码后大小设并留余量给其他字段。双重限制：请求体上限挡超大包，解码后大小再查一次挡「编码合法但解码超限」。错误信息要区分两种超限，方便调用方调整。

## 10. 流式与分片的边界
base64 JSON 必须全量到齐才能解码，不适合流式音频这类边到边处理；那类场景用 WebSocket 二进制帧（20 节）或分片上传。选传输方式先看数据形态：一次性小图用 base64，持续流用长连接，大文件用上传/直传。

## 11. 安全注意
解码后的内容按不可信输入处理：图片要验格式、防解压炸弹（小体积解出巨大像素），文件名不从用户输入拼路径。base64 只是编码不是加密，敏感图片走 HTTPS 且不进日志——日志里打 base64 全文既占空间又泄数据，只记大小与哈希。

## 12. 完整校验链示例
```python
MAX_IMAGE = 2 * 1024 * 1024
PNG_MAGIC = b"\x89PNG"

@app.post("/image")
def image(body: ImageIn):
    data = body.data
    if not data:
        raise HTTPException(422, "图片为空")
    if len(data) > MAX_IMAGE:
        raise HTTPException(413, "图片过大")
    if not data.startswith(PNG_MAGIC):
        raise HTTPException(422, "不是 PNG 图片")
    return {"size": len(data)}
```
顺序：空 → 大小 → 格式。base64 解码成功只是第一关，业务校验才是防线。错误码区分 413 与 422，调用方能分清是太大还是格式错。

## 常见坑
- bytes 字段以为自动解码，数据悄悄错位。
- 返回时把真 bytes 塞 Base64Bytes 字段，响应校验再解一遍报错。
- 只靠 base64 校验判图片合法，空字节/假图片漏过。
- 大文件塞 base64 JSON，内存与带宽一起爆。

## 本章自检
- [ ] 能说清 bytes 与 Base64Bytes 的实测区别
- [ ] 能写图片往返接口并处理返回构造
- [ ] 知道 base64 校验的边界与业务层补查
