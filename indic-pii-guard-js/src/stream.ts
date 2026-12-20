/** Unmask streamed replies, where a placeholder can arrive split across chunks. */

import { PIIGuard, Vault } from "./guard.js";

const PARTIAL = /^<\s*(?:[A-Z_]+\d*\s*)?$/;
const MAX_PLACEHOLDER = 48;

/**
 * Restore PII in a token stream without ever emitting half a placeholder.
 *
 *   const u = new StreamUnmasker(vault);
 *   for await (const chunk of stream) process.stdout.write(u.feed(chunk));
 *   process.stdout.write(u.flush());
 */
export class StreamUnmasker {
  private buf = "";
  constructor(readonly vault: Vault) {}

  feed(chunk: string): string {
    this.buf += chunk;
    const i = this.buf.lastIndexOf("<");
    const tail = i === -1 ? "" : this.buf.slice(i);
    let ready: string;
    if (tail && !tail.includes(">") && tail.length <= MAX_PLACEHOLDER && PARTIAL.test(tail)) {
      ready = this.buf.slice(0, i);
      this.buf = tail;
    } else {
      ready = this.buf;
      this.buf = "";
    }
    return PIIGuard.unmask(ready, this.vault);
  }

  flush(): string {
    const ready = this.buf;
    this.buf = "";
    return PIIGuard.unmask(ready, this.vault);
  }
}
