# 静态文件：挂载图片、CSS 与上传目录

清单：[阶段1 48-static-files](../../fastapi-prerequisites.md#阶段-1教程-用户指南)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/static-files/（MIT 许可）

## 本节目标

- 会用 app.mount() 把 StaticFiles 挂载到指定路径提供静态文件。
- 能说清挂载是添加独立子应用处理全部子路径，不进主应用的 OpenAPI 文档。
- 知道 directory、name 等参数可按应用需求调整。
- 知道托管前端时改用 app.frontend()，它底层也是 StaticFiles。

你可以使用 `StaticFiles` 从目录中自动提供静态文件。

> **提示：提示**
>
>
> 如果你需要托管前端，请改用 `app.frontend()`，可在[前端](https://fastapi.tiangolo.com/zh/tutorial/frontend/)中阅读相关内容。
>
> `app.frontend()` 底层使用 `StaticFiles`，并为前端提供了几个额外优势，例如处理客户端路由。
>

## 使用 `StaticFiles` { #use-staticfiles }

* 导入 `StaticFiles`。
* 将一个 `StaticFiles()` 实例“挂载”（Mount）到指定路径。

```python
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
```

> **注意：技术细节**
>
>
> 你也可以用 `from starlette.staticfiles import StaticFiles`。
>
> **FastAPI** 提供了和 `starlette.staticfiles` 相同的 `fastapi.staticfiles`，只是为了方便你这个开发者。但它确实直接来自 Starlette。
>

### 什么是“挂载”（Mounting） { #what-is-mounting }

“挂载”表示在特定路径添加一个完全“独立”的应用，然后负责处理所有子路径。

这与使用 `APIRouter` 不同，因为挂载的应用是完全独立的。主应用的 OpenAPI 和文档不会包含已挂载应用的任何内容，等等。

你可以在[高级用户指南](https://fastapi.tiangolo.com/zh/tutorial/.advanced/index/)中了解更多。

## 细节 { #details }

第一个 `"/static"` 指的是这个“子应用”将被“挂载”到的子路径。因此，任何以 `"/static"` 开头的路径都会由它处理。

`directory="static"` 指的是包含你的静态文件的目录名称。

`name="static"` 为它提供了一个可被 **FastAPI** 内部使用的名称。

这些参数都可以不是“`static`”，请根据你的应用需求和具体细节进行调整。

## 更多信息 { #more-info }

更多细节和选项请查阅 [Starlette 的静态文件文档](https://starlette.dev/staticfiles/)。

## 总结

一句话：**StaticFiles 挂目录直出文件，mount 是子应用挂载**。上传目录对外前想清安全边界，别挂敏感文件。
