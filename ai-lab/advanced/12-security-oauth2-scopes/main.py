# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/12-security-oauth2-scopes/main.py
"""阶段 2 / 12-security-oauth2-scopes：OAuth2 作用域。

作用域就是表示权限的字符串（如 me、items），不含空格即可。
在安全方案里声明可用作用域、在依赖上用 Security(..., scopes=[...])
声明所需作用域、最后在核心依赖里用 SecurityScopes 拿到
“这条路由整棵依赖树要求的作用域”并和令牌里带的作用域比对。

ai-lab 没有安装 PyJWT / pwdlib，这里沿用阶段 1 第38节的标准库等价实现：
JWT 的 HS256 签名用 hmac + hashlib 手工拼三段式令牌，
密码哈希用 hashlib.pbkdf2_hmac 加随机盐。
真实项目应优先用成熟库（PyJWT、pwdlib/Argon2），不要自己造轮子。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/12-security-oauth2-scopes/main.py`
"""

import base64
import hashlib
import hmac
import json
import os
import time
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Security, status
from fastapi.security import (
    OAuth2PasswordBearer,
    OAuth2PasswordRequestForm,
    SecurityScopes,
)
from pydantic import BaseModel, ValidationError

# 签名密钥：生产环境必须从环境变量/密钥管理服务读取随机长密钥
#（可用 openssl rand -hex 32 生成），默认值只方便本地练习。
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-only-change-me-please-32chars!!")
# HS256 表示用同一把密钥做 HMAC-SHA256 对称签名。
ALGORITHM = "HS256"
# 登录成功后令牌能活多久，过期就得重新登录换新令牌。
ACCESS_TOKEN_EXPIRE_MINUTES = 30


class InvalidTokenError(Exception):
    """令牌格式不对、签名对不上或已过期时统一抛这个异常（替代 PyJWT 的同名异常）。"""


class Token(BaseModel):
    # 登录接口的响应形状：令牌本体 + 类型（固定为 bearer）。
    access_token: str
    token_type: str


class TokenData(BaseModel):
    # 从令牌里解出的关键信息：用户名 + 这张令牌被授予的作用域。
    username: str | None = None
    scopes: list[str] = []


class User(BaseModel):
    # 对外可见的用户字段，响应里只会出现这些。
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None


class UserInDB(User):
    # 数据库里比对外多存一列密码哈希，绝不直接返回给客户端。
    hashed_password: str


# ---------- 密码哈希（替代 pwdlib） ----------


def get_password_hash(password: str) -> str:
    """给明文密码加随机盐后做 PBKDF2，返回可入库的自描述字符串。"""
    salt = os.urandom(16)  # 每人一份随机盐，相同密码哈希结果也不同
    iterations = 210_000  # 迭代次数写进结果，校验时按原参数重算
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return "$".join(
        [
            "pbkdf2_sha256",
            str(iterations),
            base64.b64encode(salt).decode(),
            base64.b64encode(digest).decode(),
        ]
    )


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """用入库时相同的参数重算一遍，再做恒定时间比较。"""
    try:
        _algo, iterations, salt_b64, digest_b64 = hashed_password.split("$")
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
    except (ValueError, TypeError):
        return False  # 哈希串损坏时直接判失败，不抛异常给上层
    actual = hashlib.pbkdf2_hmac(
        "sha256", plain_password.encode(), salt, int(iterations)
    )
    return hmac.compare_digest(actual, expected)


# 假数据库：只存哈希，不存明文。
# 演示账号 johndoe / secret（可用），alice / secret2（已被禁用）。
fake_users_db = {
    "johndoe": {
        "username": "johndoe",
        "full_name": "John Doe",
        "email": "johndoe@example.com",
        "hashed_password": get_password_hash("secret"),
        "disabled": False,
    },
    "alice": {
        "username": "alice",
        "full_name": "Alice Chains",
        "email": "alicechains@example.com",
        "hashed_password": get_password_hash("secret2"),
        "disabled": True,
    },
}

# 用户不存在时也拿这个假哈希走一遍校验，抹平耗时差，
# 免得攻击者靠计时猜出哪些用户名是真的。
DUMMY_HASH = get_password_hash("dummypassword")


def get_user(db: dict, username: str | None) -> UserInDB | None:
    """按用户名查一行记录，查到就组装成带哈希的内部模型。"""
    if username is not None and username in db:
        return UserInDB(**db[username])
    return None


def authenticate_user(fake_db: dict, username: str, password: str):
    """校验账号密码：成功返回用户对象，失败统一返回 False。"""
    user = get_user(fake_db, username)
    if not user:
        verify_password(password, DUMMY_HASH)  # 白跑一次，抹平耗时差
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user


# ---------- JWT 签发与校验（替代 PyJWT） ----------


def _b64url_encode(raw: bytes) -> str:
    """JWT 用的是去掉填充符的 URL 安全 Base64。"""
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _b64url_decode(text: str) -> bytes:
    """解码前把被去掉的填充符补回来。"""
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """把载荷编码、加上过期时间，再用密钥签名，拼成三段式令牌。"""
    to_encode = data.copy()  # 不改调用方传入的字典
    expire = datetime.now(UTC) + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": int(expire.timestamp())})  # exp 是过期时间戳
    header = {"alg": ALGORITHM, "typ": "JWT"}
    # 前两段只是编码不是加密，任何人都能解开看，所以别放敏感信息。
    signing_input = ".".join(
        [
            _b64url_encode(json.dumps(header, separators=(",", ":")).encode()),
            _b64url_encode(json.dumps(to_encode, separators=(",", ":")).encode()),
        ]
    )
    signature = hmac.new(
        SECRET_KEY.encode(), signing_input.encode(), hashlib.sha256
    ).digest()
    return f"{signing_input}.{_b64url_encode(signature)}"


