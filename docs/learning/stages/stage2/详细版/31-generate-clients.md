# 生成客户端（清单 阶段2 31-generate-clients）

官方：https://fastapi.tiangolo.com/advanced/generate-clients/
示例：`examples/stage2/31_generate_clients.py`（本地模拟，未真运行生成器）

## 1. 为什么生成客户端
手写调用代码的问题：路径、参数、请求体结构全靠人记，接口一改调用方悄悄过期，类型错误运行时才爆。FastAPI 自动生成的 OpenAPI schema 把契约机器可读化，生成器据此产出带类型的客户端：方法签名即接口定义，传错参数编辑器就标红，接口变更重新生成即可发现不兼容。对照 Java：相当于用 OpenAPI Generator 从契约生成 Feign 客户端。

## 2. 工具与流程
- Python 客户端：openapi-python-client，生成带 httpx 的类型化客户端。
- 前端 TS：openapi-typescript（只生成类型）、orval（生成请求函数+类型）等。
- 通用：OpenAPI Generator 支持多语言。
流程：启动服务或导出 openapi.json → 生成器读取 → 产出代码包 → 调用方像调本地函数一样调接口。CI 里可加一步：schema 变更时重新生成并跑调用方测试，契约漂移立刻可见。

**本机现状**：未装任何生成器。示例导出 schema、打印 operation_id，并手写一个等价迷你客户端（方法名来自 operation_id、入参出参用 Pydantic 模型）演示生成物的形态；没有真运行生成工具。真生成时按02-复习版命令装工具跑即可。

## 3. schema 质量决定生成质量
- **operation_id**：生成方法名。缺省规则拼路径与方法，可能长且重名；显式写 `operation_id="run_agent"` 最稳，或用 FastAPI 的 generate_unique_id_function 统一规则。
- **响应模型**：写了 response_model 才有出参类型；返回裸 dict 的接口生成出来只能是 Any。
- **字段描述与示例**：description/examples 会进生成代码注释，调用方看得懂。
- **错误响应**：用 responses 声明 4xx 结构，生成客户端才能类型化处理错误。
一句话：生成客户端是把你写接口的认真程度放大给所有调用方看。

## 4. 生成代码的管理
生成物单独放目录/包，标注「自动生成勿手改」；需要定制（鉴权头、重试）通过生成器配置或在外层包一层，不要改生成文件。版本管理：schema 与生成物同仓提交，接口变更的 PR 里能看到客户端 diff，评审更直观。生成器版本也要锁定，避免升级导致全仓 diff 噪音。

## 5. 与手写客户端的取舍
接口少、调用方就一两个：手写薄封装够了，生成反而多一层工具链。接口多、多语言调用方、契约频繁变：生成收益明显。本项目现阶段属于前者，先把 operation_id/响应模型规范做好，保留将来生成的选项，不急着引入工具。

## 6. 联系本项目
/agent、/health 若将来给前端对接：生成 TS 客户端后，前端调 run_agent 有完整类型提示，字段改名编译期就报错。示例的迷你客户端演示了这种调用手感：`client.run_agent(AgentIn(text="你好"))` 返回 AgentOut 模型。

## 7. 契约测试的补充
生成客户端解决「调用方跟不跟得上」，契约测试解决「服务端改没改坏」。两者配合：服务端改接口 → schema diff 可见 → 重新生成 → 调用方测试跑一遍。学习项目做到 schema diff 可见就够，完整流水线是团队规模的事。

## 8. 常见生成问题
- 方法名怪/重名：operation_id 没规范。
- 出参全是 Any：响应模型没写。
- 生成失败：schema 里有生成器不支持的构造，先在 /docs 确认 schema 本身正常。
- 生成物与服务端版本不一致：把生成步骤进 CI 而不是靠人记得。

## 9. operation_id 规范建议
- 用动词+名词的蛇形命名：run_agent、list_tools、get_task。
- 全局唯一，改名即破坏调用方，按契约变更管理。
- 不带路径信息（路径会变，语义不变）。
- 团队统一风格后可用 generate_unique_id_function 自动生成，减少手写遗漏：
```python
def custom_id(route):
    return f"{route.tags[0]}-{route.name}" if route.tags else route.name

app = FastAPI(generate_unique_id_function=custom_id)
```
自动生成也要保证稳定：改 tags/name 等于改方法名，同样是契约变更。

## 10. 错误响应的类型化
用 responses 参数声明错误结构：
```python
@app.post("/agent", responses={422: {"model": ErrorOut}})
def run_agent(...): ...
```
生成客户端据此能区分成功与错误类型，调用方不用裸解析 dict。本项目 /agent 的 422 detail 结构若将来对外，先定义 ErrorOut 模型再声明。

## 11. 引入时机判断
出现以下信号再引入生成器：调用方超过两个、跨语言对接、接口变更频繁且联调事故多。在此之前把 schema 质量做好（operation_id、响应模型、错误声明），引入时就是纯工具操作。

## 12. 生成物评审要点
第一次生成后人工审一遍：方法名是否可读、模型字段是否齐全、错误类型是否可用、鉴权怎么注入。审出的问题回到接口定义或生成配置修，不要在生成代码里打补丁。把评审结论写成清单，后续每次重新生成按清单快速核对。

## 13. 手写迷你客户端与生成物的对应
示例的手写客户端逐项对应生成器产物：
- 方法名 run_agent ← operation_id。
- 入参 AgentIn ← 请求体 schema。
- 出参 AgentOut ← response_model。
- 内部 httpx/TestClient 调用 ← 生成器的传输层（真生成物用 httpx 打真地址）。
理解对应关系后，生成物不再是黑盒：出问题时能判断是 schema 没写清、生成配置不对，还是传输层问题。真引入生成器时，先拿示例接口生成一遍与手写版对照，确认形态符合预期再全量生成。

## 14. 记忆句
schema 是契约，生成器是翻译，翻译质量取决于原文写得清不清楚。

## 15. 下一步
给本项目现有接口补 operation_id 与响应模型，为将来生成做准备，成本低、收益在联调时兑现。

## 常见坑
- 手改生成代码，下次生成被覆盖还找不到原因。
- operation_id 随手写，生成方法名难用且改名即破坏调用方。
- 以为生成了客户端就不用看文档：错误语义、鉴权方式仍要约定。

## 本章自检
- [ ] 能说清生成流程与工具选型
- [ ] 知道 operation_id/响应模型对生成质量的影响
- [ ] 能判断本项目现在该不该引入生成器
