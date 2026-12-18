# 配置与环境变量 ⭐（清单 阶段2 27-settings）

官方：https://fastapi.tiangolo.com/advanced/settings/
示例：`examples/stage2/27_settings.py`

## 1. 为什么配置要单独管
模型地址、密钥、超时、开关这些东西随环境变（本地/测试/生产各一份），且含敏感信息。写死在代码里有三宗罪：换环境要改代码、密钥进仓库等于公开、配置错误到请求时才暴露。正规做法是十二要素应用那一套：配置从环境注入，代码只声明「我需要哪些配置、什么类型、默认值」。

对照 Spring：相当于 application.yml + @ConfigurationProperties，只是 Python 这边环境变量是主渠道，.env 文件是本地开发的便利层。

## 2. 官方方案 BaseSettings
```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="AGENT_")
    app_name: str = "Mock Agent"
    model_name: str = "mock"
    api_key: str = ""
    timeout_seconds: float = 30.0
```
字段自动从同名环境变量（加前缀后如 AGENT_MODEL_NAME）读取，字符串自动转 float/bool 等类型，转换失败抛 ValidationError。env_file 让本地开发把变量写 .env 文件，不用每次 export。注意优先级：真实环境变量高于 .env 文件，生产环境靠注入的环境变量，不靠文件。

**本机现状**：学习环境未装 pydantic-settings，示例用 BaseModel + 手动扫 AGENT_ 前缀环境变量等价模拟，校验与转换行为一致。正式项目 `pip install pydantic-settings` 后把基类换成 BaseSettings、删掉手动读取即可，字段定义不变。

## 3. 注入与缓存
```python
from functools import lru_cache

@lru_cache
def get_settings() -> Settings:
    return Settings()

@app.get("/config")
def config(settings: Settings = Depends(get_settings)):
    return {"model": settings.model_name, "has_key": bool(settings.api_key)}
```
lru_cache 保证全进程只构造一次：配置一致、不用每请求重读环境。副作用是改了环境变量要重启进程（或测试里 `get_settings.cache_clear()`）。走 Depends 注入的好处和 25 节一样：测试可 dependency_overrides 换整份配置，测不同 model/超时分支不用改环境变量。

## 4. 密钥卫生
- 密钥字段 `Field(default="", repr=False)` 或用 SecretStr，防 repr/日志/报错信息把 key 带出来。示例演示了 repr 里没有 api_key。
- 接口、健康检查、错误信息永不回显 key，只报布尔「已配置/未配置」。
- .env 不提交仓库（.gitignore 挡住），仓库只放 .env.example 占位。真 key 一旦进过仓库历史，按已泄露处理：轮换新 key，删文件没用。
- key 不发聊天、不写文档；本地 .env 或部署平台的密钥管理里放。

## 5. 配置校验的时机与粒度
启动时构造 Settings 并校验（lifespan 里调 get_settings），配置错启动失败，编排系统立刻告警，而不是第一个用户请求吃 500。校验粒度：类型之外再加范围（如 timeout 必须为正、model 非空），用 Field 约束或校验器。必填项不给默认值，缺了就爆；有安全默认值的才给默认。mock 模式这类开关要显式配置，不要靠「key 为空就 mock」的隐式推断，免得生产漏配 key 时悄悄降级还无人知。

## 6. 联系本项目（⭐ 落地清单）
第 2 周接真模型时：
1. 建 Settings：base_url、api_key、model_name、timeout_seconds，env_prefix 用 AGENT_。
2. 本地 .env 放真 key（不提交），.env.example 提交占位；.gitignore 确认挡住 .env。
3. lifespan 里 get_settings() 校验并建客户端；/health 只报 model 与 has_key。
4. 测试用 overrides 换配置测 mock/真模式分支；另加一条非法配置启动失败测试。

## 7. 多环境管理
本地/测试/生产靠注入不同环境变量区分，不靠改代码、不靠多份配置文件分支。配置项命名稳定、加前缀防和系统变量撞名。配置变更走部署流程（改环境变量+重启），不在运行时热改——lru_cache 的设计正与此一致。

## 8. 配置项清单设计
给本项目列一张配置表再写代码：每项写清名称、类型、默认值、必填与否、敏感与否、示例值。表和 Settings 字段、.env.example 三者保持一致，新增配置三处同改。敏感项示例值只写占位（如 AGENT_API_KEY=sk-...），绝不写真值。配置项越少越好：能从其他项推导的不要单独配，避免互相矛盾。

## 9. 布尔与列表的解析坑
环境变量全是字符串：布尔写 "true"/"1"/"yes" 模型能转，但写 "False" 首字母大写也要确认解析结果，别靠猜。列表型配置（如允许的域名）常用逗号分隔字符串再拆，或 JSON 字符串；选一种写进 .env.example 说明，测试里覆盖解析。数字带单位（如 "30s"）转不了 float，要么纯数字、要么写校验器解析。

## 10. 配置变更与回滚
生产改配置 = 改环境变量 + 重启，流程上当发布对待：改前记录旧值、出问题能快速改回。密钥轮换顺序：先发新 key 并更新配置重启，确认正常再吊销旧 key，避免窗口期全挂。配置审计：谁在何时改了什么，部署平台一般有记录，别用手改服务器 .env 绕过。

## 11. 测试配置的三种姿势
1. dependency_overrides 换 get_settings：测不同配置分支，首选。
2. monkeypatch 环境变量 + cache_clear：测「环境变量真被读到」这条链路，留一两条即可。
3. 直接构造 Settings(字段=...)：测校验规则本身，不经环境。
三者分工明确，别全用改环境变量的方式测分支，又慢又容易串扰。注意 monkeypatch 后要恢复并清缓存，pytest 的 monkeypatch fixture 会自动恢复环境变量，但 lru_cache 要自己清。

## 12. 一句话记忆
配置进环境、密钥不进仓、错误启动爆、注入走依赖、测试可覆盖。

## 13. 本项目配置表（草案）
AGENT_BASE_URL（模型服务地址）、AGENT_API_KEY（敏感，必填）、AGENT_MODEL_NAME（默认 mock）、AGENT_TIMEOUT_SECONDS（默认 30）。四项够第 2 周用，新需求再加，不预埋用不上的配置。

## 常见坑
- key 写进代码默认值或提交 .env，泄露后必须轮换。
- 改了环境变量不重启，lru_cache 还是旧值，以为配置没生效。
- 隐式降级：key 缺失自动 mock，生产漏配无人发现。
- 日志/repr 打出密钥字段。
- 必填项给了假默认值，配置错误被掩盖到请求时。

## 本章自检
- [ ] 能写 Settings + get_settings + Depends 全套
- [ ] 能说清 .env/.env.example/真实环境变量的优先级与提交规则
- [ ] 能列出本项目接真模型时的配置清单与密钥卫生动作
