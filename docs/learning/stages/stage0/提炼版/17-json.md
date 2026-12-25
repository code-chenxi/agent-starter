# 阶段 0-17：JSON 数据格式（清单 0.12）

02-复习版。01-学习版见 `../详细版/17-json.md`。配套代码：`examples/stage0/17_json.py`。

- **JSON 是文本数据格式**：对象 `{}`、数组 `[]`、字符串双引号、数字、true/false、null。和 Python 字典/列表几乎一一对应。
- 转换：`json.dumps(obj)` 对象转字符串，`json.loads(s)` 字符串转对象；`json.dump/load` 直接读写文件。
- 对应关系：dict↔object、list↔array、str↔string、int/float↔number、True↔true、None↔null。元组转 JSON 变数组，回来是列表。
- 中文输出：`ensure_ascii=False` 保留中文，否则转成 \uXXXX 转义（也能解析）。
- 键必须是字符串；不支持注释、尾逗号、单引号，格式错抛 JSONDecodeError。
- 美化输出 `indent=2`；排序 `sort_keys=True` 便于对比。
- 项目对照：请求体、响应体、模型输出、工具参数全是 JSON；解析外部 JSON 先 try，失败走校验错误。

## 自测题

1. dumps 和 loads 方向？
2. True/None 在 JSON 里是什么？
3. ensure_ascii=False 起什么作用？

<details><summary>答案</summary>

1. dumps 对象转字符串，loads 字符串转对象。
2. true 和 null。
3. 中文原样输出不转义。

</details>
