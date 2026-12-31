# 02 Components and State

Index: [Learning index](../../README.en.md) (check items off in the workbench / mind map). Companion: `react-lab/02-components-state/`. Project anchors: the `ConversationRecord` / `StoredMessage` data shapes in `app/persistence/models.py` (this lesson uses local fake data first; lesson 03 connects to the real API).

## Goals

- Split the chat UI into components: conversation list, message list, and input box, each with a single responsibility;
- Pass data down via props and report events up via callbacks, keeping state only in the lowest common parent that needs it;
- Use `useState` to manage the selected conversation, the message array, and the input text, with stable `key`s for list rendering.

## Essential concepts

### Components = functions, UI = a projection of state

A React component is just a function returning JSX; the UI never manipulates the DOM directly — you change state and React re-renders from the new state. When writing UI, first ask "what data determines this part"; put that data in state or props and let the JSX merely map it. The chat page's data shapes align directly with the backend records, saving a rewrite in lesson 03:

```ts
interface Conversation { id: string; title: string; created_at: string; updated_at: string }
interface Message { id: string; conversation_id: string; role: "system" | "user" | "assistant" | "tool"; content: string; created_at: string }
```

The four `role` values match the backend `MessageRole`; the UI shows only `user` / `assistant` and filters out or de-emphasizes the rest for now.

### Lifting state up and one-way data flow

Which conversation is selected affects both the left column's highlight and the right column's messages, so `selectedId` lives in the parent `App`, and the left column receives `selectedId` and an `onSelect` callback via props. Child components hold no copies and never mutate parent state directly — to change it, they call the callback. That is one-way data flow. The input text affects only the input box itself, so it lives close by in the input component; but on send the text must reach the parent, so it is reported up via the `onSend(text)` callback.

### Immutable updates and keys

Array/object state must get a new reference before `setState` (`setMessages(prev => [...prev, msg])`); an in-place `push` will not trigger a render. Give each list item a stable `key` (use the backend `id`, not the array index — when conversations are deleted or messages inserted, indexes shift and React attaches DOM state to the wrong row). When an update depends on the old value, use the functional form `prev => ...` to avoid capturing stale state in a closure.

### Controlled inputs

`<input value={text} onChange={e => setText(e.target.value)} />` makes React the single source of truth for the input's content; clearing after send or disabling the button when too long is just a state change. The backend's `AgentRequest.text` is limited to 1–500 characters (`app/main.py`); the frontend applies the same rule to disable sending and show a character count, catching it early and saving a 422.

## Hands-on task

Build the chat page skeleton with local fake data (shapes matching the backend; lesson 03 only swaps the data source):

1. Split components: `ConversationList` (props: conversation array, selected id, select/create callbacks), `MessageList` (props: message array), `Composer` (props: `onSend`, whether disabled); `App` assembles them and holds the state.
2. Fake data: two conversations, each with a few `user`/`assistant` messages, fields matching the interfaces above; switching conversations switches the right column's messages (filtered by `conversation_id`).
3. Sending: pressing Enter in the input or clicking the button appends the text as a `user` message to the current conversation and clears the input; empty text or over 500 characters disables the button with a hint.
4. New conversation: clicking "New" inserts a conversation at the top of the left column and auto-selects it; the right column is empty with a placeholder hint.
5. Self-check: sending three messages in quick succession loses and duplicates none; switching away and back keeps the messages (state lives in the parent and is not cleared by unmounting).

## Code examples

Excerpted from the companion `App.tsx`: the parent holds state; children only receive props and callbacks.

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
      <button onClick={props.onCreate}>New conversation</button>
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
      <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Type a message…" />
      <button disabled={!valid}>Send</button>
      <span>{trimmed.length}/500</span>
    </form>
  );
}
```

## Official docs

- React (Chinese): [Describing the UI](https://zh-hans.react.dev/learn/describing-the-ui), [Adding Interactivity](https://zh-hans.react.dev/learn/adding-interactivity), [Managing State](https://zh-hans.react.dev/learn/managing-state), [Rendering Lists](https://zh-hans.react.dev/learn/rendering-lists)
- React reference: [useState](https://zh-hans.react.dev/reference/react/useState)
- TypeScript: [Object Types](https://www.typescriptlang.org/docs/handbook/2/objects.html)

## Acceptance criteria

- [ ] The UI is split into at least three components with complete prop types, and `npm run build` has no type errors;
- [ ] Switching/creating conversations and sending messages are done purely by changing state, with no direct DOM manipulation in the code;
- [ ] List `key`s use the data `id`; array updates use new references and functional `setState`;
- [ ] Empty input or over 500 characters cannot be sent, matching the backend `AgentRequest.text` rule.

## Common pitfalls

- **Mutating arrays in place**: after `messages.push(...)`, `setMessages(messages)` keeps the same reference and the UI does not update — always create a new array.
- **Using the index as key**: after deleting the first conversation, later rows inherit the wrong state; use the backend `id`.
- **State placed too high or copied**: a child storing props into its own state and then mutating it makes the two copies diverge immediately; do not store what can be derived (e.g. compute the selected conversation's messages by filtering instead of storing another copy).
- **Stale closures**: building a new array from an old `messages` inside a callback loses messages when sending rapidly; use `prev => [...prev, msg]`.
- **Form default submission reloads the page**: forgetting `e.preventDefault()` in `onSubmit`.
