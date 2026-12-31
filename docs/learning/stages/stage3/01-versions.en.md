# Version Management

Learning index: [Deployment 01-versions](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/deployment/versions/ (MIT License)

## Objectives for This Section

- Know that FastAPI is still 0.x and every version may have breaking changes;
- Be able to pin the FastAPI version with `==` or a version range;
- Be able to distinguish the meanings of PATCH and MINOR version changes;
- Be able to add tests first, then upgrade after they pass and pin the new version;
- Know that you don't need to pin Starlette yourself, and Pydantic can be pinned to a suitable version above 1.0.0.

**FastAPI** is already used in production in many applications and systems. And test coverage is maintained at 100%. But its development is still moving fast.

New features are often added, bugs are regularly fixed, and the code is still being continuously improved.

That is why the current version is still `0.x.x`, reflecting that each version may have breaking changes. This follows the [Semantic Versioning](https://semver.org/) conventions.

You can use **FastAPI** now to create production applications (you may have already been doing so for a while); you just need to make sure the version you use works correctly with the rest of your code.

## Pin Your `fastapi` Version { #pin-your-fastapi-version }

The first thing you should do is "pin" the **FastAPI** version you are using to the specific latest version you know works for your application.

For example, suppose you use version `0.112.0` in your application.

If you use a `requirements.txt` file, you can specify the version with the following command:

```txt
fastapi[standard]==0.112.0
```

This means you will use version `0.112.0`.

Or you can also pin it as:

```txt
fastapi[standard]>=0.112.0,<0.113.0
```

This means you will use `0.112.0` or higher, but lower than `0.113.0`; for example, version `0.112.2` will still be accepted.

If you use any other tool to manage your installation, such as `uv`, Poetry, Pipenv, or others, they all have a way to define a specific version of a package.

## Available Versions { #available-versions }

You can check the available versions in the [release notes](https://fastapi.tiangolo.com/release-notes/) (for example, to see the current latest version).

## About Versions { #about-versions }

Following the Semantic Versioning conventions, any version below `1.0.0` may add breaking changes.

FastAPI also follows the convention that any "PATCH" version change is for bug fixes and non-breaking changes.

> **Tip: Tip**
>
>
> "PATCH" is the last number; for example, in `0.2.3`, the PATCH version is `3`.

Therefore, you should be able to pin to a version like this:

```txt
fastapi>=0.45.0,<0.46.0
```

Breaking changes and new features are added in "MINOR" versions.

> **Tip: Tip**
>
>
> "MINOR" is the middle number; for example, in `0.2.3`, the MINOR version is `2`.

## Upgrading the FastAPI Versions { #upgrading-the-fastapi-versions }

You should add tests for your application.

Writing tests with **FastAPI** is very simple (thanks to Starlette); see the documentation: [Testing](https://fastapi.tiangolo.com/tutorial/testing/)

After adding tests, you can upgrade the **FastAPI** version to a newer version and run the tests to make sure all the code works correctly.

If everything is fine, or after making the necessary changes and all tests pass, you can pin `fastapi` to the new version.

## About Starlette { #about-starlette }

You should not pin the `starlette` version.

Different versions of **FastAPI** will use specific newer versions of Starlette.

Therefore, **FastAPI** itself can use the correct Starlette version.

## About Pydantic { #about-pydantic }

Pydantic includes tests for **FastAPI** as well as its own tests, so new versions of Pydantic (above `1.0.0`) are always compatible with FastAPI.

You can pin Pydantic to any version above `1.0.0` that suits you.

For example:

```txt
pydantic>=2.7.0,<3.0.0
```
