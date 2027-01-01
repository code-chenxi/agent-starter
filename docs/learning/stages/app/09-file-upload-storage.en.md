# 09 File Upload and Object Storage

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion reference: `app-lab/09-file-upload-storage/main.py` (pure standard library, `python app-lab/09-file-upload-storage/main.py`). Project targets: `app/api/` routes receiving `UploadFile`, a storage abstraction next to `app/persistence/` (e.g. `app/persistence/storage.py`), file metadata in the database and file bodies in object storage or a local directory.

> A chat product eventually moves files: images, documents, voice notes. Upload looks simple; the pitfalls are all about scale — large files, dropped connections, duplicate storage, bandwidth saturating the app server. This article covers the three routes (direct to app server, multipart upload, presigned direct-to-storage), when each applies, how hash verification and deduplication work, and why file bodies do not belong in the database.

## Goals

- Choose an upload route by file size and scenario: small files direct, large files multipart, production presigned direct-to-storage;
- Understand the full multipart flow: init, per-part verification, resume, merge verification;
- Use content hashes for integrity checks and deduplication (instant upload), including reference counting;
- Understand presigned URLs: what is signed, expiry, tamper resistance, and why files bypass the app server;
- Store metadata and bodies separately, knowing what goes where and why.

## Essential Concepts

### Why file bodies do not belong in the database

Storing files as database BLOBs tempts with "one backup covers everything", but the costs are real: the database balloons with file data, backup/restore slows down, the query cache gets flushed by large fields, and connections stay occupied by huge result sets. The industry consensus is **metadata in the database, bodies in object storage**: the database holds one row (id, filename, size, hash, storage key, uploader, created_at) and the body lives in S3/MinIO/OSS addressed by key. Local development can fake object storage with a disk directory, as long as the abstraction interface matches (put/get/delete + key), so production swaps the implementation without touching business code. The lab's `ObjectStore` is the minimal version of that abstraction.

Object storage differs from a filesystem in key ways: no real directories (the `/` in keys is just a naming convention), objects are immutable (changing means overwriting with a new object), and HTTP access with presigning is native. Design keys accordingly, e.g. `uploads/{user_id}/{yyyy}/{mm}/{uuid}.png`, and never use the user's original filename as the key — name collisions, path traversal, and special characters all bite. The original filename belongs in metadata for display.

### Route 1: direct to the app server

FastAPI's `UploadFile` rides on `multipart/form-data`; the file arrives as a spooled temp file you can read whole or in chunks. For small files (avatars, few-MB images) this is the simplest route: validate type and size in the route, store the body, write metadata, return a file id.

Mind three things:

1. **Stream, do not load into memory**: `await file.read()` pulls the whole file into RAM; a 100MB file times concurrency is an OOM. Read in chunks (`await file.read(1024*1024)`), writing and hashing as you go.
2. **Validate size and type server-side**: `Content-Length` and extensions are forgeable. Enforce size by counting streamed bytes and aborting over the limit; determine type from magic bytes, not the client-declared `Content-Type`.
3. **Bandwidth and connection occupancy**: the file flows through the app server, consuming its bandwidth and connections. Fine at small scale, a bottleneck at large scale — which is why route 3 exists.

### Route 2: multipart upload and resume

