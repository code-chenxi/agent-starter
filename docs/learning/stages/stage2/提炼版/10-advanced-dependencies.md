# 高级依赖

清单：[阶段2 10-advanced-dependencies](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/advanced-dependencies/（MIT 许可）

## 本节目标

- 能写带参数的依赖工厂
- 能把分页做成类依赖
- 知道依赖缓存默认行为

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **依赖工厂传参数**：def make_guard(role): return 依赖函数——同一逻辑不同配置复用
- **类即依赖**：类 __init__ 收查询参数、__call__ 或实例本身作依赖，适合分页参数组
- **yield 依赖管释放**：yield 前获取、后释放，异常时也能清理（阶段1 33节）
- **挂载位置分层**：全局 app 级、路由级、接口级、参数级，越靠外影响面越大
- **依赖结果可缓存**：同一请求内同一依赖默认只执行一次，use_cache=False 可关
- **依赖里抛 HTTPException**：鉴权失败直接抛，接口函数根本不会执行

</details>

## 最小示例

```python
def require_role(role: str):
    def checker(user=Depends(current_user)):
        if user.role != role: raise HTTPException(403)
        return user
    return checker

@app.delete('/x', dependencies=[Depends(require_role('admin'))])
```

完整可运行示例：`examples/stage2/10_advanced_dependencies.py`

## 项目对照（agent-starter）

对照 agent-starter：分页参数做成类依赖给会话列表/评估记录共用；require_role('admin') 工厂给管理接口；数据库会话用 yield 依赖保证关闭。

## 一问一答（自测题）

**问**：依赖工厂解决什么？

<details><summary>看答案</summary>
同一依赖逻辑带不同配置复用。
</details>

**问**：类依赖的好处？

<details><summary>看答案</summary>
参数组打包，签名干净、文档仍展开。
</details>

**问**：同一依赖一请求跑几次？

<details><summary>看答案</summary>
默认一次，结果复用。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

依赖进阶三板斧：带参数的依赖工厂、类依赖、yield 资源释放，外加全局/路由级挂载位置的选择。

- 依赖工厂忘了 return 内层函数
- 全局依赖里做重活，所有接口一起变慢
