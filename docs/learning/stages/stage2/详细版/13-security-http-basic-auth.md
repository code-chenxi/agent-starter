# HTTP 基本认证

清单：[阶段2 13-security-http-basic-auth](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/security/http-basic-auth/（MIT 许可）

## 本节目标

- 能写 HTTPBasic 保护接口
- 知道 compare_digest 的原因
- 说清 Basic 的适用边界

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **base64 不是加密**：凭证等于明文，必须 HTTPS，否则等于广播密码
- **compare_digest 比对**：secrets.compare_digest 防时序攻击，别用 == 比密码
- **浏览器原生弹窗**：401+WWW-Authenticate: Basic 触发浏览器登录框，无需前端页面
- **无状态无登出**：每请求都带凭证，浏览器缓存后很难主动登出
- **适用面窄**：内部面板、临时保护文档页可以；正式用户系统用 OAuth2/JWT
- **密码别明文存**：服务端存哈希（如 bcrypt/argon2），比对时验哈希

</details>

最简单的用例是使用 HTTP 基础授权（HTTP Basic Auth）。

在 HTTP 基础授权中，应用需要请求头包含用户名与密码。

如果没有接收到 HTTP 基础授权，就返回 HTTP 401 "Unauthorized" 错误。

并返回响应头 `WWW-Authenticate`，其值为 `Basic`，以及可选的 `realm` 参数。

HTTP 基础授权让浏览器显示内置的用户名与密码提示。

输入用户名与密码后，浏览器会把它们自动发送至请求头。

### 简单的 HTTP 基础授权 { #simple-http-basic-auth }

* 导入 `HTTPBasic` 与 `HTTPBasicCredentials`
* 使用 `HTTPBasic` 创建“`security` 方案”
* 在*路径操作*的依赖项中使用 `security`
* 返回类型为 `HTTPBasicCredentials` 的对象：
    * 包含发送的 `username` 与 `password`

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import HTTPBasic, HTTPBasicCredentials

app = FastAPI()

security = HTTPBasic()

@app.get("/users/me")
def read_current_user(credentials: Annotated[HTTPBasicCredentials, Depends(security)]):
    return {"username": credentials.username, "password": credentials.password}
```

第一次打开 URL（或在 API 文档中点击 **Execute** 按钮）时，浏览器要求输入用户名与密码：

![官方示意图](../assets/13-security-http-basic-auth-official-image12.png)

### 检查用户名 { #check-the-username }

以下是更完整的示例。

使用依赖项检查用户名与密码是否正确。

为此要使用 Python 标准模块 [`secrets`](https://docs.python.org/3/library/secrets.html) 检查用户名与密码。

`secrets.compare_digest()` 需要仅包含 ASCII 字符（英语字符）的 `bytes` 或 `str`，这意味着它不适用于像`á`一样的字符，如 `Sebastián`。

为了解决这个问题，我们首先将 `username` 和 `password` 转换为使用 UTF-8 编码的 `bytes` 。

然后我们可以使用 `secrets.compare_digest()` 来确保 `credentials.username` 是 `"stanleyjobson"`，且 `credentials.password` 是`"swordfish"`。

```python
import secrets
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

app = FastAPI()

security = HTTPBasic()

def get_current_username(
    credentials: Annotated[HTTPBasicCredentials, Depends(security)],
):
    current_username_bytes = credentials.username.encode("utf8")
    correct_username_bytes = b"stanleyjobson"
    is_correct_username = secrets.compare_digest(
        current_username_bytes, correct_username_bytes
    )
    current_password_bytes = credentials.password.encode("utf8")
    correct_password_bytes = b"swordfish"
    is_correct_password = secrets.compare_digest(
        current_password_bytes, correct_password_bytes
    )
    if not (is_correct_username and is_correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username

@app.get("/users/me")
def read_current_user(username: Annotated[str, Depends(get_current_username)]):
    return {"username": username}
```

这类似于：

```Python
if not (credentials.username == "stanleyjobson") or not (
    credentials.password == "swordfish"
):
    # 返回某个错误
    ...
```

但使用 `secrets.compare_digest()`，可以防御**时差攻击**，更加安全。

#### 时差攻击 { #timing-attacks }

什么是**时差攻击**？

假设攻击者试图猜出用户名与密码。

他们发送用户名为 `johndoe`，密码为 `love123` 的请求。

然后，Python 代码执行如下操作：

```Python
if "johndoe" == "stanleyjobson" and "love123" == "swordfish":
    ...
```

但就在 Python 比较完 `johndoe` 的第一个字母 `j` 与 `stanleyjobson` 的 `s` 时，它就会返回 `False`，因为 Python 已经知道这两个字符串不相同了，它会这么想，**没必要浪费更多时间执行剩余字母的对比计算了**。应用就会返回**错误的用户名或密码**。

但接下来，攻击者继续尝试用户名 `stanleyjobsox` 和密码 `love123`。

应用代码会执行类似下面的操作：

```Python
if "stanleyjobsox" == "stanleyjobson" and "love123" == "swordfish":
    ...
```

此时，Python 要对比 `stanleyjobsox` 与 `stanleyjobson` 中的 `stanleyjobso`，才能知道这两个字符串不一样。因此会多花费几微秒来返回**错误的用户名或密码**。

##### 反应时间对攻击者的帮助 { #the-time-to-answer-helps-the-attackers }

通过服务器花费了更多微秒才发送**错误的用户名或密码**响应，攻击者会知道猜对了一些内容，起码开头的一些字母是正确的。

然后，他们就可以再次尝试，因为他们知道正确的用户名可能更接近 `stanleyjobsox`，而不是 `johndoe`。

##### **专业**攻击 { #a-professional-attack }

当然，攻击者不用手动操作，而是编写每秒可能执行数千甚至数百万次测试的攻击程序，每次只会多找到一个正确字符。

但是，在您的应用的**帮助**下，攻击者利用时间差，就能在几分钟或几小时内，以这种方式猜出正确的用户名和密码。

##### 使用 `secrets.compare_digest()` 修补 { #fix-it-with-secrets-compare-digest }

在此，代码中使用了 `secrets.compare_digest()`。

简单的说，它使用相同的时间对比 `stanleyjobsox` 和 `stanleyjobson`，还有 `johndoe` 和 `stanleyjobson`。对比密码时也一样。

在代码中使用 `secrets.compare_digest()` ，就可以安全地防御这整类安全攻击。

#### 返回错误 { #return-the-error }

检测到凭证不正确后，返回 `HTTPException` 及状态码 401（与无凭证时返回的内容一样），并添加响应头 `WWW-Authenticate`，让浏览器再次显示登录提示：

```python
import secrets
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

app = FastAPI()

security = HTTPBasic()

def get_current_username(
    credentials: Annotated[HTTPBasicCredentials, Depends(security)],
):
    current_username_bytes = credentials.username.encode("utf8")
    correct_username_bytes = b"stanleyjobson"
    is_correct_username = secrets.compare_digest(
        current_username_bytes, correct_username_bytes
    )
    current_password_bytes = credentials.password.encode("utf8")
    correct_password_bytes = b"swordfish"
    is_correct_password = secrets.compare_digest(
        current_password_bytes, correct_password_bytes
    )
    if not (is_correct_username and is_correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username

@app.get("/users/me")
def read_current_user(username: Annotated[str, Depends(get_current_username)]):
    return {"username": username}
```

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
security = HTTPBasic()<br>
<br>
def auth(cred=Depends(security)):<br>
&nbsp;&nbsp;&nbsp;&nbsp;ok = secrets.<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">compare_digest</span>(cred.username, &#x27;admin&#x27;)<br>
&nbsp;&nbsp;&nbsp;&nbsp;ok &amp;= secrets.compare_digest(cred.password, PW)<br>
&nbsp;&nbsp;&nbsp;&nbsp;if not ok: raise HTTPException(401, headers={&#x27;WWW-Authenticate&#x27;: &#x27;Basic&#x27;})
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">compare_digest 比对</b>：secrets.compare_digest 防时序攻击，别用 == 比密码</span></div>
</div>
</div>

## 一问一答

**问**：Basic 凭证怎么编码？

<details><summary>看答案</summary>
base64，等于明文，必须 HTTPS。
</details>

**问**：为什么不用 == 比密码？

<details><summary>看答案</summary>
时序攻击，用 compare_digest。
</details>

**问**：触发浏览器弹窗靠什么？

<details><summary>看答案</summary>
401 + WWW-Authenticate: Basic。
</details>

## 项目对照（agent-starter）

对照 agent-starter：部署到服务器后想临时保护 /docs，用 HTTPBasic 挡一层最快；正式产品登录不要用它。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

HTTPBasic 是最古老的认证：浏览器弹窗输账号密码，base64 编码随请求发——只配 HTTPS，只适合内部小工具。

- http 明文下用 Basic，密码裸奔
- 用 == 比对密码

## 本章自检

- [ ] 能写 HTTPBasic 保护接口
- [ ] 知道 compare_digest 的原因
- [ ] 说清 Basic 的适用边界
- [ ] 示例 `examples/stage2/13_security_http_basic_auth.py` 能独立跑通并看懂每条断言
