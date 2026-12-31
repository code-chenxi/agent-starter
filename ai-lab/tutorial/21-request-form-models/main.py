# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/21-request-form-models/main.py
"""阶段 1-21 表单模型：一组表单字段打包成 Pydantic 模型，用 Form() 注入。

运行（在 ai-lab 目录下）：uv run fastapi dev tutorial/21-request-form-models/main.py
"""

from typing import Annotated, Literal

from fastapi import FastAPI, Form, UploadFile
from pydantic import BaseModel

app = FastAPI()


# 表单字段声明成模型，和查询/Cookie/请求头模型的思路一致：
# 字段集中声明、可复用、校验规则写在一处。
class FormData(BaseModel):
    username: str
    password: str


# 参数类型写模型、来源写 Form()，框架从表单字段里逐个取值组装。
@app.post("/login/")
async def login(data: Annotated[FormData, Form()]):
    # 演示用：直接把模型返回（真实登录接口不要回显密码）。
    return data


# 变体：extra="forbid" 后，多提交一个没声明的表单字段就会 422。
class StrictFormData(BaseModel):
    username: str
    password: str

    model_config = {"extra": "forbid"}


@app.post("/login/strict/")
async def login_strict(data: Annotated[StrictFormData, Form()]):
    return data


# 组合用法：多个表单模型 + 单个表单字段可以共存，各自独立提取校验。
# Preferences.tags 是 list，表单里同名字段出现多次会被收成列表。
class Profile(BaseModel):
    name: str


class Preferences(BaseModel):
    tags: list[str] = []


@app.post("/profiles/combined/")
async def create_profile_combined(
    profile: Annotated[Profile, Form()],
    preferences: Annotated[Preferences, Form()],
    token: Annotated[str, Form()],
):
    return {"profile": profile, "preferences": preferences, "token": token}


# 可选模型：类型写 模型 | None 且默认值 None。
# name、age 都不提交时 profile 是 None；提交任意一个就要求两个都齐。
class ProfileWithAge(BaseModel):
    name: str
    age: int


@app.post("/profiles/optional/")
async def create_profile_optional(
    token: Annotated[str, Form()],
    profile: Annotated[ProfileWithAge | None, Form()] = None,
):
    return {"token": token, "profile": profile}


# 可选的联合模型：用 discriminator 指定靠哪个字段区分类型。
# kind=person 按 Person 校验，kind=company 按 Company 校验；
# 整个参数可选，不提交时是 None。
class Person(BaseModel):
    kind: Literal["person"]
    name: str


class Company(BaseModel):
    kind: Literal["company"]
    company_name: str


@app.post("/contacts/optional-union/")
async def create_contact_optional_union(
    contact: Annotated[Person | Company | None, Form(discriminator="kind")] = None,
):
    return contact


# 组合联合模型：一个接口里放两组联合，各用各的判别字段，
# 再加一个普通表单字段 token。
class PersonV2(BaseModel):
    contact_type: Literal["person"]
    name: str


class CompanyV2(BaseModel):
    contact_type: Literal["company"]
    company_name: str


class Email(BaseModel):
    notification_type: Literal["email"]
    email: str


class SMS(BaseModel):
    notification_type: Literal["sms"]
    phone: str


@app.post("/contacts/combined-unions/")
async def create_contact_combined_unions(
    contact: Annotated[PersonV2 | CompanyV2, Form(discriminator="contact_type")],
    token: Annotated[str, Form()],
    notification: Annotated[
        Email | SMS | None, Form(discriminator="notification_type")
    ] = None,
):
    return {"contact": contact, "notification": notification, "token": token}


# 表单模型和文件混搭：模型字段走 Form()，文件参数写 UploadFile，
# 请求编码自动是 multipart/form-data。
@app.post("/profiles/with-avatar/")
async def create_profile_with_avatar(
    profile: Annotated[Profile, Form()], avatar: UploadFile
):
    return {"profile": profile, "filename": avatar.filename}
