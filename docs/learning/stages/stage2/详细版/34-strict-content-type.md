# 严格 Content-Type（清单 阶段2 34-strict-content-type）

官方：https://fastapi.tiangolo.com/advanced/strict-content-type/
示例：`examples/stage2/34_strict_content_type.py`

## 1. 背景：简单请求与 CSRF
浏览器跨站发请求时，带 application/json 的请求会触发 CORS 预检，恶意网站过不了。但有一种「简单请求」不触发预检：如表单提交、或不带特殊头的 fetch。攻击者可以让受害者浏览器向本地/内网服务（localhost 的开发服务、内网 Agent）发一个不带 Content-Type（或带 text/plain）的请求，体里塞 JSON 文本。若服务端「看着像 JSON 就按 JSON 解析」，伪造请求就生效了——这是 CSRF 的变体，本地运行的 AI 工具服务尤其容易中招。

## 2. 严格模式的行为
新版 FastAPI 默认 `strict_content_type=True`：
- 请求体带 Content-Type: application/json：正常按 JSON 解析。
- 无 Content-Type：不按 JSON 解析，体被当作原始内容，模型校验失败 422。
- 表单（application/x-www-form-urlencoded、multipart）等按各自类型处理，不受影响。
本机实测：严格模式无头 POST 返回 422，带 json 头 200；宽松模式无头 200。示例完整对比了三种情况。

## 3. 为什么默认严格
安全默认值原则：绝大多数正规客户端（httpx、fetch、axios、curl -H）都会带对 Content-Type，严格模式对它们零影响；受影响的只有不带头的老脚本和攻击请求。把默认设为严格，等于替所有升级者自动堵上这个洞。代价是升级后个别老客户端突然 422，需要排查——这是值得的交换，但要知道有这回事，老教程不会提。

## 4. 排查 422 的顺序
接口收到 JSON 体却报校验错误时：
1. 看客户端实际发的 Content-Type（抓包或日志），是不是缺失或写成了 text/plain。
2. 看体是不是真 JSON（单引号、尾逗号等）。
3. 再看模型字段是否对得上。
很多「本地 curl 能通、脚本不通」就是第一步：curl 手动加了头，脚本忘了。

## 5. 什么时候才关
`FastAPI(strict_content_type=False)` 恢复宽松解析。考虑关的场景：确有无法修改的老客户端、服务只在受控内网且有其他鉴权层。即便关，也要评估：服务是否监听 localhost 供浏览器可达、是否有鉴权、伪造请求能造成什么后果（Agent 服务能调工具，后果不小）。原则：能修客户端就别关服务端。

## 6. 与 CORS 的关系
CORS 管的是浏览器跨站读响应与预检，严格 Content-Type 管的是服务端解析伪造体。两者互补：CORS 配置再严，简单请求仍能发出去（只是读不到响应）；严格模式让伪造体根本不被当 JSON 执行。本地 Agent 服务两个都要重视：CORS 白名单 + 严格模式默认开。

## 7. 联系本项目
本项目 /agent 的正规调用都带 json 头，严格模式无感。将来做本地 Agent 服务供浏览器页面调用时：保持严格默认、CORS 只放行自己的前端域名、再加 token 鉴权，三层一起。示例的对比可直接当回归测试：无头请求必须 422，防止有人误关严格模式。

## 8. 测试要点
- 无头 JSON 体 → 422。
- 带 json 头 → 200。
- 表单接口不受影响 → 正常。
三条钉住默认行为，升级框架后跑一遍确认没变。

## 9. 客户端带头的正确姿势
```python
# httpx：json= 参数自动带 application/json
httpx.post(url, json={"text": "hi"})
# 手动拼体时必须自己带头
httpx.post(url, content='{"text": "hi"}',
           headers={"content-type": "application/json"})
```
curl 同理：-d 发体默认 application/x-www-form-urlencoded，要 -H 'Content-Type: application/json'。示例里严格模式无头 422、带头 200，差别就在这个头。写调用代码优先用 json= 参数，少手动拼字符串。

## 10. 与鉴权的关系
严格 Content-Type 不是鉴权：带对头的伪造请求仍能进来（攻击者用非浏览器工具时）。它防的是浏览器跨站简单请求这一特定向量。真正的访问控制靠 token/会话鉴权；本地服务还要考虑监听地址（只绑 127.0.0.1 还是 0.0.0.0）。三层分工：监听地址管可达性，鉴权管身份，严格模式管浏览器伪造向量。

## 11. 升级检查单
升级 FastAPI 后与 Content-Type 相关的回归：正规 JSON 调用仍 200、无头伪造体 422、表单/上传接口正常、老脚本清单逐个验证。把示例的三方对比做成固定测试，升级时自动跑，别靠人记。

## 12. 回归测试形态
```python
def test_no_content_type_rejected():
    r = client.post("/agent", content='{"text": "hi"}')
    assert r.status_code == 422

def test_json_content_type_ok():
    r = client.post("/agent", json={"text": "hi"})
    assert r.status_code == 200
```
第一条守严格默认不被误关，第二条守正规调用不受影响。示例文件已演示三方对比，迁进项目测试套件时就是这两条加表单接口一条。

## 13. 本地服务自查
服务绑 127.0.0.1 时浏览器仍可达，恶意网站能打简单请求；绑 0.0.0.0 则局域网可达。自查三项：监听地址、鉴权、严格模式是否默认开。Agent 类本地工具三项都要过关。

## 14. 记忆句
没带 Content-Type 的 JSON 体，严格模式一律不认——这是防伪造，不是找麻烦。

## 15. 与表单接口的区分
表单提交的 Content-Type 是 application/x-www-form-urlencoded 或 multipart，严格模式按表单解析，不受 JSON 规则影响。排查时先分清接口期望哪种体：JSON 接口查 json 头，表单接口查字段编码。把 JSON 发给表单接口或反之，错误信息完全不同，别混为一谈。

## 16. 结论
保持默认严格，修客户端带头，回归测试钉住行为——三件事做完，这节就落地了。

## 常见坑
- 升级后老脚本 422，不知是严格模式，乱改模型。
- 为省事全局关严格，本地服务暴露给恶意网站。
- 以为配了 CORS 就防了伪造请求。
- 客户端 Content-Type 写成 text/plain 还指望按 JSON 解析。

## 本章自检
- [ ] 能说清严格模式默认行为与实测结果
- [ ] 能解释它防的攻击与 CORS 的分工
- [ ] 知道排查 JSON 体 422 的顺序
