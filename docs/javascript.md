# JavaScript / TypeScript

```bash
npm install indic-pii-guard
```

Zero dependencies, ESM and CommonJS, full TypeScript types. Detection matches the
Python package exactly: the test suite checks both on 1,200+ samples.

## Mask and unmask

```ts
import { PIIGuard, Vault } from "indic-pii-guard";

const guard = new PIIGuard();
const vault = new Vault();
const { text } = guard.mask("PAN ABCPE1234F, call 9876543210", vault);
// 'PAN <PAN_1>, call <PHONE_1>'

guard.unmask("Saved <PAN_1>", vault); // 'Saved ABCPE1234F'
```

Options: `new PIIGuard({ types: ["AADHAAR", "PAN"] })` and
`new PIIGuard({ mode: "redact" })`.

## With the OpenAI SDK

```ts
import OpenAI from "openai";
import { guardedChat, guardedChatStream } from "indic-pii-guard";

const client = new OpenAI();
const messages = [{ role: "user", content: "My PAN is ABCPE1234F" }];

const { reply, raw } = await guardedChat(client, { model: "<your model>", messages });

for await (const text of guardedChatStream(client, { model: "<your model>", messages })) {
  process.stdout.write(text);
}
```

For any other stream, use `new StreamUnmasker(vault).feed(chunk)`.

!!! note
    The AI layer for names and addresses is Python-only for now. To use it from
    Node, run the Python [proxy server](python/proxy.md) in front of your API calls.
