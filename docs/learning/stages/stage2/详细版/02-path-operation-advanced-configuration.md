# 路径操作高级配置（清单 阶段2 02-path-operation-advanced-configuration）

> 官方：https://fastapi.tiangolo.com/advanced/path-operation-advanced-configuration/
> 提炼版：`docs/learning/stages/stage2/提炼版/02-path-operation-advanced-configuration.md`，示例：`examples/stage2/02_path_operation_advanced_configuration.py`

## 这节解决什么问题

装饰器参数里藏着文档与契约的控制钮：operation_id、deprecated、include_in_schema、openapi_extra，不改逻辑只改契约。

对照 agent-starter：/healthz 用 include_in_schema=False 藏起来；/chat 给固定 operation_id='chat'，将来生成前端客户端时方法名不乱跳；旧版接口标 deprecated 而不是直接删。

## 核心要点展开

- **operation_id 要稳定唯一**：客户端代码生成靠它命名方法，改名等于破坏兼容；不写则自动生成但可能撞名。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **deprecated 只标记不下线**：文档里划线提示，接口照常可用；真下线要靠版本与公告。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **include_in_schema=False 藏接口**：健康检查、内部回调不进 OpenAPI，但路由依然存在、依然能被访问。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **summary/description 分工**：summary 一行进列表，description 支持 Markdown 进详情页。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **tags 决定文档分组**：同 tag 归一组，顺序按首次出现；APIRouter 上可统一打。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **openapi_extra 是逃生舱**：标准参数表达不了的 OpenAPI 字段往里塞，慎用以免与框架生成冲突。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. operation_id 与客户端生成

将来用 openapi 生成 TS/Python 客户端时，operation_id 就是方法名。默认生成规则拼路径与方法名，路径一改方法名就变，所以对外接口应显式固定。

```python
@app.post('/chat', operation_id='chat')
def chat(): ...
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. 藏接口不等于关接口

include_in_schema=False 只是不写进文档，知道路径的人照样能调。内部接口该加鉴权还是要加，别把藏文档当安全措施。

```python
@app.get('/healthz', include_in_schema=False)
def healthz(): return {'ok': True}
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. deprecated 与版本演进

标 deprecated 后文档和生成客户端都会警告。正确节奏：新接口上线→旧接口标 deprecated→观察调用量→下个大版本删除。

```python
@app.get('/v1/chat', deprecated=True)
def old_chat(): ...
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **以为 include_in_schema=False 就访问不了**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **operation_id 随手改名，生成客户端全线报错**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **deprecated 标了却没人跟进删除，越积越多**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **openapi_extra 覆盖框架已生成的字段导致文档自相矛盾**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter：/healthz 用 include_in_schema=False 藏起来；/chat 给固定 operation_id='chat'，将来生成前端客户端时方法名不乱跳；旧版接口标 deprecated 而不是直接删。

动手顺序：先跑通示例，再把同样的写法搬到 agent-starter 的一个真实接口上，跑现有测试确认不回归，最后在清单打勾。

## 与前后节的关系

本节不是孤立技巧：往前它复用阶段1的路径操作、依赖注入与响应模型，往后它会被安全、中间件、子应用与代理部署反复用到。学的时候把接口分层想清楚——装饰器管契约、依赖管前置、函数管业务、响应管输出——后面每一节都是在某一层上做文章。

如果本节与项目当前进度暂时无关，先理解概念与坑，示例跑通即可；等真正用到时回看详细版对应小节，不要提前把复杂写法塞进主干代码。

## 验收标准

1. 不看示例，能口头讲清本节解决的问题与不用它的代价。
2. 示例独立跑通，且能解释每条断言在验证什么。
3. 能指出本节写法搬进 agent-starter 时改哪个接口、影响哪些现有测试。
4. 常见坑至少能复述两条，并知道各自的排查入口。

## 本章自检

- [ ] 能给对外接口固定 operation_id
- [ ] 知道藏文档≠鉴权
- [ ] 能说 deprecated 的正确下线节奏
- [ ] 示例 `examples/stage2/02_path_operation_advanced_configuration.py` 能独立跑通并看懂每条断言
