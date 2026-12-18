# 路径参数数值校验（清单 阶段1 06-path-params-numeric-validations） ⭐

官方链接：https://fastapi.tiangolo.com/tutorial/path-params-numeric-validations/

路径参数除了转类型，还能限定数值范围：id 必须为正、页码不能为 0。用 `Annotated[int, Path(gt=0)]` 把范围校验写进声明。

## 核心要点

- **`Path()` 是路径参数版的 Query()**：`Annotated[int, Path(gt=0)]` 表示该路径参数必须大于 0。
- **数值约束四件套**：`gt` 大于、`ge` 大于等于、`lt` 小于、`le` 小于等于，对 int/float 都适用。
- **不满足范围返回 422**，和类型转换失败一样在进函数前拦截，detail 的 loc 指向 path。
- **Path() 也能带 title/description** 进文档，说明这个 id 是什么。
- **查询参数的数值校验同理用 Query(gt=...)**：如 limit 限定 1~100，防一次拉爆，写法与 Path 完全一致只是换函数名。
- **浮点参数同样可限范围**：如 temperature 路径/查询参数 ge=0, le=2。
- **范围校验不替代业务校验**：id>0 是格式层；id 对应的记录存不存在是业务层，要自己查后抛 404。

## 最小示例

```python
from typing import Annotated
from fastapi import Path, Query

@app.get("/calls/{call_id}")
def get_call(call_id: Annotated[int, Path(gt=0, title="调用记录 ID")]):
    return {"call_id": call_id}

@app.get("/calls")
def list_calls(limit: Annotated[int, Query(ge=1, le=100)] = 10):
    return {"limit": limit}
```

完整可运行示例：`examples/stage1/06_path_params_numeric_validations.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- 以后 /calls/{call_id}、/sessions/{session_id} 都应加 Path(gt=0)，负数 id 直接 422 不进业务代码。
- 历史列表 limit 用 Query(ge=1, le=100) 封顶，这是防滥用的基本功。
- temperature 若做查询参数，ge=0/le=2 与 LLM 接口的合法范围对齐，非法值在自家接口就拦掉。

## 自测题

1. Path(gt=0) 与 Path(ge=0) 区别？
   <details><summary>看答案</summary>
   gt 严格大于 0（0 不合法），ge 大于等于 0（0 合法）。
   </details>
2. id 合法但记录不存在，返回 422 还是 404？
   <details><summary>看答案</summary>
   404；422 是格式/范围校验，存在性是业务校验自己抛 HTTPException。
   </details>
3. limit 封顶用哪个函数？
   <details><summary>看答案</summary>
   查询参数用 Query(ge=1, le=100)，规则参数与 Path 相同。
   </details>
