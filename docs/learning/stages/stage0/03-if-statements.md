# 阶段 0-03：if 语句（清单 0.1）

参考结构：《从入门到实践》第 5 章。配套代码：`examples/stage0/03_if_statements.py`。

## 条件测试

`==` 相等、`!=` 不等、`< <= > >=` 比较，结果是 bool。字符串比较大小写敏感，忽略大小写先 `.lower()`。`and`/`or` 组合条件（不是 `&&`/`||`）；`in`/`not in` 检查值是否在列表里。

## if / elif / else

```python
if age < 4:
    price = 0
elif age < 18:
    price = 25
else:
    price = 40
```

**elif 链只走第一个满足的分支**；多个独立 `if` 则每个都判断。需要「满足多个就做多个」用独立 if，需要「多选一」用 elif，别混。

## 列表与真值

**空列表为假、非空为真**，所以 `if requested:` 就能判空。真值表：`False`、`None`、`0`、`""`、`[]`、`{}` 为假，其余为真。处理用户点单这类场景：先查请求列表是否为空，再逐项查库存 `if topping in available`，缺货给明确提示而不是默默跳过——和项目里未知工具返回 422 是同一个思路：失败要明说。

三元表达式一行版：`"及格" if score >= 60 else "不及格"`。

## 自测题

1. `age = 20`，`age >= 18 and age < 65` 是什么？
2. elif 链和多个独立 if，执行行为区别？
3. `if []:` 走不走？`if [0]:` 呢？
4. `"Python".lower() == "python"` 是什么？

<details><summary>答案</summary>

1. True。
2. elif 只执行第一个满足的分支就跳出；独立 if 每个都判断、满足的都执行。
3. `[]` 为假不走；`[0]` 非空为真，走。
4. True。

</details>
