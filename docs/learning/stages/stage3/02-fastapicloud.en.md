# FastAPI Cloud

Learning index: [Deployment 02-fastapicloud](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/deployment/fastapicloud/ (MIT License)

## Objectives for This Section

- Be able to deploy to FastAPI Cloud with the single command `uv run fastapi deploy`;
- Know that when not logged in, the CLI opens a browser to complete authentication;
- Be able to explain that FastAPI Cloud handles HTTPS, replicas, auto-scaling, and more for you;
- Know that you can also deploy following other cloud providers' guides, or deploy yourself to your own server.

You can deploy your FastAPI app to [FastAPI Cloud](https://fastapicloud.com) with **one command**. 🚀

<div class="termy">

```console
$ uv run fastapi deploy

Deploying to FastAPI Cloud...

✅ Deployment successful!

🐔 Ready the chicken! Your app is ready at https://myapp.fastapicloud.dev
```

</div>

The CLI automatically detects your FastAPI app and deploys it to the cloud. If you are not yet logged in, a browser opens automatically to complete the authentication flow.

That's it! Now you can access your app via that URL. ✨

## About FastAPI Cloud { #about-fastapi-cloud }

**[FastAPI Cloud](https://fastapicloud.com)** is built by the author and team behind **FastAPI**.

It lets you **build**, **deploy**, and **access** your API with minimal effort.

It brings the **developer experience** of building apps with FastAPI to the process of **deploying** apps to the cloud as well. 🎉

It also handles most of what is needed when deploying an app for you, such as:

* HTTPS
* Replicas, request-based auto-scaling
* And more

FastAPI Cloud is the main sponsor and funder of the *FastAPI and friends* open source projects. ✨

## Deploy to Other Cloud Providers { #deploy-to-other-cloud-providers }

FastAPI is open source and based on standards. You can deploy a FastAPI app to any cloud provider you choose.

Just follow your chosen cloud provider's guide to deploy a FastAPI app. 🤓

## Deploy to Your Own Server { #deploy-your-own-server }

In the later **deployment** guides, I will also explain all the details to help you understand what happens behind the scenes, what needs to be done, and how to deploy a FastAPI app yourself, including to your own server. 🤓
