# 02 组件与状态

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套：`react-lab/02-components-state/`。项目落点：`app/persistence/models.py` 的 `ConversationRecord` / `StoredMessage` 数据形状（本节先用本地假数据，03 节接真接口）。

## 目标

- 把聊天界面拆成组件：会话列表、消息列表、输入框，各自职责单一；
- 用 props 向下传数据、用回调向上报事件，状态只放在需要它的最低公共父组件；
- 用 `useState` 管理选中会话、消息数组、输入框文本，列表渲染带稳定 `key`。

## 必要概念

### 组件 = 函数，界面 = 状态的投影

React 组件就是返回 JSX 的函数；界面不手动改 DOM，而是改状态、由 React 按新状态重渲染。写界面时先问「这块由什么数据决定」，数据放进 state 或 props，JSX 只做映射。聊天页的数据形状直接对齐后端记录，省得 03 节再改：

```ts
interface Conversation { id: string; title: string; created_at: string; updated_at: string }
interface Message { id: string; conversation_id: string; role: "system" | "user" | "assistant" | "tool"; content: string; created_at: string }
```

`role` 的四个取值与后端 `MessageRole` 一致；界面上只展示 `user` / `assistant`，其余先过滤或弱化。

### 状态提升与单向数据流

选中哪个会话同时影响左栏高亮与右栏消息，所以 `selectedId` 放在父组件 `App`，左栏通过 props 收到 `selectedId` 与 `onSelect` 回调。子组件不持有副本、不直接改父状态——要改就调用回调，这就是单向数据流。输入框文本只影响输入框自己，就近放在输入组件里；但发送时要把文本交给父组件，所以通过 `onSend(text)` 回调上报。

### 不可变更新与 key

数组/对象状态必须生成新引用再 `setState`（`setMessages(prev => [...prev, msg])`），原地 `push` 不会触发渲染。列表每项给稳定 `key`（用后端 `id`，不要用数组下标——删会话、插消息时下标会错位，React 会把 DOM 状态安到错误的行上）。更新依赖旧值时用函数式写法 `prev => ...`，避免闭包里拿到过期状态。

### 受控输入

`<input value={text} onChange={e => setText(e.target.value)} />` 让 React 成为输入框内容的唯一来源，发送后清空、超长禁用按钮都只是改状态。后端 `AgentRequest.text` 限制 1–500 字（`app/main.py`），前端按同一规则禁用发送并显示字数，先拦一道、少一次 422。

## 动手任务

用本地假数据把聊天页骨架搭出来（数据形状与后端一致，03 节只换数据来源）：

1. 拆组件：`ConversationList`（props：会话数组、选中 id、选中/新建回调）、`MessageList`（props：消息数组）、`Composer`（props：`onSend`、是否禁用），`App` 组装并持有状态。
2. 假数据：两条会话、每条几条 `user`/`assistant` 消息，字段与上面接口一致；切换会话时右栏消息随之切换（按 `conversation_id` 过滤）。
3. 发送：输入框回车或点按钮，把文本作为 `user` 消息追加到当前会话并清空输入；空文本或超过 500 字时按钮禁用并提示。
4. 新建会话：点「新建」在左栏顶部插入一条会话并自动选中，右栏为空、显示占位提示。
5. 自检：快速连发三条消息不丢、不重；切换会话再切回来，消息还在（状态在父组件，未被卸载清掉）。

## 代码示例

节选自配套 `App.tsx`：父组件持有状态，子组件只收 props 与回调。

```tsx
import { useState } from "react";

interface Conversation { id: string; title: string; created_at: string; updated_at: string }
interface Message {
  id: string; conversation_id: string;
  role: "system" | "user" | "assistant" | "tool";
  content: string; created_at: string;
}

function ConversationList(props: {
  items: Conversation[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  onCreate: () => void;
}) {
  return (
    <aside>
      <button onClick={props.onCreate}>新建会话</button>
      <ul>
        {props.items.map((c) => (
          <li key={c.id}>
            <button
              aria-current={c.id === props.selectedId}
              onClick={() => props.onSelect(c.id)}
            >
              {c.title}
            </button>
          </li>
        ))}
      </ul>
    </aside>
  );
}

function Composer(props: { onSend: (text: string) => void }) {
  const [text, setText] = useState("");
  const trimmed = text.trim();
  const valid = trimmed.length >= 1 && trimmed.length <= 500;
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (!valid) return;
        props.onSend(trimmed);
        setText("");
      }}
    >
      <input value={text} onChange={(e) => setText(e.target.value)} placeholder="输入消息…" />
      <button disabled={!valid}>发送</button>
      <span>{trimmed.length}/500</span>
    </form>
  );
}
```

## 官方文档

- React 中文：[描述 UI](https://zh-hans.react.dev/learn/describing-the-ui)、[添加交互](https://zh-hans.react.dev/learn/adding-interactivity)、[管理状态](https://zh-hans.react.dev/learn/managing-state)、[渲染列表](https://zh-hans.react.dev/learn/rendering-lists)
- React 参考：[useState](https://zh-hans.react.dev/reference/react/useState)
- TypeScript：[对象类型](https://www.typescriptlang.org/docs/handbook/2/objects.html)

## 验收标准

- [ ] 界面拆成至少三个组件，props 类型完整，`npm run build` 无类型错误；
- [ ] 切换/新建会话、发送消息都只通过改状态实现，代码里没有直接操作 DOM；
- [ ] 列表 `key` 用数据 `id`；数组更新用新引用与函数式 `setState`；
- [ ] 输入为空或超 500 字不能发送，规则与后端 `AgentRequest.text` 一致。

## 常见坑

- **原地改数组**：`messages.push(...)` 后 `setMessages(messages)` 引用没变，界面不更新——永远生成新数组。
- **用下标当 key**：删掉第一条会话后，后面的行会串状态；用后端 `id`。
- **状态放太高或复制一份**：子组件把 props 存进自己 state 再改，两处数据立刻不一致；能派生的不存（如选中会话的消息用过滤算，不另存一份）。
- **闭包过期**：在回调里用旧的 `messages` 拼新数组，连发会丢消息；用 `prev => [...prev, msg]`。
- **表单默认提交刷新页面**：`onSubmit` 里忘了 `e.preventDefault()`。