def decode_access_token(token: str) -> dict:
    """验签并检查过期，全部通过才返回载荷字典。"""
    try:
        header_part, payload_part, signature_part = token.split(".")
        header = json.loads(_b64url_decode(header_part))
        payload = json.loads(_b64url_decode(payload_part))
        signature = _b64url_decode(signature_part)
    except Exception as exc:  # 段数不对、Base64/JSON 损坏都算无效令牌
        raise InvalidTokenError("malformed token") from exc
    if header.get("alg") != ALGORITHM:
        raise InvalidTokenError("unexpected algorithm")
    expected = hmac.new(
        SECRET_KEY.encode(),
        f"{header_part}.{payload_part}".encode(),
        hashlib.sha256,
    ).digest()
    if not hmac.compare_digest(signature, expected):
        raise InvalidTokenError("bad signature")
    if payload.get("exp", 0) <= int(time.time()):
        raise InvalidTokenError("token expired")
    return payload


# ---------- OAuth2 安全方案：声明可用作用域 ----------

# scopes 是“作用域 -> 说明”的字典，声明后会进 OpenAPI 文档，
# 文档里点授权时就能勾选要授予哪些作用域，就像用第三方账号登录时
# 勾选权限那样。作用域本身只是字符串，写成 users:read 或某个 URL 都行。
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="token",
    scopes={"me": "Read information about the current user.", "items": "Read items."},
)

app = FastAPI()


# ---------- 核心依赖：用 SecurityScopes 校验作用域 ----------


async def get_current_user(
    security_scopes: SecurityScopes,
    token: Annotated[str, Depends(oauth2_scheme)],
):
    # security_scopes 由框架注入：它汇总了“当前这条路由的整棵依赖树”
    # 里所有 Security(..., scopes=[...]) 声明过的作用域。
    # 同一个依赖函数，挂在不同路由下拿到的列表可能不同，这是本节的关键。
    # scope_str 是把它们用空格拼成一个字符串，按规范放进 WWW-Authenticate 头。
    if security_scopes.scopes:
        authenticate_value = f'Bearer scope="{security_scopes.scope_str}"'
    else:
        authenticate_value = "Bearer"
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": authenticate_value},
    )
    try:
        payload = decode_access_token(token)
        username = payload.get("sub")  # sub 是令牌主题，这里放用户名
        if username is None:
            raise credentials_exception
        # 令牌里的 scope 是空格分隔的字符串，拆回列表；
        # 再过一遍 Pydantic 模型，确保形状确实是 list[str] + str，
        # 而不是被人塞了个字典之类，免得后面出安全问题。
        token_scopes = payload.get("scope", "").split()
        token_data = TokenData(scopes=token_scopes, username=username)
    except (InvalidTokenError, ValidationError):
        raise credentials_exception from None
    user = get_user(fake_users_db, username=token_data.username)
    if user is None:
        raise credentials_exception
    # 逐个核对：依赖树要求的作用域，令牌里必须全有，缺一个就 401。
    for scope in security_scopes.scopes:
        if scope not in token_data.scopes:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not enough permissions",
                headers={"WWW-Authenticate": authenticate_value},
            )
    return user


async def get_current_active_user(
    # Security 是 Depends 的子类，多一个 scopes 参数；
    # 这里声明“走到这一层需要 me 作用域”，它会汇总进上面
    # get_current_user 的 security_scopes 里。
    current_user: Annotated[User, Security(get_current_user, scopes=["me"])],
):
    """在已登录基础上再挡一层：被禁用的账号不放行。"""
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


# ---------- 登录：把申请的作用域写进令牌 ----------


@app.post("/token")
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    """登录入口：表单收用户名密码和申请的作用域，校验通过就签发 JWT。"""
    user = authenticate_user(fake_users_db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    # form_data.scopes 是申请的作用域列表，拼成空格分隔字符串塞进令牌。
    # 警告：演示里图省事直接照单全收；真实项目只能授予这个用户
    # 本来就有权拥有的作用域，不能客户端要什么就给什么。
    access_token = create_access_token(
        data={"sub": user.username, "scope": " ".join(form_data.scopes)},
        expires_delta=access_token_expires,
    )
    return Token(access_token=access_token, token_type="bearer")


# ---------- 三条路由，看看作用域如何层层汇总 ----------


# 这条路由自身不声明作用域，但子依赖 get_current_active_user 要求 me，
# 所以最终 security_scopes.scopes == ["me"]。
@app.get("/users/me/")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    return current_user


# 这条路由在参数上再加 items，加上子依赖的 me，
# 最终 security_scopes.scopes == ["me", "items"]，两个都得有。
@app.get("/users/me/items/")
async def read_own_items(
    current_user: Annotated[
        User, Security(get_current_active_user, scopes=["items"])
    ],
):
    return [{"item_id": "Foo", "owner": current_user.username}]


# 这条路由整棵依赖树都没声明作用域，scopes == []，
# 所以只要令牌本身有效就能访问，哪怕登录时一个作用域都没勾。
@app.get("/status/")
async def read_system_status(
    current_user: Annotated[User, Depends(get_current_user)],
):
    return {"status": "ok"}


# Security 也能放进装饰器的 dependencies 列表里，只校验不传值：
# 这里要求 me（子依赖）+ items（装饰器声明）都齐全才放行。
@app.get(
    "/admin-status/",
    dependencies=[Security(get_current_active_user, scopes=["items"])],
)
async def read_admin_status():
    return {"status": "admin ok"}


# 补充：本节用的是 OAuth2 密码流，适合登录自家应用；
# 若要做“让别的 app 接入”的身份提供商，应改用授权码流等其它流程，
# fastapi.security.oauth2 里有对应的工具类。