A single-request upload of a large file (tens of MB and up) fails badly: a dropped connection wastes everything, progress is coarse, retries are expensive. Multipart upload splits the file into fixed-size parts (e.g. 5MB, S3 Multipart's minimum part size) in four steps:

1. **Init**: the client declares total size, part size, and the whole-file hash; the server creates an upload session and returns an upload_id;
2. **Upload parts**: each part carries its index and its own sha256; the server verifies length and checksum, rejecting corruption on the spot (the lab's `upload_part`);
3. **Resume**: after an interruption the client asks which parts are missing (the lab's `missing_parts`) and re-sends only those; re-sending a part overwrites it, so parts are naturally idempotent;
4. **Complete**: once all parts are present, concatenate in order and verify the whole-file hash before storing (the lab's `complete`) — per-part checks catch transmission damage, the whole-file check catches misordered assembly. You need both layers.

S3 Multipart Upload is the industrial implementation of this flow: `CreateMultipartUpload` → `UploadPart` (parallelizable) → `CompleteMultipartUpload`, with `AbortMultipartUpload` to clean up abandoned parts — otherwise orphaned parts keep billing storage. A hand-rolled version needs the same expiry cleanup for upload sessions.

### Hash deduplication and instant upload

A content hash (sha256) does triple duty: integrity, deduplication, instant upload. If the client reports the file hash up front and the server already holds an object with that hash, it just creates a metadata reference and returns — not one byte transferred. That is "instant upload" (秒传). The lab's `ObjectStore.put` demonstrates deduplication with reference counting: identical content is stored once, multiple keys reference it, deleting a key only decrements the count, and the data is truly removed when the count hits zero.

Reference-counting pitfalls: increments and decrements under concurrency must be atomic (database transactions or unique constraints as backstop); drift between counts and actual references causes wrongful deletion or leaks, so periodic reconciliation (recomputing counts from metadata) is routine operations. One more subtlety: an instant-upload endpoint tells the client "the server has a file with this hash" — for privacy-sensitive scenarios, consider whether cross-user instant upload is acceptable, and at minimum return nothing about other users.

### Route 3: presigned URL direct upload

The production mainstream: the client asks the app server for a **presigned URL**; the server HMAC-signs (method, key, expiry) with the storage secret to produce a time-limited URL; the client PUTs directly to object storage, then calls back to register metadata. The file never touches the app server; bandwidth pressure moves to object storage, which is built for it.

The lab's `presign`/`verify_presign` shows the principle: the signature binds method and key, so changing the key, switching the method, or letting it expire all fail verification; signature comparison uses `hmac.compare_digest` (constant time) against timing attacks. Real S3 presigning uses SigV4, same principle. Design points:

- Expiry long enough for the upload window but no longer (minutes to an hour), bounding the leak window if the URL escapes;
- The key is generated server-side and bound to the user; clients must not choose keys, or they can overwrite others' files;
- The completion callback verifies the object actually exists with the declared size/hash before registering metadata, guarding against "took the URL, uploaded nothing (or something else)";
- Downloads can use presigned GET the same way: private files are never publicly readable, only distributed via expiring URLs.

### Comparison with Spring / S3

| Concept | FastAPI (this project's route) | Spring / Java |
| --- | --- | --- |
| Receiving files | `UploadFile` (multipart, spooled temp file) | `MultipartFile` (also multipart) |
| Object storage SDK | boto3 (S3-compatible; MinIO/OSS work) | AWS SDK for Java `S3Client` |
| Multipart upload | boto3 `create_multipart_upload` etc. | `S3Client.createMultipartUpload` etc. |
| Presigning | boto3 `generate_presigned_url` | `S3Presigner.presignPutObject` |
| Local stand-in | Disk directory behind the same interface | Same approach, or MinIO via Testcontainers |

The three routes map one-to-one across both ecosystems; only API shapes differ. What must be designed correctly — validation, deduplication, cleanup, permissions — is framework-independent.

### Download and distribution: do not make the app server a file server

After upload comes download, also in three tiers: the app server streams the file back (fine for small, auth-protected private files); redirect to a presigned GET URL on object storage (the mainstream choice for large private files, bandwidth on the storage side); public files via CDN (static assets and public images, where cache hits leave the origin nearly idle). Choose by privacy, size, and access frequency.

Details matter: `Content-Disposition` controls preview vs save in the browser, and non-ASCII filenames need RFC 5987 encoding; large downloads need Range request support for resume and video seeking, which object storage and CDNs provide natively but hand-rolled streaming must implement; images usually need thumbnails — generate multi-size versions asynchronously after upload and store them back, never resize inside the download request, which puts image-processing cost on every request and invites memory blowups from huge images. Thumbnail failure must not affect the original; track processing state in metadata.

Decide the permission model up front too: who owns a file, who may download it, whether share links allow anonymous access, how link expiry and revocation work. These decide the metadata table's fields (owner, visibility, share_token, expires_at); adding them later costs far more than designing them in.

### Cost and quotas

Object storage bills by capacity plus traffic; an upload endpoint without quotas is a free file host for strangers. Set at least one of: per-user total capacity, per-file size cap, file count cap. Deletion must truly remove the body (when the reference count reaches zero); deleting only metadata lets storage costs accumulate silently. Periodic orphan reconciliation is both a correctness and a cost measure.

### Security checklist

File upload is one of the largest attack surfaces; verify each item before launch:

- Size caps: per file, per-user total, and per request, all three layers;
- Type validation: magic bytes, real image decoding, no trust in extensions or Content-Type;
- Filenames: metadata for display only, never concatenated into storage paths or keys;
- Storage isolation: uploads in a different directory/bucket from application code, never under an executable path;
- Download domain: isolated from the main site, or attachment/sandbox headers, against stored XSS;
- Permissions: ownership checked on download; other users' files return 404 without leaking existence;
- Presigning: server-generated keys, minute-scale expiry, object size and hash verified on callback;
- Malware scanning: consider it for public uploads; files not downloadable until scanning passes;
- Quotas and rate limiting: upload endpoints limited separately (article 11) against storage and bandwidth abuse;
- Cleanup: orphaned objects, abandoned parts, and expired share links all have reclamation paths.

Every missing item on this list corresponds to a real incident class, from storage bills blown up by abuse to sites defaced via uploaded shells.

<details class="fold-quote"><summary>Supplement: do not trust extensions for type checks</summary>

> Extensions and `Content-Type` are client-declared and trivially forged by renaming. Server-side type checks look at magic bytes: PNG is `89 50 4E 47`, JPEG is `FF D8 FF`, PDF is `%PDF`. Stricter scenarios (images) should actually decode the file to confirm it opens, stripping EXIF and similar metadata along the way. When uploaded files are later downloaded or displayed, also guard against stored XSS: user-uploaded HTML/SVG opened under the site's own domain can run scripts. Countermeasures: serve downloads from an isolated domain, or send `Content-Disposition: attachment` / `Content-Security-Policy: sandbox`.

</details>

<details class="fold-quote"><summary>Supplement: orphaned files and cleanup</summary>

> Upload pipelines naturally produce orphans: presigned URLs taken but never completed, multipart uploads abandoned halfway, metadata deleted but body left behind, lost completion callbacks. The answer is expiry and reconciliation at every step: upload sessions time out and auto-abort their parts; objects with no metadata reference after N days enter a deletion queue; deletes remove metadata first and the body asynchronously with retries. Design cleanup as part of the upload feature, not as an ops script bolted on after launch.

</details>

## Hands-on Tasks

Do these on your own project in `app/`, in order:

1. **Run the reference example**: `python app-lab/09-file-upload-storage/main.py`, confirm the five assertion groups — part verification, resume, merge verification, hash deduplication, presigning — all pass; state what per-part vs whole-file verification each protects against.
2. **Build the storage abstraction**: add `storage.py` under `app/persistence/` with a `put/get/delete/exists` interface and a local-disk implementation; keys are server-generated (`uploads/{user_id}/{uuid}` shape), original filenames live only in metadata.
3. **Add the file metadata table**: following article 07's migration discipline, create a `files` table: id, owner, original filename, size, sha256, storage_key, created_at; index sha256 for deduplication lookups.
4. **Direct upload endpoint**: add `POST /files` (`UploadFile`) in `app/api/`: stream in chunks, hash while reading, abort and clean the temp file past the size limit, verify type by magic bytes; if the hash matches an existing object, skip storing the body (deduplication) and only create metadata.
5. **Download endpoint**: `GET /files/{id}` checks ownership, then streams the file or redirects; another user's file returns 404 (not leaking existence) rather than 403 — pick one and document it.
6. **Add tests**: in `tests/`, cover upload/download round trip with identical content, over-limit rejection with no leftover files, forged extension rejected by magic-byte check, second upload of identical content deduplicated (one stored body), reference count correct after deletion, and another user's file not downloadable. Use a temp directory for storage.

## Code Examples

Excerpt from the companion example `app-lab/09-file-upload-storage/main.py` — the multipart upload session:

```python
class UploadSession:
    """一次分片上传：声明总大小/分片数/整文件哈希，逐片上传后合并。"""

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
```

Presigning (the signature binds method, key, and expiry):

```python
def presign(secret: bytes, method: str, key: str, ttl: int = 600,
            now: float | None = None) -> dict:
    expires = int(now if now is not None else time.time()) + ttl
    payload = f"{method}\n{key}\n{expires}".encode()
    signature = hmac.new(secret, payload, hashlib.sha256).hexdigest()
    return {"url": f"https://storage.example.com/{key}"
                   f"?expires={expires}&signature={signature}",
            "expires": expires, "signature": signature}
```

## Acceptance Criteria

- [ ] The reference example's assertions all pass, and you can explain when each upload route (direct/multipart/presigned) applies;
- [ ] The storage abstraction is in place: business code sees only put/get/delete and keys; swapping in object storage changes no business code;
- [ ] Metadata lives in the database and bodies in storage; keys are server-generated, original filenames never used as keys;
- [ ] The upload endpoint streams: chunked reads, abort over the limit, magic-byte type checks, no trust in extensions or Content-Type;
- [ ] Re-uploading identical content deduplicates to one stored body, and deletion truly removes data only when the reference count reaches zero;
- [ ] Downloads check ownership; other users' files are unreachable without leaking existence;
- [ ] Tests cover round-trip integrity, over-limit cleanup, forged-type rejection, deduplication, and unauthorized download, all passing.

## Common Pitfalls

- **Loading the whole file into memory**: `await file.read()` times concurrency equals OOM; read in streamed chunks.
- **Trusting extension/Content-Type**: both are client-declared and forgeable; check magic bytes, decode images for real.
- **Original filename as key**: collisions, path traversal, special characters; generate keys server-side, keep filenames in metadata.
- **File bodies as database BLOBs**: backups, caches, and connections all suffer; metadata in the database, bodies in object storage.
- **Skipping whole-file hash after multipart**: parts can all be valid yet assembled out of order; verify the merged file again.
- **Never cleaning abandoned parts**: orphaned parts bill storage forever; expire sessions and abort-clean them.
- **Letting clients choose presigned keys**: they can overwrite others' files; generate keys server-side bound to the user, verify the object on callback.
- **Reference-count races in deduplication**: non-atomic increments/decrements delete wrongly or leak; backstop with transactions/unique constraints plus periodic reconciliation.
- **Serving uploads from the main domain**: HTML/SVG stored XSS; isolate the download domain or send attachment headers.
