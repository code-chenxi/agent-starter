# 运行：python app-lab/09-file-upload-storage/main.py
"""阶段 2 应用开发 · 09：文件上传与对象存储（纯标准库等价演示）。

真实链路：FastAPI 用 UploadFile 流式收文件，落对象存储（S3 / MinIO /
阿里云 OSS）；大文件走分片上传（S3 Multipart Upload）或预签名 URL
直传。这里用内存字典等价演示核心机制：
- UploadSession 分片 + 每片 sha256 ≈ S3 Multipart 的分片与校验
- missing_parts()                   ≈ 断点续传：只补传缺失分片
- complete() 整文件哈希校验          ≈ 合并后校验，防分片错位/损坏
- content_hash 去重                 ≈ 秒传：同内容只存一份（引用计数）
- presign() HMAC 签名 + 过期         ≈ S3 预签名 URL，客户端直传存储
对应 Java 世界：Spring 的 MultipartFile + AWS SDK 的 S3Client，
预签名即 S3Presigner.presignPutObject。
"""

import hashlib
import hmac
import time


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class UploadError(Exception):
    pass


class ObjectStore:
    """极简对象存储：key -> bytes；同内容哈希只存一份，记引用计数。"""

    def __init__(self) -> None:
        self._objects: dict[str, bytes] = {}       # content_hash -> 数据
        self._refs: dict[str, int] = {}            # content_hash -> 引用数
        self._keys: dict[str, str] = {}            # 业务 key -> content_hash

    def put(self, key: str, data: bytes) -> dict:
        digest = sha256_hex(data)
        deduped = digest in self._objects
        if not deduped:
            self._objects[digest] = data
            self._refs[digest] = 0
        if self._keys.get(key) != digest:          # 同 key 覆盖先释放旧引用
            self._release(key)
            self._keys[key] = digest
            self._refs[digest] += 1
        return {"key": key, "sha256": digest, "size": len(data),
                "deduped": deduped}

    def get(self, key: str) -> bytes:
        return self._objects[self._keys[key]]

    def delete(self, key: str) -> None:
        self._release(key)
        self._keys.pop(key, None)

    def _release(self, key: str) -> None:
        digest = self._keys.get(key)
        if digest is None:
            return
        self._refs[digest] -= 1
        if self._refs[digest] == 0:                # 没人引用才真删数据
            del self._objects[digest], self._refs[digest]

    def stored_bytes(self) -> int:
        return sum(len(v) for v in self._objects.values())


class UploadSession:
    """一次分片上传：声明总大小/分片数/整文件哈希，逐片上传后合并。"""

    def __init__(self, store: ObjectStore, key: str, total_size: int,
                 part_size: int, expected_sha256: str):
        self._store, self._key = store, key
        self._total, self._part_size = total_size, part_size
        self._expected = expected_sha256
        self._parts: dict[int, bytes] = {}
        self.part_count = (total_size + part_size - 1) // part_size

    def upload_part(self, index: int, data: bytes, part_sha256: str) -> None:
        if not 0 <= index < self.part_count:
            raise UploadError(f"分片序号越界：{index}")
        expected_len = min(self._part_size,
                           self._total - index * self._part_size)
        if len(data) != expected_len:
            raise UploadError(f"分片 {index} 长度应为 {expected_len}")
        if sha256_hex(data) != part_sha256:        # 传输损坏当场发现
            raise UploadError(f"分片 {index} 校验和不匹配")
        self._parts[index] = data                  # 重传同片直接覆盖，幂等

    def missing_parts(self) -> list[int]:
        """断点续传的依据：客户端只补传这些分片。"""
        return [i for i in range(self.part_count) if i not in self._parts]

    def complete(self) -> dict:
        missing = self.missing_parts()
        if missing:
            raise UploadError(f"分片未齐，缺 {missing}")
        data = b"".join(self._parts[i] for i in range(self.part_count))
        if sha256_hex(data) != self._expected:     # 整文件再验一次
            raise UploadError("合并后整文件哈希不匹配")
        return self._store.put(self._key, data)


# 预签名：服务端用密钥对 (方法, key, 过期时间) 做 HMAC，客户端拿
# URL 直传对象存储，文件不经过应用服务器；过期或篡改即失效。
def presign(secret: bytes, method: str, key: str, ttl: int = 600,
            now: float | None = None) -> dict:
    expires = int(now if now is not None else time.time()) + ttl
    payload = f"{method}\n{key}\n{expires}".encode()
    signature = hmac.new(secret, payload, hashlib.sha256).hexdigest()
    return {"url": f"https://storage.example.com/{key}"
                   f"?expires={expires}&signature={signature}",
            "expires": expires, "signature": signature}


def verify_presign(secret: bytes, method: str, key: str, expires: int,
                   signature: str, now: float | None = None) -> bool:
    if (now if now is not None else time.time()) > expires:
        return False
    payload = f"{method}\n{key}\n{expires}".encode()
    expected = hmac.new(secret, payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)   # 常量时间比较


def main() -> None:
    store = ObjectStore()
    data = bytes(range(256)) * 40                  # 10240 字节的假文件
    part_size = 4096
    session = UploadSession(store, "docs/report.bin", len(data),
                            part_size, sha256_hex(data))
    assert session.part_count == 3

    parts = [data[i:i + part_size] for i in range(0, len(data), part_size)]
    # 先传第 0、2 片（模拟中断），续传时只补第 1 片
    for i in (0, 2):
        session.upload_part(i, parts[i], sha256_hex(parts[i]))
    assert session.missing_parts() == [1]
    try:
        session.complete()
        raise AssertionError("分片未齐不应合并")
    except UploadError:
        pass
    # 损坏的分片被校验和挡下，不会污染已传分片
    try:
        session.upload_part(1, b"x" * len(parts[1]), sha256_hex(parts[1]))
        raise AssertionError("校验和不匹配应被拒绝")
    except UploadError:
        pass
    session.upload_part(1, parts[1], sha256_hex(parts[1]))
    result = session.complete()
    assert result["size"] == len(data) and not result["deduped"]
    assert store.get("docs/report.bin") == data

    # 秒传/去重：同一内容换个 key 再存，不占第二份空间
    again = store.put("docs/report-copy.bin", data)
    assert again["deduped"] and store.stored_bytes() == len(data)
    store.delete("docs/report.bin")                # 删一个引用，数据还在
    assert store.get("docs/report-copy.bin") == data
    store.delete("docs/report-copy.bin")           # 引用归零才真删
    assert store.stored_bytes() == 0

    # 预签名：有效期内可验、过期失效、篡改 key 失效
    secret = b"demo-secret"
    signed = presign(secret, "PUT", "uploads/a.png", ttl=600, now=1000)
    assert verify_presign(secret, "PUT", "uploads/a.png",
                          signed["expires"], signed["signature"], now=1200)
    assert not verify_presign(secret, "PUT", "uploads/a.png",
                              signed["expires"], signed["signature"], now=2000)
    assert not verify_presign(secret, "PUT", "uploads/b.png",
                              signed["expires"], signed["signature"], now=1200)
    assert not verify_presign(secret, "GET", "uploads/a.png",
                              signed["expires"], signed["signature"], now=1200)

    print("断言通过：分片校验、断点续传、合并整文件校验、"
          "哈希去重引用计数、预签名过期与防篡改")
    print("对照项目：接口层 app/api/ 收 UploadFile，"
          "存储抽象放 app/persistence/ 旁，勿把文件塞进数据库")


if __name__ == "__main__":
    main()
