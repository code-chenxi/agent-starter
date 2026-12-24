# 类作为依赖

清单：[阶段1 29-dependencies-classes-as-dependencies](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/dependencies/classes-as-dependencies/

## 本节目标

- 会用类本身作依赖，把一组参数打包成有类型提示的对象。
- 会用可调用类实例作带配置、带状态的依赖。
- 理解实例状态的作用域与多进程部署的限制。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 方式一类本身作依赖：`page: Annotated[Pagination, Depends(Pagination)]`，框架用查询参数构造实例注入。
- 简写 `Annotated[Pagination, Depends()]` 省略类名，框架按类型推断，签名更干净。
- `__init__` 里照样写 `Query(0, ge=0)` 等校验，失败 422，文档自动带上参数。
- 实例字段访问有类型提示：`page.skip/page.limit`，比上一节返回 dict 更稳、好重构。
- 方式二可调用实例：`limiter = RateLimiter(max_calls=2)` 后 `Depends(limiter)`，构造时带配置、`__call__` 处理每请求。
- 实例跨请求保持状态：限流计数就是靠它；但**状态在单进程内存里**，多 worker 部署时每进程一份，正式限流要用共享存储。
- 固定配置查询同理：`FixedContentQuery("open-sesame")` 把期望值在构造时定死，`__call__` 只收请求参数。
- 选型：参数打包成对象用方式一；带配置/状态的行为用方式二；无状态纯逻辑用普通函数依赖即可。
- 类比 Spring：方式一像请求作用域 Bean，方式二像带配置的单例组件。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

在深入探究 **依赖注入** 系统之前，让我们升级之前的例子。

### 来自前一个例子的`dict` { #a-dict-from-the-previous-example }

在前面的例子中, 我们从依赖项 ("可依赖对象") 中返回了一个 `dict`:

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}

@app.get("/items/")
async def read_items(commons: Annotated[dict, Depends(common_parameters)]):
    return commons

@app.get("/users/")
async def read_users(commons: Annotated[dict, Depends(common_parameters)]):
    return commons
```

但是后面我们在路径操作函数的参数 `commons` 中得到了一个 `dict`。

我们知道编辑器不能为 `dict` 提供很多支持(比如补全)，因为编辑器不知道 `dict` 的键和值类型。

对此，我们可以做的更好...

### 什么构成了依赖项 { #what-makes-a-dependency }

到目前为止，你看到的依赖项都被声明为函数。

但这并不是声明依赖项的唯一方法(尽管它可能是更常见的方法)。

关键因素是依赖项应该是 "可调用对象"。

Python 中的 "**可调用对象**" 是指任何 Python 可以像函数一样 "调用" 的对象。

所以，如果你有一个对象 `something` (可能*不是*一个函数)，你可以 "调用" 它(执行它)，就像：

```Python
something()
```

或者

```Python
something(some_argument, some_keyword_argument="foo")
```

这就是 "可调用对象"。

### 类作为依赖项 { #classes-as-dependencies_1 }

你可能会注意到，要创建一个 Python 类的实例，你可以使用相同的语法。

举个例子:

```Python
class Cat:
    def __init__(self, name: str):
        self.name = name

fluffy = Cat(name="Mr Fluffy")
```

在这个例子中, `fluffy` 是一个 `Cat` 类的实例。

为了创建 `fluffy`，你调用了 `Cat` 。

所以，Python 类也是 **可调用对象**。

因此，在 **FastAPI** 中，你可以使用一个 Python 类作为一个依赖项。

实际上 FastAPI 检查的是它是一个 "可调用对象"（函数，类或其他任何类型）以及定义的参数。

如果你在 **FastAPI** 中传递一个 "可调用对象" 作为依赖项，它将分析该 "可调用对象" 的参数，并以处理路径操作函数的参数的方式来处理它们。包括子依赖项。

这也适用于完全没有参数的可调用对象。这与不带参数的路径操作函数一样。

所以，我们可以将上面的依赖项 "可依赖对象" `common_parameters` 更改为类 `CommonQueryParams`:

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

fake_items_db = [{"item_name": "Foo"}, {"item_name": "Bar"}, {"item_name": "Baz"}]

class CommonQueryParams:
    def __init__(self, q: str | None = None, skip: int = 0, limit: int = 100):
        self.q = q
        self.skip = skip
        self.limit = limit

@app.get("/items/")
async def read_items(commons: Annotated[CommonQueryParams, Depends(CommonQueryParams)]):
    response = {}
    if commons.q:
        response.update({"q": commons.q})
    items = fake_items_db[commons.skip : commons.skip + commons.limit]
    response.update({"items": items})
    return response
```

注意用于创建类实例的 `__init__` 方法：

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

