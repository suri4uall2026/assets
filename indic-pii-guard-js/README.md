# indic-pii-guard (JavaScript / TypeScript)

**Mask Indian personal data before it reaches an LLM, and restore it after.**

[![npm](https://img.shields.io/npm/v/indic-pii-guard)](https://www.npmjs.com/package/indic-pii-guard) [![CI](https://github.com/suri4uall2026/assets/actions/workflows/indic-pii-guard-js.yml/badge.svg)](https://github.com/suri4uall2026/assets/actions/workflows/indic-pii-guard-js.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue) [![Docs](https://img.shields.io/badge/docs-online-indigo)](https://suri4uall2026.github.io/assets/)](https://github.com/suri4uall2026/assets/blob/main/indic-pii-guard-js/LICENSE)

The JS/TS port of [indic-pii-guard](https://github.com/suri4uall2026/assets/tree/main/indic-pii-guard).
It catches Aadhaar, PAN, GSTIN, UPI IDs, Indian phone numbers and more with
checksum-backed rules that run fully offline, then swaps each value for a
placeholder like `<AADHAAR_1>`. The model never sees the real value, and your
app puts it back in the reply.

- Zero dependencies, ESM and CommonJS, full TypeScript types
- Same detection as the Python package: the test suite checks both give
  identical results on 1,390+ samples

```bash
npm install indic-pii-guard
```

## Quick start

```ts
import { PIIGuard } from "indic-pii-guard";

const guard = new PIIGuard();
const { text, vault } = guard.mask("Aadhaar 4914 1777 6311, PAN ABCPE1234F, mobile +91 98765 43210");

text;
// 'Aadhaar <AADHAAR_1>, PAN <PAN_1>, mobile <PHONE_1>'

guard.unmask("Verified <PAN_1>.", vault);
// 'Verified ABCPE1234F.'
```

## With the OpenAI SDK

```ts
import OpenAI from "openai";
import { guardedChat, guardedChatStream } from "indic-pii-guard";

const client = new OpenAI();
const messages = [{ role: "user", content: "My PAN is ABCPE1234F, draft a note to my CA." }];

const { reply, raw } = await guardedChat(client, { model: "<your model>", messages });
// reply: PII restored for your user. raw: still placeholders, safe to log.

for await (const text of guardedChatStream(client, { model: "<your model>", messages })) {
  process.stdout.write(text); // placeholders split across chunks are restored correctly
}
```

Pass `{ vault: new Vault() }` as the third argument to keep placeholders
consistent across a conversation. For any other streaming API, use
`new StreamUnmasker(vault).feed(chunk)` directly.

## What it detects

`AADHAAR` (Verhoeff checksum), `PAN`, `GSTIN` (mod-36 checksum), `CARD` (Luhn),
`PHONE`, `EMAIL`, `UPI_ID`, `IFSC`, `BANK_ACCOUNT` (near "A/c"), `VEHICLE_REG`,
`VOTER_ID`, `PASSPORT` (near "passport"), `PIN_CODE` (after "PIN" or a place name),
`ABHA` (health ID), `UAN` (near "UAN"/"PF"), `DRIVING_LICENCE`.

```ts
new PIIGuard({ types: ["AADHAAR", "PAN"] });   // only some types
new PIIGuard({ mode: "redact" });              // [PAN] instead of reversible placeholders
```

## Notes

- The vault holds the original values in memory. Don't log or persist it.
- Names and addresses (the Python package's optional LLM layer) are not in the
  JS port yet. For those, run the Python proxy (`indic-pii-guard serve`) in
  front of your API calls.
- This reduces what you send to an LLM. It is not legal advice and does not make
  an application DPDP-compliant by itself.

## License

MIT © 2026 Suresh Grandhi
