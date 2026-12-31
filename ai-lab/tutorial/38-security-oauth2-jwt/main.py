# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/38-security-oauth2-jwt/main.py
"""阶段 1 第 38 节：OAuth2 密码流 + JWT。

ai-lab 没有安装 PyJWT / pwdlib，这里用标准库实现等价的教学版本：
- JWT 的 HS256 签名用 hmac + hashlib 手工拼三段式令牌；
- 密码哈希用 hashlib.pbkdf2_hmac 加随机盐。
真实项目应优先用成熟库（PyJWT、pwdlib/Argon2），不要自己造轮子。
"""

import base64
import hashlib
import hmac
import json
import os
import time
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel

# 签名密钥：生产环境必须从环境变量/密钥管理服务读取随机长密钥，
# 这里的默认值只方便本地练习，绝不能带到线上。
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-only-change-me-please-32chars!!")
# HS256 表示用同一把密钥做 HMAC-SHA256 对称签名。
ALGORITHM = "HS256"
# 登录成功后令牌能活多久，过期就得重新登录换新令牌。
ACCESS_TOKEN_EXPIRE_MINUTES = 30


class InvalidTokenError(Exception):
    """令牌格式不对、签名对不上或已过期时统一抛这个异常。"""


class Token(BaseModel):
    # 登录接口的响应形状：令牌本体 + 类型（固定为 bearer）。
    access_token: str
    token_type: str


class TokenData(BaseModel):
    # 从令牌里解出的关键信息，本例只关心用户名。
    username: str | None = None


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
    # 把算法名、迭代数、盐、摘要拼成一段，校验时拆开即可。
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
    # compare_digest 避免逐字节比较带来的时序侧信道。
    return hmac.compare_digest(actual, expected)


# 假数据库：只存哈希，不存明文。演示账号 johndoe / secret。
fake_users_db = {
    "johndoe": {
        "username": "johndoe",
        "full_name": "John Doe",
        "email": "johndoe@example.com",
        "hashed_password": get_password_hash("secret"),
        "disabled": False,
    }
}

# 用户不存在时也拿这个假哈希走一遍校验，让响应耗时和用户存在时接近，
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
    # 用同一把密钥对前两段重新签名，和令牌自带的签名比对。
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


# 告诉 FastAPI：令牌从 Authorization: Bearer <token> 头里取，
# 文档里的授权按钮会去 /token 换令牌。
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

app = FastAPI()


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
) -> UserInDB:
    """依赖：验令牌、取出 sub 里的用户名，再查出当前用户。"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},  # 告诉客户端该用 Bearer 方式
    )
    try:
        payload = decode_access_token(token)
        username = payload.get("sub")  # sub 是令牌主题，这里放用户名
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except InvalidTokenError:
        raise credentials_exception from None
    user = get_user(fake_users_db, token_data.username)
    if user is None:
        raise credentials_exception
    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """在已登录基础上再挡一层：被禁用的账号不放行。"""
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


@app.post("/token")
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    """登录入口：表单收用户名密码，校验通过就签发 JWT。"""
    user = authenticate_user(fake_users_db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return Token(access_token=access_token, token_type="bearer")


@app.get("/users/me/")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    """返回当前登录用户；响应模型 User 会滤掉密码哈希。"""
    return current_user


@app.get("/users/me/items/")
async def read_own_items(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    """演示受保护的业务接口：只能看到自己的东西。"""
    return [{"item_id": "Foo", "owner": current_user.username}]
