# 运行：python ai-lab/howto/01-pydantic-v2-migration/main.py
"""如何操作 01：模拟 Pydantic v1 -> v2 改名对照与语义差异（纯标准库）。"""

RENAMES = {
    "class Config: orm_mode": "model_config = ConfigDict(from_attributes=True)",
    "parse_obj(data)": "model_validate(data)",
    "from_orm(obj)": "model_validate(obj)",
    ".dict()": ".model_dump()",
    ".json()": ".model_dump_json()",
    "@validator": "@field_validator",
    "@root_validator": "@model_validator",
}


class ItemV2:
    """手写一个 v2 风格模型：model_validate / model_dump。"""

    def __init__(self, name: str, price: float, tags: list | None = None):
        self.name = name.strip()          # field_validator 的效果
        self.price = float(price)
        self.tags = tags or []

    @classmethod
    def model_validate(cls, data):
        if isinstance(data, dict):
            return cls(**data)
        return cls(name=data.name, price=data.price)  # from_attributes

    def model_dump(self) -> dict:
        return {"name": self.name, "price": self.price, "tags": self.tags}


def main() -> None:
    print("== v1 -> v2 改名对照 ==")
    for old, new in RENAMES.items():
        print(f"{old:28} -> {new}")

    item = ItemV2.model_validate({"name": " pen ", "price": "9.9"})
    print("\nmodel_validate 后 model_dump：", item.model_dump())

    print("\n语义差异提醒：Optional[str] 在 v2 必填，要写 = None 才有默认值")

    assert item.model_dump() == {"name": "pen", "price": 9.9, "tags": []}
    assert RENAMES[".dict()"] == ".model_dump()"
    print("断言通过：改名对照与 v2 风格调用一致")


if __name__ == "__main__":
    main()
