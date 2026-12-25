# 自定义响应

清单：[阶段2 05-custom-response](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/custom-response/（MIT 许可）

## 本节目标

- 能写出一个自定义 Response 子类
- 知道 response_class 与 default_response_class 区别
- 先查现成响应类再自造

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **render(content) 是钩子**：框架把返回值交给 render 转字节，media_type 声明内容类型
- **default_response_class 全局换**：FastAPI(default_response_class=...) 或路由级覆盖
- **ORJSON/HTML/文件都是现成的**：ORJSONResponse 提速、HTMLResponse 发页面、FileResponse 发文件，先用现成再自造
- **自定义格式要配文档**：OpenAPI 里 content 类型跟着 media_type 走，客户端才知道怎么解析
- **别为炫技自造**：JSON 够用时自定义响应只增加维护面

</details>

## 最小示例

```python
class CSVResponse(Response):
    media_type = 'text/csv'
    def render(self, content) -> bytes:
        rows = [','.join(map(str, r.values())) for r in content]
        return ('\n'.join(rows)).encode()
```

完整可运行示例：`examples/stage2/05_custom_response.py`

## 项目对照（agent-starter）

对照 agent-starter：导出评估结果给 Excel 用 CSVResponse；将来车联网模拟要给旧系统喂 XML 报文时，自定义 XMLResponse 比每个接口手拼字符串干净。

## 一问一答（自测题）

**问**：自定义响应重写哪个方法？

<details><summary>看答案</summary>
render(content)，返回 bytes。
</details>

**问**：只给一个接口换格式怎么写？

<details><summary>看答案</summary>
装饰器 response_class=...。
</details>

**问**：发文件用哪个现成类？

<details><summary>看答案</summary>
FileResponse。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

继承 Response 并重写 render，就能让接口默认吐 XML、CSV 等任意格式，还能设为全应用的 default_response_class。

- render 返回 str 而非 bytes
- media_type 写错，客户端按错格式解析
