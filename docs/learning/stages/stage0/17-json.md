# 阶段0 Python 学习 · 17：JSON 数据格式（清单 0.12）

> 参考来源：json.org 的 JSON 格式定义与 Python 官方文档的 `json` 模块说明；配套代码：`python-lab/17-json/main.py`。本文为原创表述，仅借鉴概念框架，不复制原文。

## 本节目标

- 说清 JSON 的数据类型与 Python 类型的对应关系；
- 熟练使用 dumps/loads 与 dump/load，并知道 ensure_ascii、indent 的作用；
- 知道哪些 Python 对象不能直接序列化、该怎么处理；
- 解析外部 JSON 时养成先 try 的习惯。

## JSON 长什么样

```json
{"name": "ada", "age": 28, "tools": ["calc", "search"], "vip": true, "note": null}
```

对象是键值对、数组是有序列表、字符串必须双引号、数字不带引号、布尔 true/false 小写、空值 null。**它和 Python 字典/列表几乎一一对应**，所以 API 数据交换默认用它：跨语言、人类可读、解析快。

对应关系：dict↔object、list/tuple↔array、str↔string、int/float↔number、True/False↔true/false、None↔null。注意元组转过去变数组，解析回来是列表，类型不完全往返。

## 转换 API

```python
import json
s = json.dumps({"name": "小明"}, ensure_ascii=False)  # 对象→字符串
obj = json.loads(s)                                    # 字符串→对象
with open("data.json", "w", encoding="utf-8") as f:
    json.dump(obj, f, ensure_ascii=False, indent=2)    # 直接写文件
with open("data.json", encoding="utf-8") as f:
    obj2 = json.load(f)                                # 直接读文件
```

dumps/loads 带 s 表示 string 版。**ensure_ascii**：默认 True，非 ASCII 字符转义成 `\uXXXX`，合法但人看不懂；设 False 让中文原样输出，写文件时记得配 `encoding="utf-8"`。**`indent`**：设为 2 美化排版，调试和存文件用；网络传输不用 indent 省体积，默认输出就是紧凑的一行。

## 格式严格性

JSON 不支持注释、尾逗号、单引号字符串、未加引号的键。格式错 `json.loads` 抛 JSONDecodeError（ValueError 子类）。**解析外部 JSON 必须 try**：模型输出、第三方接口返回都可能不是合法 JSON，先接住再走校验/重试，不要假设它一定对。

键必须是字符串，Python 字典的整数键转 JSON 会变字符串键。

## 不能直接序列化的对象

**datetime、set、bytes、自定义对象不能直接 dumps**，会抛 TypeError：

```python
import json
from datetime import datetime

json.dumps({"at": datetime.now()})               # TypeError
json.dumps({"at": datetime.now().isoformat()})   # 先转 ISO 字符串，推荐
json.dumps({"at": datetime.now()}, default=str)  # 或用 default 兜底转换
```

日期优先用 `isoformat()` 转字符串，对方能明确解析；`default=str` 是兜底，什么都转字符串，但格式不可控，只适合日志之类不讲究的场景。自定义对象同理，先转成字典再 dumps（Pydantic 模型用 `model_dump()`，见第 19 节）。

## 动手练习

1. 跑 `python-lab/17-json/main.py`，对比 ensure_ascii 开/关时中文的输出差异；
2. 把示例里的 indent 去掉，看输出变成什么样，想想哪种适合发网络、哪种适合存文件；
3. 试着 dumps 一个带 datetime 的字典，先看报错，再用 isoformat() 修好。

## 常见坑

- 用单引号、尾逗号、注释写 JSON，解析直接报错——那是 Python 字典的写法，不是 JSON；
- 中文变成 `\uXXXX` 以为是乱码，其实是 ensure_ascii 默认转义，解析回来完全正常；
- 整数键字典往返后键变成字符串，`obj[1]` 取不到，要用 `obj["1"]`；
- 解析模型或第三方返回的 JSON 不 try，格式一错程序就崩；
- 写 JSON 文件忘了 `encoding="utf-8"`，在 Windows 上容易出编码问题。

## 项目对照

请求体进、响应体出、工具参数、模型结构化输出，全是 JSON。FastAPI+Pydantic 自动做 JSON 与模型互转，你写模型字段就是在定义 JSON 结构。

## 小结

JSON 是跨语言的数据交换格式，和 Python 字典/列表近乎一一对应，但类型不完全往返、格式严格、日期等对象要先转换。dumps/loads 处理字符串、dump/load 处理文件，ensure_ascii 管中文显示、indent 管排版。

## 本章自检

1. dumps/loads 与 dump/load 区别？
2. 元组进 JSON 再回来变成什么？
3. 解析模型返回的 JSON 为什么必须 try？
4. datetime 为什么不能直接 dumps？怎么办？
5. ensure_ascii=False 解决什么问题？不设会出错吗？

<details><summary>答案</summary>

1. 带 s 处理字符串，不带 s 处理文件对象。
2. 列表。
3. 外部数据可能格式错误，抛 JSONDecodeError 要接住处理。
4. JSON 没有日期类型，抛 TypeError；先 isoformat() 转字符串，或用 default 兜底。
5. 让中文原样输出；不设只是转义成 \uXXXX，解析结果一样，不算错。

</details>
