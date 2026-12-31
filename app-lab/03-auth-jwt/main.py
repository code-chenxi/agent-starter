# 运行：python app-lab/03-auth-jwt/main.py
"""阶段 2 应用开发 · 03：认证与权限 JWT（纯标准库等价演示）。

用 hmac/hashlib 手写 HS256 JWT 的三段式结构，理解 PyJWT 在做什么：
- encode(payload, secret)  ≈ jwt.encode(payload, secret, "HS256")
- decode + 验签 + 查 exp   ≈ jwt.decode(token, secret, ["HS256"])
- pbkdf2 密码哈希          ≈ passlib/bcrypt 的 hash/verify（生产用 bcrypt/argon2）
注意：本项目当前不是多用户 JWT，而是 app/core/auth.py 的单共享
API Token（Bearer + hmac.compare_digest）；JWT 是多用户场景的下一步。
"""

import base64
import hashlib
import hmac
import json
import secrets
import time


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _b64url_decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def issue_token(secret: str, subject: str, role: str, ttl: int = 3600,
                now: float | None = None) -> str:
    now = time.time() if now is None else now
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"sub": subject, "role": role,
               "iat": int(now), "exp": int(now) + ttl}
    signing_input = ".".join(
        _b64url(json.dumps(part, separators=(",", ":")).encode())
        for part in (header, payload)
    )
    signature = hmac.new(
        secret.encode(), signing_input.encode(), hashlib.sha256).digest()
    return f"{signing_input}.{_b64url(signature)}"


def verify_token(secret: str, token: str,
                 now: float | None = None) -> dict:
    """验签（常数时间比较）+ 查过期，任一失败抛 ValueError。"""
    now = time.time() if now is None else now
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
        header = json.loads(_b64url_decode(header_b64))
        payload = json.loads(_b64url_decode(payload_b64))
        signature = _b64url_decode(signature_b64)
    except Exception as exc:
        raise ValueError("token 格式不合法") from exc
    if header.get("alg") != "HS256":  # 不接受 alg=none 等降级
        raise ValueError("不支持的签名算法")
    expected = hmac.new(
        secret.encode(), f"{header_b64}.{payload_b64}".encode(),
        hashlib.sha256).digest()
    if not hmac.compare_digest(signature, expected):
        raise ValueError("签名不匹配")
    if payload.get("exp", 0) <= now:
        raise ValueError("token 已过期")
    return payload


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return f"{_b64url(salt)}.{_b64url(digest)}"  # 只存哈希，永不存明文


def check_password(password: str, stored: str) -> bool:
    salt_b64, digest_b64 = stored.split(".")
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), _b64url_decode(salt_b64), 100_000)
    return hmac.compare_digest(digest, _b64url_decode(digest_b64))


def require_role(payload: dict, role: str) -> None:
    """认证（你是谁）之后是授权（你能做什么）：401 与 403 的分界。"""
    if payload.get("role") != role:
        raise PermissionError(f"需要 {role} 角色")


def main() -> None:
    secret = "demo-secret-只放环境变量"
    token = issue_token(secret, "user-1", "admin", ttl=60, now=1000)
    payload = verify_token(secret, token, now=1030)
    assert payload["sub"] == "user-1" and payload["role"] == "admin"
    require_role(payload, "admin")
    # 篡改 payload（把 role 改成 admin 的经典攻击）→ 验签失败
    head, _, sig = token.split(".")
    forged = json.dumps({"sub": "user-2", "role": "admin", "exp": 9999})
    tampered = f"{head}.{_b64url(forged.encode())}.{sig}"
    for bad, kwargs in ((tampered, {"now": 1030}),
                        (token, {"now": 2000}),          # 已过期
                        (token, {"now": 1030})):         # 错密钥在下面单独测
        try:
            verify_token("wrong-secret" if bad is token and kwargs["now"] == 1030
                         else secret, bad, **kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError("坏 token 应被拒绝")
    stored = hash_password("correct horse")
    assert check_password("correct horse", stored)
    assert not check_password("wrong", stored)
    assert "correct horse" not in stored
    try:
        require_role({"role": "viewer"}, "admin")
    except PermissionError:
        pass
    else:
        raise AssertionError("低权限角色应被拒绝")
    print("断言通过：签发/验签/过期/篡改拒绝、密码哈希、角色授权")
    print("对照项目：app/core/auth.py（单 Token）与阶段1 38-security-oauth2-jwt")


if __name__ == "__main__":
    main()
