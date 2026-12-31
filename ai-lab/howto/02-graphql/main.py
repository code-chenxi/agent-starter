# 运行：python ai-lab/howto/02-graphql/main.py
"""如何操作 02：模拟 GraphQL 选字段查询 vs REST 全量返回（纯标准库）。"""

USER = {"name": "Patrick", "age": 100, "email": "p@example.com"}


def rest_user() -> dict:
    """REST：接口返回什么，客户端就拿到什么。"""
    return dict(USER)


def graphql_user(fields: list[str]) -> dict:
    """GraphQL：客户端声明要哪些字段，服务端只拼这些。"""
    return {f: USER[f] for f in fields if f in USER}


def main() -> None:
    print("REST  GET /user        ->", rest_user())
    print("GraphQL { user { name } } ->", graphql_user(["name"]))
    print("GraphQL { user { name age } } ->", graphql_user(["name", "age"]))
    print("\n真实接入：strawberry.Schema + GraphQLRouter 挂到 /graphql，")
    print("与 REST 路径共存；先评估收益是否盖得过缓存/限流代价。")

    assert graphql_user(["name"]) == {"name": "Patrick"}
    assert set(rest_user()) == {"name", "age", "email"}
    print("断言通过：GraphQL 只返回声明的字段")


if __name__ == "__main__":
    main()
