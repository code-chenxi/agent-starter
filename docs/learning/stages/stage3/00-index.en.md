# Deployment Overview

Learning index: [Deployment 00-index](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/deployment/ (MIT License)

## Objectives for This Section

- Be able to explain what deployment means and how it differs from the development stage;
- Know that deployment usually means putting the application on a remote machine with a server program;
- Be able to distinguish the two deployment strategies: deploying a server yourself vs. using a cloud service;
- Know that FastAPI Cloud is the official cloud deployment option.

Deploying a **FastAPI** application is relatively easy.

## What Does Deployment Mean { #what-does-deployment-mean }

**Deploying** an application means performing the necessary steps to make it **available to users**.

For a **Web API**, this usually involves putting it on a **remote machine** with a performant and stable **server program**, so that your **users** can **access** your application efficiently, without interruptions or other problems.

This is in stark contrast to the **development** stage, where you constantly change code, break code, fix code, stop and restart the development server back and forth, and so on.

## Deployment Strategies { #deployment-strategies }

Depending on your use case and the tools you use, there are many ways to achieve this.

You can use some tools to **deploy a server** yourself, or you can use a **cloud service** that does part of the work for you, or other possible options.

For example, we (the FastAPI team) built [**FastAPI Cloud**](https://fastapicloud.com) to make deploying FastAPI apps to the cloud as smooth as possible, while keeping the same developer experience as when developing with FastAPI.

I will show you some of the main concepts you might want to keep in mind when deploying a **FastAPI** application (although most of them apply to any other type of web application).

In the following sections, you will see more details to keep in mind and some tips. ✨
