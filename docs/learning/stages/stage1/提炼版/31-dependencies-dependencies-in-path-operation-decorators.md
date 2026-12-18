# 装饰器中的依赖（清单 阶段1 31-dependencies-dependencies-in-path-operation-decorators）

提炼版。详细版见 `../详细版/31-dependencies-dependencies-in-path-operation-decorators.md`。
配套代码：`examples/stage1/31_dependencies_dependencies_in_path_operation_decorators.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-dependencies-in-path-operation-decorators/

## 一句话

**只校验、不要返回值的依赖放进装饰器 `dependencies=[...]` 列表**，接口签名保持干净，校验照常拦截。

## 要点

- 写法：`@app.get("/items/", dependencies=[Depends(verify_token), Depends(verify_key)])`，列表里可放多个。
- 执行顺序：按列表顺序依次跑，任一抛 `HTTPException` 立即短路，后面的依赖与接口函数都不执行。
- 与参数依赖的区别：参数依赖把返回值注入接口；装饰器依赖返回值被丢弃，纯为副作用（校验、日志、限流）。
- **需要返回值就别放装饰器**：当前用户对象这类要用的数据，仍写参数依赖（28/30 节）。
- 依赖函数的参数规则不变：照样声明 `Header/Query`，校验失败回对应错误码，参数进 OpenAPI 文档。
- 路由器级同理：`APIRouter(prefix="/admin", dependencies=[...])`，组内接口共享校验，不必逐个声明。
- 三个层级别混：接口装饰器管单个、路由器管一组、应用全局管全部（32 节）。
- 典型用途：token/key 双头校验、IP 白名单、请求日志、维护模式开关。
- 类比 Spring：像方法上的 `@PreAuthorize` 注解，只管放行与否、不传数据。

## 最小代码

```python
def verify_token(x_token: Annotated[str | None, Header()] = None):
    if x_token != "secret-token":
        raise HTTPException(status_code=403, detail="X-Token header invalid")

def verify_key(x_key: Annotated[str | None, Header()] = None):
    if x_key != "secret-key":
        raise HTTPException(status_code=403, detail="X-Key header invalid")

@app.get("/items/", dependencies=[Depends(verify_token), Depends(verify_key)])
def list_items():
    return [{"name": "item-1"}]
```

## 项目对照（agent-starter）

- 工具管理、会话删除等敏感接口加装饰器校验，不污染业务签名。
- admin 组接口用路由器级依赖统一拦，新增接口自动受保护，不怕漏加。
- 需要当前用户数据的接口仍用参数依赖；只判放行的用装饰器，两者可同接口并存。
- 校验错误码保持一致：凭证问题 401/403 按 30 节分工，别每个依赖自创。

## 自测题

1. 装饰器依赖与参数依赖的核心区别？
2. 列表里第一个依赖抛错，第二个还执行吗？
3. 路由器级 dependencies 管哪些接口？

<details><summary>答案</summary>

1. 装饰器依赖返回值被丢弃、纯校验；参数依赖把返回值注入接口使用。
2. 不执行，抛错即短路，接口函数也不执行。
3. 该路由器下全部接口，共享同一组校验。

</details>

## 延伸

官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-dependencies-in-path-operation-decorators/ 下一节 32 把依赖提到应用全局。
