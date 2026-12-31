# 运行：python ai-lab/howto/06-separate-openapi-schemas/main.py
"""如何操作 06：模拟输入/输出分别生成 Schema（纯标准库）。"""

# Item: name 必填；price 有默认值 -> 输入可省略，输出必有
FIELDS = {"name": {"type": "string"}, "price": {"type": "number", "default": 0.0}}


def schemas(separate: bool) -> dict:
    if not separate:
        return {"Item": {"properties": FIELDS, "required": ["name"]}}
    return {
        "Item-Input": {"properties": FIELDS, "required": ["name"]},
        "Item-Output": {"properties": FIELDS, "required": ["name", "price"]},
    }


def main() -> None:
    print("separate=True（默认）：")
    for name, schema in schemas(True).items():
        print(f"  {name}: required={schema['required']}")
    print("separate=False：")
    for name, schema in schemas(False).items():
        print(f"  {name}: required={schema['required']}")

    assert schemas(True)["Item-Output"]["required"] == ["name", "price"]
    assert list(schemas(False)) == ["Item"]
    print("断言通过：拆分后输出版 price 必填，合并版只有一份")


if __name__ == "__main__":
    main()