fake_items_db = [{"item_name": "Foo"}, {"item_name": "Bar"}, {"item_name": "Baz"}]

class CommonQueryParams:
    def __init__(self, q: str | None = None, skip: int = 0, limit: int = 100):
        self.q = q
        self.skip = skip
        self.limit = limit

@app.get("/items/")
async def read_items(commons: Annotated[CommonQueryParams, Depends(CommonQueryParams)]):
    response = {}
    if commons.q:
        response.update({"q": commons.q})
    items = fake_items_db[commons.skip : commons.skip + commons.limit]
    response.update({"items": items})
    return response
```

...它与我们以前的 `common_parameters` 具有相同的参数：

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}

@app.get("/items/")
async def read_items(commons: Annotated[dict, Depends(common_parameters)]):
    return commons

@app.get("/users/")
async def read_users(commons: Annotated[dict, Depends(common_parameters)]):
    return commons
```

这些参数就是 **FastAPI** 用来 "处理" 依赖项的。

在两个例子下，都有：

* 一个可选的 `q` 查询参数，是 `str` 类型。
* 一个 `skip` 查询参数，是 `int` 类型，默认值为 `0`。
* 一个 `limit` 查询参数，是 `int` 类型，默认值为 `100`。

在两个例子下，数据都将被转换、验证、在 OpenAPI schema 上文档化，等等。

### 使用它 { #use-it }

现在，你可以使用这个类来声明你的依赖项了。

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

fake_items_db = [{"item_name": "Foo"}, {"item_name": "Bar"}, {"item_name": "Baz"}]

class CommonQueryParams:
    def __init__(self, q: str | None = None, skip: int = 0, limit: int = 100):
        self.q = q
        self.skip = skip
        self.limit = limit

@app.get("/items/")
async def read_items(commons: Annotated[CommonQueryParams, Depends(CommonQueryParams)]):
    response = {}
    if commons.q:
        response.update({"q": commons.q})
    items = fake_items_db[commons.skip : commons.skip + commons.limit]
    response.update({"items": items})
    return response
