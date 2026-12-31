# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/34-security/main.py
"""阶段 1-34：安全总览（概念节，最小示例）。

先分清两个词：认证是“你是谁”，授权是“你能干什么”。
几个容易混的名字：
- OAuth2：一套授权规范，含多种流程；第三方登录多半走它，
  其中 password 流程适合在自家应用内用用户名密码换令牌。
  它不管加密传输，通信安全靠 HTTPS。
- OpenID Connect：建在 OAuth2 之上的身份层，Google 登录就是它。
- OpenID（不带 Connect）：更早的另一套系统，如今少见，别和上面混。
- OpenAPI：描述 API 的规范，定义了安全方案的写法，
  交互式文档的 Authorize 按钮就是靠它生成的。

OpenAPI 常见安全方案：apiKey、http（bearer / Basic 等）、
oauth2（implicit / clientCredentials / authorizationCode / password）、
openIdConnect。下面每种各挂一个最小接口，只演示“方案长什么样”，
真正的校验逻辑（查用户、验令牌）从下一节开始逐步补。
框架负责按方案抽取凭据并生成文档，校验对不对永远是自己的代码说了算。
"""

from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import (
    APIKeyCookie,
    APIKeyHeader,
    APIKeyQuery,
    HTTPBasic,
    HTTPBasicCredentials,
    HTTPBearer,
    HTTPAuthorizationCredentials,
    OAuth2PasswordBearer,
    OpenIdConnect,
)

app = FastAPI()

# apiKey 方案：一个约定好的密钥，可以放在请求头、查询参数或 cookie 里。
api_key_header = APIKeyHeader(name="X-API-Key")
api_key_query = APIKeyQuery(name="api_key")
api_key_cookie = APIKeyCookie(name="api_key")


@app.get("/api-key/header")
async def read_api_key_header(api_key: Annotated[str, Depends(api_key_header)]):
    # 这里只回显抽到的值；真实项目要拿它和存储的密钥比对。
    return {"api_key_from": "header", "api_key": api_key}


@app.get("/api-key/query")
async def read_api_key_query(api_key: Annotated[str, Depends(api_key_query)]):
    return {"api_key_from": "query", "api_key": api_key}


@app.get("/api-key/cookie")
async def read_api_key_cookie(api_key: Annotated[str, Depends(api_key_cookie)]):
    return {"api_key_from": "cookie", "api_key": api_key}


# http 方案之一：Basic，用户名密码编码后放在 Authorization 头里。
http_basic = HTTPBasic()


@app.get("/http/basic")
async def read_http_basic(
    credentials: Annotated[HTTPBasicCredentials, Depends(http_basic)],
):
    # 框架已把头拆成 username/password，验不验、怎么验是自己的事。
    # 注意不要把密码回显给客户端，这里只返回用户名。
    return {"username": credentials.username}


# http 方案之二：Bearer，头形如 "Authorization: Bearer <令牌>"，
# 这正是 OAuth2 令牌的常见携带方式。
http_bearer = HTTPBearer()


@app.get("/http/bearer")
async def read_http_bearer(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(http_bearer)],
):
    return {"scheme": credentials.scheme, "token": credentials.credentials}


# oauth2 方案的 password 流程：声明去哪个地址拿令牌，
# 接口依赖它即可拿到 Bearer 令牌字符串（下一节细讲）。
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


@app.get("/oauth2/password")
async def read_oauth2_password(token: Annotated[str, Depends(oauth2_scheme)]):
    return {"token": token}


# openIdConnect 方案：给出发现文档地址，客户端据此自动找到
# 认证端点等信息；接口侧拿到的同样是 Bearer 令牌字符串。
oidc_scheme = OpenIdConnect(
    openIdConnectUrl="https://example.com/.well-known/openid-configuration"
)


@app.get("/openid-connect")
async def read_openid_connect(token: Annotated[str, Depends(oidc_scheme)]):
    return {"token": token}
