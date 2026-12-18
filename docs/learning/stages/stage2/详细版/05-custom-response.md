# 自定义响应（清单 阶段2 05-custom-response）

> 官方：https://fastapi.tiangolo.com/advanced/custom-response/
> 提炼版：`docs/learning/stages/stage2/提炼版/05-custom-response.md`，示例：`examples/stage2/05_custom_response.py`

## 这节解决什么问题

继承 Response 并重写 render，就能让接口默认吐 XML、CSV 等任意格式，还能设为全应用的 default_response_class。

对照 agent-starter：导出评估结果给 Excel 用 CSVResponse；将来车联网模拟要给旧系统喂 XML 报文时，自定义 XMLResponse 比每个接口手拼字符串干净。

## 核心要点展开

- **render(content) 是钩子**：框架把返回值交给 render 转字节，media_type 声明内容类型。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **default_response_class 全局换**：FastAPI(default_response_class=...) 或路由级覆盖。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **ORJSON/HTML/文件都是现成的**：ORJSONResponse 提速、HTMLResponse 发页面、FileResponse 发文件，先用现成再自造。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **自定义格式要配文档**：OpenAPI 里 content 类型跟着 media_type 走，客户端才知道怎么解析。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **别为炫技自造**：JSON 够用时自定义响应只增加维护面。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. 写一个 CSVResponse

继承 Response，类属性 media_type='text/csv'，render 里把 list[dict] 拼成 CSV 字节。接口 return 列表即可，格式转换收敛在一处。

```python
class CSVResponse(Response):
    media_type = 'text/csv'
    def render(self, content) -> bytes:
        rows = [','.join(map(str, r.values())) for r in content]
        return ('\n'.join(rows)).encode()
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. 路由级与应用级

单个接口用 response_class=CSVResponse；整个应用都吐同一种格式才设 default_response_class，混搭时逐接口声明更清楚。

```python
@app.get('/report', response_class=CSVResponse)
def report(): return [{'a': 1}]
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. 现成响应类速查

JSONResponse 默认、HTMLResponse 页面、PlainTextResponse 文本、FileResponse 文件（带 range 支持）、StreamingResponse 流。先查现成，再考虑自造。

```python
from fastapi.responses import HTMLResponse, FileResponse
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **render 返回 str 而非 bytes**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **media_type 写错，客户端按错格式解析**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **全局 default_response_class 换掉后普通接口也变格式**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **CSV 里含逗号/换行的字段没转义（正经用 csv 模块）**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter：导出评估结果给 Excel 用 CSVResponse；将来车联网模拟要给旧系统喂 XML 报文时，自定义 XMLResponse 比每个接口手拼字符串干净。

动手顺序：先跑通示例，再把同样的写法搬到 agent-starter 的一个真实接口上，跑现有测试确认不回归，最后在清单打勾。

## 与前后节的关系

本节不是孤立技巧：往前它复用阶段1的路径操作、依赖注入与响应模型，往后它会被安全、中间件、子应用与代理部署反复用到。学的时候把接口分层想清楚——装饰器管契约、依赖管前置、函数管业务、响应管输出——后面每一节都是在某一层上做文章。

如果本节与项目当前进度暂时无关，先理解概念与坑，示例跑通即可；等真正用到时回看详细版对应小节，不要提前把复杂写法塞进主干代码。

## 验收标准

1. 不看示例，能口头讲清本节解决的问题与不用它的代价。
2. 示例独立跑通，且能解释每条断言在验证什么。
3. 能指出本节写法搬进 agent-starter 时改哪个接口、影响哪些现有测试。
4. 常见坑至少能复述两条，并知道各自的排查入口。

## 本章自检

- [ ] 能写出一个自定义 Response 子类
- [ ] 知道 response_class 与 default_response_class 区别
- [ ] 先查现成响应类再自造
- [ ] 示例 `examples/stage2/05_custom_response.py` 能独立跑通并看懂每条断言
