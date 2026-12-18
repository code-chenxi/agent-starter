# 自定义响应（清单 阶段2 05-custom-response）

> 官方：https://fastapi.tiangolo.com/advanced/custom-response/

## 一句话

继承 Response 并重写 render，就能让接口默认吐 XML、CSV 等任意格式，还能设为全应用的 default_response_class。

## 核心要点

- **render(content) 是钩子**：框架把返回值交给 render 转字节，media_type 声明内容类型
- **default_response_class 全局换**：FastAPI(default_response_class=...) 或路由级覆盖
- **ORJSON/HTML/文件都是现成的**：ORJSONResponse 提速、HTMLResponse 发页面、FileResponse 发文件，先用现成再自造
- **自定义格式要配文档**：OpenAPI 里 content 类型跟着 media_type 走，客户端才知道怎么解析
- **别为炫技自造**：JSON 够用时自定义响应只增加维护面

## 项目对照

对照 agent-starter：导出评估结果给 Excel 用 CSVResponse；将来车联网模拟要给旧系统喂 XML 报文时，自定义 XMLResponse 比每个接口手拼字符串干净。

## 最小示例

```python
class CSVResponse(Response):
    media_type = 'text/csv'
    def render(self, content) -> bytes:
        rows = [','.join(map(str, r.values())) for r in content]
        return ('\n'.join(rows)).encode()
```

完整可运行示例：`examples/stage2/05_custom_response.py`

## 易错提醒

- render 返回 str 而非 bytes
- media_type 写错，客户端按错格式解析

## 自测题

1. 自定义响应重写哪个方法？
   <details><summary>答案</summary>render(content)，返回 bytes。</details>
2. 只给一个接口换格式怎么写？
   <details><summary>答案</summary>装饰器 response_class=...。</details>
3. 发文件用哪个现成类？
   <details><summary>答案</summary>FileResponse。</details>
