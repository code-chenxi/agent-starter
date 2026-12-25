# 全局依赖

清单：[阶段1 32-dependencies-global-dependencies](../../fastapi-prerequisites.md#阶段-1教程-用户指南)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/dependencies/global-dependencies/（MIT 许可）

## 本节目标

- 会把 dependencies 写进 FastAPI(...) 声明应用级全局依赖。
- 理解全局依赖对全部路径操作生效。
- 知道全局依赖的写法与装饰器 dependencies 相同，可做统一校验并触发异常。

有时，我们要为整个应用添加依赖项。

通过与[将 `dependencies` 添加到*路径操作装饰器*](https://fastapi.tiangolo.com/zh/tutorial/dependencies-in-path-operation-decorators/) 类似的方式，可以把依赖项添加至整个 `FastAPI` 应用。

这样一来，就可以为所有*路径操作*应用该依赖项：

```python
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException

async def verify_token(x_token: Annotated[str, Header()]):
    if x_token != "fake-super-secret-token":
        raise HTTPException(status_code=400, detail="X-Token header invalid")

async def verify_key(x_key: Annotated[str, Header()]):
    if x_key != "fake-super-secret-key":
        raise HTTPException(status_code=400, detail="X-Key header invalid")
    return x_key

app = FastAPI(dependencies=[Depends(verify_token), Depends(verify_key)])

@app.get("/items/")
async def read_items():
    return [{"item": "Portal Gun"}, {"item": "Plumbus"}]

@app.get("/users/")
async def read_users():
    return [{"username": "Rick"}, {"username": "Morty"}]
```

[将 `dependencies` 添加到*路径操作装饰器*](https://fastapi.tiangolo.com/zh/tutorial/dependencies-in-path-operation-decorators/) 一章的思路均适用于全局依赖项， 在本例中，这些依赖项可以用于应用中的所有*路径操作*。

## 为一组路径操作定义依赖项 { #dependencies-for-groups-of-path-operations }

稍后，[大型应用 - 多文件](https://fastapi.tiangolo.com/zh/tutorial/..tutorial/bigger-applications/)一章中会介绍如何使用多个文件创建大型应用程序，在这一章中，你将了解到如何为一组*路径操作*声明单个 `dependencies` 参数。

## 总结

一句话：**全局依赖写在 FastAPI(dependencies=[...])，全站生效**。适合统一鉴权，但公开接口（健康检查/登录）要分域规划。
