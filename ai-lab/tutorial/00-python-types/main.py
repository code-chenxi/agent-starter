# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/00-python-types/main.py
"""阶段 1 / 00-python-types：Python 类型提示的最小可运行对照。

文档讲的是标准 Python 类型提示，这里把片段补全成能跑的函数并挂到路由上：
- 参数用冒号声明类型（first_name: str），编辑器据此补全与查错；
- 泛型 list[str]、dict[str, float] 声明内部值的类型；
- int | str 是 Union，str | None 表示可能为 None；
- 类可以作为类型，Annotated 第一个参数才是实际类型。
直接运行本文件会打印演示并做断言自检。
"""

from typing import Annotated, Any

from fastapi import FastAPI

app = FastAPI()


def get_full_name(first_name: str, last_name: str) -> str:
    # 有了 str 提示，编辑器知道 first_name 有 title() 方法。
    return first_name.title() + " " + last_name.title()


def get_name_with_age(name: str, age: int) -> str:
    # age 是 int，不能直接和 str 相加，要先 str(age) 转换。
    return name + " is this old: " + str(age)


def process_items(items: list[str]) -> list[str]:
    # list[str]：列表里每个元素都是 str。
    return [item.title() for item in items]


def process_prices(prices: dict[str, float]) -> float:
    # dict[str, float]：键是 str，值是 float。
    return sum(prices.values())


def process_item(item: int | str) -> str:
    # Union：item 可以是 int 或 str。
    return f"item={item!r}"


def say_hi(name: str | None = None) -> str:
    # str | None：可能是字符串，也可能是 None，用前先判空。
    return f"Hey {name}!" if name is not None else "Hello World"


class Person:
    def __init__(self, name: str):
        self.name = name


def get_person_name(one_person: Person) -> str:
    # one_person 是 Person 的实例，不是 Person 类本身。
    return one_person.name


def say_hello(name: Annotated[str, "this is just metadata"]) -> str:
    # Annotated 第一个参数 str 才是实际类型，其余是元数据。
    return f"Hello {name}"


def some_function(data: Any) -> Any:
    return data


@app.get("/full-name")
def read_full_name(first_name: str = "john", last_name: str = "doe"):
    return {"full_name": get_full_name(first_name, last_name)}


@app.get("/hi")
def read_hi(name: str | None = None):
    return {"message": say_hi(name)}


def main() -> None:
    print(get_full_name("john", "doe"))
    print(get_name_with_age("john", 30))
    print(process_items(["apple", "pear"]))
    print(process_prices({"apple": 1.5, "pear": 2.5}))
    print(process_item(42), process_item("x"))
    print(say_hi("john"), say_hi())
    print(get_person_name(Person("john")))
    print(say_hello("john"))
    assert get_full_name("john", "doe") == "John Doe"
    assert process_prices({"a": 1.0, "b": 2.0}) == 3.0
    assert say_hi() == "Hello World"
    print("断言通过：类型提示示例可运行")


if __name__ == "__main__":
    main()
