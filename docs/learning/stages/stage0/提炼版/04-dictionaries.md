# 阶段 0-04：字典（清单 0.1）

参考结构：《从入门到实践》第 6 章。配套代码：`examples/stage0/04_dictionaries.py`。

## 创建与访问

字典是键→值映射：`{"color": "green", "points": 5}`。`d["color"]` 取值，**键不存在抛 `KeyError`**；`d.get("speed")` 取不到返回 None，还可给默认值 `d.get("speed", "unknown")`。**处理外部数据（模型输出、请求体）优先用 get** 或先校验，别假设键一定在。

添加/修改都是 `d["key"] = value`；`del d["key"]` 删除。字典很适合存对象状态，书中外星人例子：位置、速度都在一个字典里，按速度算移动距离再更新位置。

## 遍历

- `for k, v in d.items():` 键值对
- `for k in d.keys():` 只要键，可 `sorted()` 排序
- `for v in set(d.values()):` 只要值，set 去重

## 嵌套

三种常见形态：字典列表（多个同类对象）、字典里存列表（一个对象多个属性值）、字典里存字典（按 id 索引对象）。项目里模型输出 `{"tool": ..., "args": {"expr": ...}}` 就是字典套字典，`call["args"]["expr"]` 逐层取；`TOOLS` 是名字→函数的字典。

## 自测题

1. `d = {"a": 1}`，`d["b"]` 和 `d.get("b")` 区别？
2. 怎么遍历字典的键值对？
3. `set([1, 2, 2, 3])` 是什么？
4. `call = {"args": {"expr": "1+1"}}`，怎么取到 `"1+1"`？

<details><summary>答案</summary>

1. 前者抛 KeyError，后者返回 None。
2. `for k, v in d.items():`。
3. `{1, 2, 3}`，自动去重。
4. `call["args"]["expr"]`。

</details>
