# 全局依赖（清单 阶段1 32-dependencies-global-dependencies）

详细版。提炼版见 `../提炼版/32-dependencies-global-dependencies.md`。
配套代码：`examples/stage1/32_dependencies_global_dependencies.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-global-dependencies/

## 学习目标

- 会声明应用级全局依赖，理解它对全部接口生效。
- 能规划公开/用户/admin 三层校验的路由器划分。
- 理解全局、路由器、接口三层依赖的执行顺序。

## 1. 应用级全局依赖

```python
def verify_token(x_token: Annotated[str | None, Header()] = None):
    if x_token != "secret-token":
        raise HTTPException(status_code=403, detail="X-Token header invalid")

app = FastAPI(dependencies=[Depends(verify_token)])

@app.get("/items/")
def list_items():
    return [{"name": "item-1"}]
```

声明在 `FastAPI(...)` 构造参数里，**所有接口每个请求先执行它**，接口本身不用再声明。示例验证：`/items/` 与 `/users/` 都没单独声明，无 token 时双双 403。
价值是防漏：新增接口自动受保护，不依赖开发者记得加校验。类比 Spring 的全局过滤器/拦截器，管全部请求。

## 2. 与路由器级叠加

```python
admin_router = APIRouter(prefix="/admin", dependencies=[Depends(verify_key)])
app.include_router(admin_router)
```

admin 组接口要先过全局 verify_token，再过路由器级 verify_key，两层都过才进接口。示例验证只有 token 时 `/admin/stats` 仍 403，双头齐全才 200。
执行顺序自外向内：**全局 → 路由器 → 接口装饰器 → 参数依赖链**，任一层抛错短路。便宜的校验放外层先拦，贵的放内层。

## 3. 公开接口的规划问题

全局鉴权有个经典死锁：登录接口本身被拦住，用户永远拿不到 token；健康检查被拦，探活永远失败。解法按优先级：

- **分域路由器**：应用级不挂鉴权，改在用户组/admin 组路由器上挂，公开组（登录、健康检查、文档）不挂。权限划分即路由器划分，最清晰。
- **拆子应用**：公开部分单独一个 FastAPI 应用挂载（进阶 sub-applications），隔离更彻底。
- **依赖里按路径放行**：在 verify 里判断 request.url.path 跳过公开路径。能用但脆弱，路径改名就漏，属下策。
先想清哪些接口必须公开，再决定依赖挂哪层——这是架构决策，不是编码细节。

## 4. 全局依赖适合与不适合

适合：全站鉴权、租户解析、维护模式开关、统一请求日志/限流（纯校验或副作用）。
不适合：需要返回值给业务用的数据（当前用户对象）——那是参数依赖；只对部分接口生效的校验——那是路由器/接口级。
日志与耗时统计这类横切关注，全局依赖与中间件（39 节）都能做：中间件能拿到完整请求/响应并改响应头，依赖能用参数校验与文档生成，按需求选。

## 5. 落到 agent-starter

- 服务对内时：全局鉴权一处声明，`/agent`、会话、工具接口全受保护。
- `/health` 必须公开给探活，登录接口必须公开给未登录用户——按第 3 节分域：公开路由器不挂、用户路由器挂鉴权、admin 路由器再叠一层。
- 配额检查不适合全局：它依赖当前用户且只管 Agent 类接口，放参数依赖链（30 节）更准。
- 测试时用 dependency_overrides 替换全局鉴权（阶段2 testing-dependencies），接口测试不必带真实 token。

## 6. 常见坑

- **全局鉴权拦住登录/健康检查**：先规划公开接口再挂全局。
- **依赖里按路径放行**：脆弱下策，改分域路由器。
- **全局依赖做重活**：每请求都跑，查库要缓存、日志要异步，别拖慢全站。
- **三层重复声明同一依赖**：缓存去重执行但代码冗余，留最外层一处。

## 7. 一个分域划分示例

把接口按校验强度分三组，路由器即边界：

```python
public_router = APIRouter(tags=["public"])                      # 登录、健康检查
user_router = APIRouter(tags=["user"],
                        dependencies=[Depends(verify_token)])   # 登录用户
admin_router = APIRouter(prefix="/admin", tags=["admin"],
                         dependencies=[Depends(verify_token),
                                       Depends(verify_key)])    # 管理员双验
app.include_router(public_router)
app.include_router(user_router)
app.include_router(admin_router)
```

新增接口先想它属于哪组、放进对应路由器，校验自动跟上，不靠逐个接口自觉。
文档 tags 与路由器同步分组，调用方看文档就能分辨哪些接口要带凭证。
若全站确实无公开接口（如纯内网服务），才把校验提到应用级全局，省掉每组重复声明。

## 本章自检

- [ ] 能写应用级全局依赖并验证未声明接口也受管。
- [ ] 能说清公开接口的三种解法及优先级。
- [ ] 能说清三层依赖执行顺序。
- [ ] 运行示例，确认全局拦截、带 token 放行、admin 双层三组断言通过。

官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-global-dependencies/
