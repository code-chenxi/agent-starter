# Concurrency and async / await ⭐

Learning index: [Tutorial - User Guide 00-async](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/async/ (MIT license)

## Goals for this section

- Be able to explain that asynchronous code is suited to waiting on I/O, and the difference between concurrency and parallelism
- Be able to use `async def` + `await` to call libraries that support `await`
- Know to use `def` when `await` is not supported, and that `def` path operations run in a thread pool
- Be able to judge whether a path operation should use `async def` or `def`

Some background on the `async def` syntax for path operation functions, and on asynchronous code, concurrency and parallelism.

## In a hurry? { #in-a-hurry }

<abbr title="too long; didn't read"><strong>TL;DR:</strong></abbr>

If you are using third-party libraries that tell you to call them with `await`, like:

```Python
results = await some_library()
```

then declare your *path operation functions* with `async def`, like:

```Python hl_lines="2"
@app.get("/")
async def read_results():
    results = await some_library()
    return results
```

> **Note**
>
>
> You can only use `await` inside functions created with `async def`.
>

---

If you are using a third-party library that communicates with something (a database, an API, the file system, etc.) and doesn't support using `await` (this is currently the case for most database libraries), then declare your *path operation functions* as normal, with just `def`, like:

```Python hl_lines="2"
@app.get("/")
def results():
    results = some_library()
    return results
```

---

If your application (somehow) doesn't have to communicate with anything else and wait for it to respond, use `async def`, even if you don't need to use `await` inside your function.

---

If you don't know, use `def`.

---

**Note**: You can mix `def` and `async def` in your *path operation functions* as much as you need, and define each one using the best option for you. FastAPI will do the right thing with them.

Either way, in any of the cases above, FastAPI will still work asynchronously and be extremely fast.

But by following the steps above, it will be able to do some performance optimizations.

## Technical details { #technical-details }

Modern versions of Python support **"asynchronous code"** using something called **"coroutines"**, with `async` and `await` syntax.

Let's see each part in the sections below:

* **Asynchronous code**
* **`async` and `await`**
* **Coroutines**

## Asynchronous code { #asynchronous-code }

Asynchronous code just means that the language 💬 has a way to tell the computer / program 🤖 that at some point in the code, it 🤖 will have to wait for something else to finish somewhere else. Let's say that something else is called "slow-file" 📝.

So, during that time, the computer can go and do some other work while "slow-file" 📝 finishes.

Then the computer / program 🤖 will come back every time it has a chance, either because it's waiting again or because it 🤖 finished all the work it had, and it 🤖 will check if any of the tasks it's waiting for has already finished, and do whatever it has to do with them.

Then it 🤖 will take the first one that finished (maybe our "slow-file" 📝) and continue with whatever is related to that.

This "waiting for something else" is normally referred to as some relatively slow (compared to the processor and RAM memory) <abbr title="Input and Output">I/O</abbr> operation, like waiting for:

* the data from the client to be sent through the network
* the data sent by your program to be received by the client through the network
* the contents of a file in the disk to be read by the system and given to your program
* the contents your program gave to the system to be written to disk
* a remote API operation
* a database operation to finish
* a database query to return the results
* etc.

As most of the execution time is spent waiting for <abbr title="Input and Output">I/O</abbr> operations, they are called "I/O bound" operations.

It's called "asynchronous" because the computer / program doesn't have to be "synchronized" with the slow task, waiting for the exact moment when the task finishes, doing nothing in the meantime, before continuing its work when it can get the task results.

Instead, as an "asynchronous" system, once it finishes, the task can be queued for a while (microseconds) while the computer / program finishes whatever it was doing, and then come back to get the results and continue working with them.

For "synchronous" (in contrast to "asynchronous") they also normally use the word "sequential", as the computer / program executes all the steps in sequence, even if those steps involve waiting, before switching to another task.

### Concurrency and burgers { #concurrency-and-burgers }

The idea of **asynchronous** code above is sometimes also referred to as **"concurrency"**, and it's different from **"parallelism"**.

Both **concurrency** and **parallelism** are related to "different things happening more or less at the same time".

But the details about *concurrency* and *parallelism* are very different.

To know the difference, imagine the following story about burgers:

### Concurrent burgers { #concurrent-burgers }

You go with your significant other to a fast food place, you get in line at the back, and the cashier is taking orders from the people in front of you. 😍

![Concurrent burgers ①: waiting in line to order](assets/00-async-official-concurrent-burgers-01.png)

Then it's your turn, and you order two very fancy burgers for your significant other and for you. 🍔🍔

![Concurrent burgers ②: your turn to order two burgers](assets/00-async-official-concurrent-burgers-02.png)

The cashier tells something to the cooks in the kitchen, letting them know that they have to prepare your burgers (even though they are currently preparing burgers for previous customers).

![Concurrent burgers ③: the cashier tells the kitchen to prepare the food](assets/00-async-official-concurrent-burgers-03.png)

You pay. 💸

The cashier gives you a turn number.

![Concurrent burgers ④: getting your turn number](assets/00-async-official-concurrent-burgers-04.png)

While you wait, you and your significant other go and pick a table and you sit and talk for a long time (because the burgers are fancy and take some time to prepare).

While you sit at the table with your significant other waiting for the burgers, you can use that time to appreciate how awesome, cute and smart your significant other is ✨😍✨.

![Concurrent burgers ⑤: sitting and talking while waiting for your number to be called](assets/00-async-official-concurrent-burgers-05.png)

While you talk with your significant other during the wait, you check the counter display with numbers from time to time to see if it's already your turn.

Then at some point, it's finally your turn. You go to the counter, get the burgers and go back to the table.

![Concurrent burgers ⑥: the display shows your number](assets/00-async-official-concurrent-burgers-06.png)

You enjoy the burgers and have a great time. ✨

![Concurrent burgers ⑦: enjoying the burgers after picking them up](assets/00-async-official-concurrent-burgers-07.png)

> **Note**
>
>
> The nice illustrations are from [Ketrina Thompson](https://www.instagram.com/ketrinadrawsalot). 🎨
>

---

In that story, imagine that you are the computer / program 🤖.

While you are in line, you are just idle 😴, waiting for your turn, not doing anything very "productive". But the line goes fast because the cashier only takes orders (they don't prepare them), so it's all fine.

Then, when it's your turn, you have to do some actual "productive" work, like looking at the menu, deciding what you want, letting your significant other choose, paying, checking that you gave the right bills or card, checking that you were charged the right amount, checking that the order has the right items, etc.

At that point, even though you still don't have the burgers, your work with the cashier is "paused" ⏸, because you have to wait a while 🕙 for your burgers to be ready.

But, when you leave the counter and sit at the table with your number in hand, you can switch your focus 🔀 to your significant other and "work" ⏯ on that 🤓. You can do something very "productive", like flirting with your significant other 😍.

Later, the cashier 💁 puts the number on the display and says "burgers are ready", and when the number shown becomes your number, you don't immediately jump up like crazy. Because you know no one will steal your burgers, as you have your number and the others have theirs.

So you wait for your significant other to finish the story (finish the current work ⏯ / task in progress 🤓), smile gently and say that you are going to get the burgers ⏸.

Then you go to the counter 🔀, back to the initial task which is now finished ⏯, pick up the burgers, say thank you and take them to the table. That finishes that step/task of interacting with the counter ⏹. This in turn creates a new task, "eat the burgers" 🔀 ⏯, while the previous "get the burgers" task has ended ⏹.

### Parallel burgers { #parallel-burgers }

Now let's imagine that instead of "concurrent burgers", they are "parallel burgers".

You go with your significant other to eat parallel fast food.

You stand in line, and several cashiers who are also cooks (say 8) take orders from the people in front.

Everyone before you waits at the counter until their burgers are ready before leaving, because the 8 cashiers each prepare the burgers right away before taking the next order.

![Parallel burgers ①: several cashiers who are also cooks](assets/00-async-official-parallel-burgers-01.png)

Then, finally it's your turn, and you order two very fancy burgers for your significant other and for you.

You pay 💸.

![Parallel burgers ②: ordering from the cashier](assets/00-async-official-parallel-burgers-02.png)

The cashier goes to the kitchen.

You stand at the counter 🕙 waiting, so that no one gets in front of you and takes your burgers, because there are no turn numbers.

![Parallel burgers ③: the cashier goes to the kitchen and you wait in place](assets/00-async-official-parallel-burgers-03.png)

While you and your significant other are busy making sure no one gets in front of you and takes your burgers when they arrive, you can't pay attention to your significant other. 😞

This is "synchronous" work, you are forced to be "synchronized" with the cashier/cook 👨‍🍳. You have to 🕙 wait and be there at the exact moment the cashier/cook 👨‍🍳 finishes the burgers and hands them to you, otherwise someone else might take them.

![Parallel burgers ④: the cook prepares the food while you wait in sync](assets/00-async-official-parallel-burgers-04.png)

After a long wait 🕙, the cashier/cook 👨‍🍳 finally comes back to the counter with the burgers.

![Parallel burgers ⑤: the cashier brings the burgers back to the counter](assets/00-async-official-parallel-burgers-05.png)

You take the burgers and go to the table with your significant other.

You just eat them, and that's it. ⏹

![Parallel burgers ⑥: sitting down to eat the burgers after waiting](assets/00-async-official-parallel-burgers-06.png)

There's not much talking or flirting, because most of the time 🕙 was spent waiting at the counter. 😞

> **Note**
>
>
> The nice illustrations are from [Ketrina Thompson](https://www.instagram.com/ketrinadrawsalot). 🎨
>

---

In this parallel burgers scenario, you are a computer program 🤖 and there are two processors (you and your significant other), both waiting 🕙, putting their attention ⏯ into "waiting at the counter" 🕙 for a long time.

This fast food place has 8 processors (cashiers/cooks). While the concurrent burgers place might have only 2 (one cashier and one cook).

But the final experience still isn't the best. 😞

---

This is the parallel version of the burger story. 🍔

For a more "real life" example, imagine a bank.

Until recently, most banks had several tellers 👨‍💼👨‍💼👨‍💼👨‍💼 and one long line of people waiting 🕙🕙🕙🕙🕙🕙🕙🕙.

All the tellers did all the work in front of each customer one after another 👨‍💼⏯.

You had to stand in line 🕙 for a long time, otherwise you would lose your turn.

You wouldn't want to take your significant other 😍 with you to do bank errands 🏦.

### Burger conclusion { #burger-conclusion }

In the "eating burgers with your significant other" scenario, because there's a lot of waiting 🕙, it makes more sense to use a concurrent system ⏸🔀⏯.

Most web applications are like that.

Your server is waiting 🕙 for many, many users to send requests over their not-so-good networks.

Then it waits 🕙 again for the responses to come back.

This "waiting" 🕙 is measured in microseconds, but overall, it still adds up to a lot of waiting.

That's why using asynchronous ⏸🔀⏯ for web APIs makes a lot of sense.

This asynchronous mechanism is exactly why NodeJS became popular (even though NodeJS is not parallel), and it's also an advantage of Go as a programming language.

This is the same performance level as **FastAPI**.

You can have parallelism and asynchronicity at the same time, and you can get higher performance than most tested NodeJS frameworks, and on par with Go, which is a compiled language closer to C ([all thanks to Starlette](https://www.techempower.com/benchmarks/#section=data-r17&hw=ph&test=query&l=zijmkf-1)).

### Is concurrency better than parallelism? { #is-concurrency-better-than-parallelism }

No! That's not the point of the story.

Concurrency is different from parallelism. It just works better in specific scenarios where there's a lot of waiting. So in web application development it's usually much better than parallelism, but that doesn't mean it's everything.

So, to balance this out, imagine the following short story:

> You have to clean a big and dirty house.

*Yes, that's the whole story.*

---

Nowhere is there any waiting 🕙 involved, just a lot of work to do in many places in the house.

You could take turns like in the burger example, first the living room, then the kitchen, but because you don't need to wait 🕙 for anything, it's just cleaning, cleaning and cleaning, taking turns won't change anything.

Whether you take turns (concurrency) or not, it will take the same time to finish and you will do the same amount of work.

But in this case, if you could bring the 8 former cashiers/cooks, now cleaners, to clean together, each of them (plus you) could take an area of the house to clean, and with the extra help you could finish all the work faster in parallel.

In this scenario, each cleaner (including you) would be a processor, doing part of the work.

As most of the execution time is taken by the actual work (instead of waiting), and the work in a computer is done by the <abbr title="Central Processing Unit">CPU</abbr>, they call these problems "CPU bound".

---

Common examples of CPU bound operations are those that need complex math processing.

For example:

* **audio** or **image** processing;
* **computer vision**: an image is made of millions of pixels, each pixel with 3 color values, and processing usually requires doing calculations on those pixels at the same time;
* **machine learning**: it usually requires a lot of "matrix" and "vector" multiplications. Imagine a huge spreadsheet with numbers, and multiplying all the numbers at the same time;
* **deep learning**: this is a subfield of machine learning, and the same applies. Only now it's not a single spreadsheet of numbers that needs to be multiplied, but a whole batch of such spreadsheets, and in many cases you need a special processor to build and/or use these models.

### Concurrency + parallelism: Web + Machine Learning { #concurrency-parallelism-web-machine-learning }

With **FastAPI** you can take advantage of the concurrency mechanisms common in web development (the main attraction of NodeJS).

And you can also take advantage of parallelism and multiprocessing (running multiple processes in parallel) for **CPU bound** work like that in machine learning systems.

This, plus the simple fact that Python is the main language for **data science**, machine learning (especially deep learning), makes **FastAPI** a great match for data science / machine learning web APIs and applications (and many other applications).

To learn how to achieve this parallelism in production, see [Deployment](https://fastapi.tiangolo.com/tutorial/deployment/index/).

## `async` and `await` { #async-and-await }

Modern versions of Python have a very intuitive way to define asynchronous code. It makes it look like normal "sequential" code and "waits" for you at the right moments.

When there's an operation that needs to wait to give its result, and that supports this new Python feature, you can write code like:

```Python
burgers = await get_burgers(2)
```

The key here is `await`. It tells Python that it has to wait ⏸ for `get_burgers(2)` to finish its work 🕙 and then store the result in `burgers`. With that, Python will know that at that point it can go and do other things 🔀 ⏯ (like receiving another request).

For `await` to work, it has to be inside a function that supports this asynchronous mechanism. To do that, you just declare it with `async def`:

```Python hl_lines="1"
async def get_burgers(number: int):
    # Do some asynchronous operation to create the burgers
    return burgers
```

...instead of `def`:

```Python hl_lines="2"
# This is not asynchronous
def get_sequential_burgers(number: int):
    # Do some sequential operation to create the burgers
    return burgers
```

With `async def`, Python knows that in that function it will encounter `await`, and that it can "pause" ⏸ the execution of that function until it does other things 🔀 and comes back.

When you want to call an `async def` function, you have to "await" it. So, this won't work:

```Python
# This won't work, because get_burgers was defined with async def
burgers = get_burgers(2)
```

---

So, if the library you use tells you that you can call it with `await`, you need to create your *path operation functions* with `async def`, like:

```Python hl_lines="2-3"
@app.get("/burgers")
async def read_burgers():
    burgers = await get_burgers(2)
    return burgers
```

### More technical details { #more-technical-details }

You might have noticed that `await` can only be used inside functions defined with `async def`.

But at the same time, functions defined with `async def` have to be "awaited". So, functions with `async def` can also only be called inside functions defined with `async def`.

So, for this chicken-or-egg problem, how do you call the first `async` function?

If you are using **FastAPI**, you don't have to worry about this, because the "first" function will be your *path operation function*, and FastAPI will know how to do the right thing.

But if you want to use `async` / `await` without FastAPI, you can do it.

### Write your own asynchronous code { #write-your-own-async-code }

Starlette (and **FastAPI**) is based on [AnyIO](https://anyio.readthedocs.io/en/stable/), which makes it compatible with both Python's standard library [asyncio](https://docs.python.org/3/library/asyncio-task.html) and [Trio](https://trio.readthedocs.io/en/stable/).

In particular, you can use [AnyIO](https://anyio.readthedocs.io/en/stable/) directly to handle advanced concurrency use cases that require more advanced patterns in your own code.

Even if you are not using FastAPI, you can use [AnyIO](https://anyio.readthedocs.io/en/stable/) to write your own asynchronous programs with high compatibility and get some benefits (e.g. structured concurrency).

I created a new library based on AnyIO, as a lightweight wrapper layer to optimize type annotations, while providing better **autocomplete**, **inline error hints**, etc. The library also comes with a friendly getting started guide and tutorial to help you **understand** and write **your own asynchronous code**: [Asyncer](https://asyncer.tiangolo.com/). If you need to **combine asynchronous code with regular** (blocking/synchronous) code, this library will be especially useful.

### Other forms of asynchronous code { #other-forms-of-asynchronous-code }

This style using `async` and `await` is relatively new in the language.

But it makes handling asynchronous code much easier.

The same syntax (or almost the same) was recently included in modern versions of JavaScript (in the browser and NodeJS).

But before that, handling asynchronous code was very complex and difficult.

In previous versions of Python, you could use threads or [Gevent](https://www.gevent.org/). But the code was much more complex to understand, debug and think about.

In previous versions of NodeJS / browser JavaScript, you would use "callbacks", which could also lead to "callback hell".

## Coroutines { #coroutines }

**Coroutine** is just a very fancy name for what an `async def` function returns. Python knows that it's something like a function, that it can start and will end at some point, and that it might pause ⏸ internally whenever there's an `await` inside.

Most of the functionality of asynchronous code using `async` and `await` is summarized as "coroutines". It can be compared to Go's main key feature, "Goroutines".

## Conclusion { #conclusion }

Let's review what was said above:

> Modern versions of Python support **asynchronous code** using **coroutines** created with `async` and `await` syntax.

Now it should be clear what that means. ✨

All this is what makes FastAPI (through Starlette) so powerful, and why it has such impressive performance.

## Very technical details { #very-technical-details }

> **Warning**
>
>
> You can skip this.
>
> These are technical details about how FastAPI works internally.
>
> If you have a fair amount of technical knowledge (coroutines, threads, blocking, etc.) and you are curious about how FastAPI handles `async def` vs regular `def`, keep reading.
>

### Path operation functions { #path-operation-functions }

When you declare a *path operation function* with `def` instead of `async def`, it is run in an external thread pool and awaited, instead of being called directly (as it would block the server).

If you have used another asynchronous framework that doesn't work in the way described above, and you are used to defining plain compute-only *path operation functions* with plain `def` for a tiny performance gain (about 100 nanoseconds), note that in FastAPI, the effect will be exactly the opposite. In these cases, it's better to use `async def`, unless your *path operation function* uses code that performs blocking <abbr title="Input/Output: disk reading and writing, network communication.">I/O</abbr>.

In either case, **FastAPI** will most likely [still be faster](https://fastapi.tiangolo.com/tutorial/index/#performance) (or at least comparable to your previous framework).

### Dependencies { #dependencies }

The same applies to [dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/index/). If a dependency is a standard `def` function instead of `async def`, it will be run in the external thread pool.

### Sub-dependencies { #sub-dependencies }

You can have multiple dependencies and [sub-dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/sub-dependencies/) that depend on each other (as function parameters), and some of them might be declared with `async def` and others with `def`. They will still work, and the ones declared with `def` will be called in an external thread (from the thread pool) instead of being "awaited".

### Other utility functions { #other-utility-functions }

You can directly call any other utility function created with `def` or `async def`, and FastAPI won't affect how you call them.

This is the opposite of the logic FastAPI uses to call *path operation functions* and dependencies for you.

If your utility function is declared with `def`, it will be called directly (where it's written in the code), not in a thread pool; if the function is declared with `async def`, you should use `await` when calling it in your code to wait for its result.

---

Again, these are very technical details, and they might be useful if you came looking for them.

Otherwise, you should probably just follow the guidelines in <a href="#in-a-hurry">In a hurry?</a>.

## Summary

In one sentence: **async solves "waiting", not "computing"**.

- Need to await another library → `async def`, yielding the event loop while waiting.
- Only synchronous blocking calls → plain `def`, running in the thread pool.
- Mixing a synchronous library inside async → wrap it with `run_in_threadpool`.
- Several asynchronous calls waiting at the same time → `gather`, with total time set by the slowest one.
