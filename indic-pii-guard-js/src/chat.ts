/**
 * Helpers for the official `openai` npm package (or anything with the same
 * `chat.completions.create` shape). No dependency on it: it is duck-typed.
 */

import { PIIGuard, Vault } from "./guard.js";
import { StreamUnmasker } from "./stream.js";

type Message = { role: string; content?: unknown; [key: string]: unknown };

interface ChatClient {
  chat: { completions: { create: (body: any) => any } };
}

function maskMessages(guard: PIIGuard, messages: Message[], vault: Vault): Message[] {
  return messages.map((msg) => {
    if (typeof msg.content === "string") return { ...msg, content: guard.mask(msg.content, vault).text };
    if (Array.isArray(msg.content)) {
      const parts = msg.content.map((p: any) =>
        p && p.type === "text" && typeof p.text === "string" ? { ...p, text: guard.mask(p.text, vault).text } : p,
      );
      return { ...msg, content: parts };
    }
    return msg;
  });
}

export interface GuardedChatOptions {
  guard?: PIIGuard;
  vault?: Vault;
}

/**
 * Mask every message, call the model, unmask the reply.
 * Returns the unmasked reply text, the vault, and the raw response
 * (which still holds placeholders, so it is safe to log).
 */
export async function guardedChat(
  client: ChatClient,
  body: { messages: Message[]; [key: string]: unknown },
  options: GuardedChatOptions = {},
): Promise<{ reply: string; vault: Vault; raw: any }> {
  const guard = options.guard ?? new PIIGuard();
  const vault = options.vault ?? new Vault();
  const raw = await client.chat.completions.create({ ...body, messages: maskMessages(guard, body.messages, vault) });
  const reply = raw?.choices?.[0]?.message?.content ?? "";
  return { reply: PIIGuard.unmask(reply, vault), vault, raw };
}

/** Streaming version: yields reply text with PII restored. */
export async function* guardedChatStream(
  client: ChatClient,
  body: { messages: Message[]; [key: string]: unknown },
  options: GuardedChatOptions = {},
): AsyncGenerator<string> {
  const guard = options.guard ?? new PIIGuard();
  const vault = options.vault ?? new Vault();
  const stream = await client.chat.completions.create({
    ...body,
    stream: true,
    messages: maskMessages(guard, body.messages, vault),
  });
  const unmasker = new StreamUnmasker(vault);
  for await (const event of stream as AsyncIterable<any>) {
    const text = event?.choices?.[0]?.delta?.content;
    if (typeof text === "string" && text) {
      const out = unmasker.feed(text);
      if (out) yield out;
    }
  }
  const tail = unmasker.flush();
  if (tail) yield tail;
}
