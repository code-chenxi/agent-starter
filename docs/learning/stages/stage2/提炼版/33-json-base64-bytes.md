# JSON 中的 base64 字节（清单 阶段2 33-json-base64-bytes）

官方：https://fastapi.tiangolo.com/advanced/json-base64-bytes/
示例：`examples/stage2/33_json_base64_bytes.py`

## 一句话
**JSON 不能直接放二进制，图片/音频进 JSON 要 base64 编码；Pydantic 的 Base64Bytes 自动编解码。**

## 要点
- **普通 `bytes` 字段不会做 base64 解码**：传 "aGVsbG8=" 进去，拿到的是这串字符本身的字节，不是解码后的 hello——实测确认，是大坑。
- 用 `from pydantic import Base64Bytes`：入参 JSON 里是 base64 字符串，函数里是真 bytes；出参自动编码回 base64。
- 返回时给模型实例（data 为编码后值）或按示例构造，避免响应校验把真 bytes 当 base64 再解一遍报错。
- **非法字符会被忽略**：传 "!!!" 解码成空字节不报错；长度非法（如 "a"）才 422。校验图片要另外查文件头/大小。
- base64 体积膨胀约 33%，大文件走 multipart 上传（阶段1 22）或对象存储直传，别塞 JSON。

## 和本项目对照
以后给多模态模型传图片，接口收 Base64Bytes 或收图片 URL 二选一；模型 API 本身也常用 base64 data URL。示例演示了 PNG 假数据往返与非法长度 422。注意请求体大小限制（35 节）要给 base64 图片留足额度。

## 最小骨架
```python
from pydantic import Base64Bytes, BaseModel

class ImageIn(BaseModel):
    data: Base64Bytes
```

## 易错提醒
- 用 bytes 字段以为自动解码，实际原样存字符串。
- 只靠 base64 校验判图片合法性不够，非法字符被忽略成空数据。

## 自测
1. bytes 与 Base64Bytes 字段处理 "aGVsbG8=" 有何不同？
2. 传 "!!!" 为什么不报错？
3. 大文件为什么不走 base64 JSON？

<details><summary>答案</summary>

1. bytes 原样存 8 个字符的字节；Base64Bytes 解码成 5 字节 hello。
2. 解码忽略非字母表字符，结果为空字节；长度非法才报错。
3. 体积膨胀约 33% 且全量进内存，上传/直传更合适。

</details>
