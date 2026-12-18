# SQLite 与 SQL 基础（清单 阶段4 03-sqlite）

## 一句话

**SQLite 是嵌入式数据库：整个库就是一个文件，零配置、零服务进程**，是个人项目与原型阶段存结构化数据的首选。

## 要点

- **标准库自带 `sqlite3`**，不用装任何东西；`sqlite3.connect("app.db")` 打开或创建库文件。
- **核心 SQL 四件套**：`CREATE TABLE` 建表、`INSERT` 插入、`SELECT ... WHERE` 查询、`UPDATE/DELETE` 改删。
- **参数化查询防注入**：用 `?` 占位符传参，**绝不字符串拼接 SQL**。
- **事务保证原子性**：一组操作要么全成功要么全回滚，`commit()` 提交。
- **需要 ORM 时用 SQLAlchemy**：模型类映射表，FastAPI 官方教程的 SQL 章节走这条路。

## 项目对照

- starter 存对话历史、任务记录先用 SQLite 落地，部署时注意文件持久化（容器 volume/托管存储）。
- 车联网项目存车辆轨迹/上报数据，SQLite 足够起步，量大了再迁 PostgreSQL。
- 测试用内存库 `sqlite3.connect(":memory:")`，每测一份干净数据。

## 常见误解

- 以为 SQLite 是「玩具」——它支撑着无数生产应用，**单机、中小并发场景完全够用**。
- 以为拼接 SQL 没问题——注入漏洞就是这么来的，占位符是铁律。

## 自测题

1. SQLite 与 MySQL 这类数据库的根本区别？
2. 为什么必须用参数化查询？
3. 测试时用什么方式得到干净数据库？

<details>
<summary>折叠答案</summary>

1. SQLite 是嵌入式库，数据在一个文件里、无独立服务进程；MySQL 是独立服务，多客户端网络连接。
2. 防止 SQL 注入：参数与 SQL 语句分离，用户输入不会被当作 SQL 执行。
3. 连接 `:memory:` 内存库，或用 pytest 的 tmp_path 建临时文件库。

</details>

## 示例

运行 `examples/stage4/03_sqlite.py`：内存库演示建表、参数化插入、查询、事务回滚。