```

**FastAPI** 调用 `CommonQueryParams` 类。这将创建该类的一个 "实例"，该实例将作为参数 `commons` 被传递给你的函数。

### 类型注解 vs `Depends` { #type-annotation-vs-depends }

注意，我们在上面的代码中编写了两次`CommonQueryParams`：

**Python**

```Python
commons: Annotated[CommonQueryParams, Depends(CommonQueryParams)]
```

**Python 未使用 Annotated**

/// tip | 提示

尽可能使用 `Annotated` 版本。

///

```Python
commons: CommonQueryParams = Depends(CommonQueryParams)
```

最后的 `CommonQueryParams`:

```Python
... Depends(CommonQueryParams)
```

...实际上是 **FastAPI** 用来知道依赖项是什么的。

FastAPI 将从依赖项中提取声明的参数，这才是 FastAPI 实际调用的。

---

在本例中，第一个 `CommonQueryParams` ：

**Python**

```Python
commons: Annotated[CommonQueryParams, ...
```

**Python 未使用 Annotated**

/// tip | 提示

尽可能使用 `Annotated` 版本。

///

```Python
commons: CommonQueryParams ...
```

...对于 **FastAPI** 没有任何特殊的意义。FastAPI 不会使用它进行数据转换、验证等 (因为对于这，它使用 `Depends(CommonQueryParams)`)。

你实际上可以只这样编写:

**Python**

```Python
commons: Annotated[Any, Depends(CommonQueryParams)]
```

**Python 未使用 Annotated**

/// tip | 提示

尽可能使用 `Annotated` 版本。

///

```Python
commons = Depends(CommonQueryParams)
```

...就像:

```python
from typing import Annotated, Any

from fastapi import Depends, FastAPI

app = FastAPI()

fake_items_db = [{"item_name": "Foo"}, {"item_name": "Bar"}, {"item_name": "Baz"}]

class CommonQueryParams:
    def __init__(self, q: str | None = None, skip: int = 0, limit: int = 100):
        self.q = q
        self.skip = skip
        self.limit = limit

@app.get("/items/")
async def read_items(commons: Annotated[Any, Depends(CommonQueryParams)]):
    response = {}
    if commons.q:
        response.update({"q": commons.q})
    items = fake_items_db[commons.skip : commons.skip + commons.limit]
    response.update({"items": items})
    return response
```

但是声明类型是被鼓励的，因为那样你的编辑器就会知道将传递什么作为参数 `commons` ，然后它可以帮助你完成代码，类型检查，等等：

![官方示意图](../assets/29-dependencies-classes-as-dependencies-official-image02.png)

### 快捷方式 { #shortcut }

但是你可以看到，我们在这里有一些代码重复了，编写了`CommonQueryParams`两次：

**Python**

```Python
commons: Annotated[CommonQueryParams, Depends(CommonQueryParams)]
```

**Python 未使用 Annotated**

/// tip | 提示

尽可能使用 `Annotated` 版本。

///

```Python
commons: CommonQueryParams = Depends(CommonQueryParams)
```

**FastAPI** 为这些情况提供了一个快捷方式，在这些情况下，依赖项 *明确地* 是一个类，**FastAPI** 将 "调用" 它来创建类本身的一个实例。

对于这些特定的情况，你可以按如下操作：

不是写成这样：

**Python**

```Python
commons: Annotated[CommonQueryParams, Depends(CommonQueryParams)]
```

**Python 未使用 Annotated**

/// tip | 提示

尽可能使用 `Annotated` 版本。

///

```Python
commons: CommonQueryParams = Depends(CommonQueryParams)
```

...而是这样写:

**Python**

```Python
commons: Annotated[CommonQueryParams, Depends()]
```

**Python 未使用 Annotated**

/// tip | 提示

尽可能使用 `Annotated` 版本。

///

```Python
commons: CommonQueryParams = Depends()
```

你声明依赖项作为参数的类型，并使用不带任何参数的 `Depends()`，而不必在 `Depends(CommonQueryParams)` 中*再次*编写完整的类。

同样的例子看起来像这样：

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

fake_items_db = [{"item_name": "Foo"}, {"item_name": "Bar"}, {"item_name": "Baz"}]

class CommonQueryParams:
    def __init__(self, q: str | None = None, skip: int = 0, limit: int = 100):
        self.q = q
        self.skip = skip
        self.limit = limit

@app.get("/items/")
async def read_items(commons: Annotated[CommonQueryParams, Depends()]):
    response = {}
    if commons.q:
        response.update({"q": commons.q})
    items = fake_items_db[commons.skip : commons.skip + commons.limit]
    response.update({"items": items})
    return response
```

... **FastAPI** 会知道怎么处理。

> **提示：提示**
>
>
> 如果这看起来更加混乱而不是更加有帮助，那么请忽略它，你不*需要*它。
>
> 这只是一个快捷方式。因为 **FastAPI** 关心的是帮助你减少代码重复。
>

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
class FixedContentQueryChecker:<br>
&nbsp;&nbsp;&nbsp;&nbsp;def __init__(self, fixed_content: str):<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.fixed_content = fixed_content<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">def __call__(self, q: str = &quot;&quot;):</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return self.fixed_content in q<br>
<br>
<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">checker = FixedContentQueryChecker(&quot;bar&quot;)</span><br>
@app.get(&quot;/query-checker/&quot;)<br>
def read_query_check(fixed: Annotated[bool,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Depends(checker)</span>]): ...
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">__call__</b>：官方：类实例可调用就能作依赖，__init__ 收配置、__call__ 收请求参数</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">带配置的实例</b>：同一类不同配置造不同依赖，如限流器不同阈值</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">Depends(实例)</b>：传实例不是类，状态跨请求共享要注意</span></div>
</div>
</div>

## 增补：一问一答

**问**：类作依赖时注入的是什么，参数从哪来？

<details><summary>看答案</summary>
注入类实例，`__init__` 参数按 Query/Header 等规则从请求解析。
</details>

**问**：可调用实例依赖比普通函数多什么能力？

<details><summary>看答案</summary>
构造时带配置、实例保持跨请求状态，`__call__` 处理每请求。
</details>

**问**：内存限流器在多 worker 部署时有什么问题？

<details><summary>看答案</summary>
每进程一份计数，总限额被放大且不准确，正式版要用共享存储。
</details>

## 增补：项目对照（agent-starter）

- 分页升级为 `Pagination` 类，会话、工具、历史记录列表共用。
- Agent 接口演示版限流用可调用类；正式版计数迁共享存储并按用户计，超限回 429 带 Retry-After（24 节）。
- 工具注册表、模型客户端这类带配置对象，构造时注入配置、作为依赖提供给接口，测试时替换成假实现。
- 状态类依赖写测试时注意隔离：每个用例新建实例或重置计数。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**类本身或可调用实例都能作依赖**。__init__ 固定配置、__call__ 处理请求，状态作用域要想清楚。

## 本章自检

- [ ] 能写 Pagination 类依赖并用 Depends() 简写注入。
- [ ] 能写带配置的可调用实例依赖并解释状态如何跨请求保持。
- [ ] 能说清内存状态在多 worker 下的问题与正式方案。
- [ ] 运行示例，确认分页、限流 429、固定查询三处断言通过。
