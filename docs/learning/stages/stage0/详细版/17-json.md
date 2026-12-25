# 阶段 0-17 01-学习版：JSON 数据格式（清单 0.12）

02-复习版见 `../提炼版/17-json.md`。配套代码：`examples/stage0/17_json.py`。讲解均为自写。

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

dumps/loads 带 s 表示 string 版。`ensure_ascii=False` 让中文原样输出，默认转义成 \uXXXX 也能被解析但人看不懂。`indent=2` 美化排版，调试和存文件用；网络传输不用 indent 省体积。

## 格式严格性

JSON 不支持注释、尾逗号、单引号字符串、未加引号的键。格式错 `json.loads` 抛 JSONDecodeError（ValueError 子类）。**解析外部 JSON 必须 try**：模型输出、第三方接口返回都可能不是合法 JSON，先接住再走校验/重试，不要假设它一定对。

键必须是字符串，Python 字典的整数键转 JSON 会变字符串键。日期、自定义对象不能直接 dumps，要先转成字符串/字典，或用 default 参数指定转换。

## 项目对照

请求体进、响应体出、工具参数、模型结构化输出，全是 JSON。FastAPI+Pydantic 自动做 JSON 与模型互转，你写模型字段就是在定义 JSON 结构。

## 本章自检

1. dumps/loads 与 dump/load 区别？
2. 元组进 JSON 再回来变成什么？
3. 解析模型返回的 JSON 为什么必须 try？

<details><summary>答案</summary>

1. 带 s 处理字符串，不带 s 处理文件对象。
2. 列表。
3. 外部数据可能格式错误，抛 JSONDecodeError 要接住处理。

</details>
