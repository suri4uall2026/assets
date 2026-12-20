/** Reversible masking: swap PII for placeholders, then restore it later. */

import { detect, type Entity } from "./rules.js";

const PLACEHOLDER_RE = /<\s*([A-Z_]+)_(\d+)\s*>/g;
const NUMERIC_TYPES = new Set(["AADHAAR", "CARD", "PHONE", "BANK_ACCOUNT", "PIN_CODE"]);

function normalize(type: string, value: string): string {
  if (type === "PHONE") return value.replace(/\D/g, "").slice(-10);
  if (NUMERIC_TYPES.has(type)) return value.replace(/\D/g, "");
  if (type === "EMAIL" || type === "UPI_ID") return value.toLowerCase();
  return value.toUpperCase().replace(/[\s-]/g, "");
}

/**
 * Placeholder <-> original value store. Reuse one Vault across a
 * conversation so the same value always maps to the same placeholder.
 * Keep it in memory only: it holds the raw PII.
 */
export class Vault {
  private byKey = new Map<string, string>();
  private originals = new Map<string, string>();
  private counters = new Map<string, number>();

  placeholderFor(type: string, value: string): string {
    const key = `${type}\u0000${normalize(type, value)}`;
    let ph = this.byKey.get(key);
    if (!ph) {
      const n = (this.counters.get(type) ?? 0) + 1;
      this.counters.set(type, n);
      ph = `<${type}_${n}>`;
      this.byKey.set(key, ph);
      this.originals.set(ph, value);
    }
    return ph;
  }

  original(placeholder: string): string | undefined {
    return this.originals.get(placeholder);
  }

  get mapping(): Record<string, string> {
    return Object.fromEntries(this.originals);
  }

  get size(): number {
    return this.originals.size;
  }
}

export interface MaskResult {
  text: string;
  entities: Entity[];
  vault: Vault;
}

export interface PIIGuardOptions {
  /** Entity types to detect (default: all). */
  types?: readonly string[];
  /** "placeholder" (reversible, default) or "redact". */
  mode?: "placeholder" | "redact";
}

export class PIIGuard {
  readonly types?: readonly string[];
  readonly mode: "placeholder" | "redact";

  constructor(options: PIIGuardOptions = {}) {
    this.types = options.types;
    this.mode = options.mode ?? "placeholder";
    if (this.mode !== "placeholder" && this.mode !== "redact") {
      throw new Error("mode must be 'placeholder' or 'redact'");
    }
    if (this.types) detect("", this.types); // validate names early
  }

  detect(text: string): Entity[] {
    return detect(text, this.types);
  }

  mask(text: string, vault: Vault = new Vault()): MaskResult {
    const entities = this.detect(text);
    let out = "";
    let pos = 0;
    for (const e of entities) {
      out += text.slice(pos, e.start);
      out += this.mode === "redact" ? `[${e.type}]` : vault.placeholderFor(e.type, e.text);
      pos = e.end;
    }
    out += text.slice(pos);
    return { text: out, entities, vault };
  }

  /** Put original values back. Tolerates `< PAN_1 >` style spacing. */
  static unmask(text: string, vault: Vault): string {
    return text.replace(PLACEHOLDER_RE, (whole, type: string, n: string) => vault.original(`<${type}_${n}>`) ?? whole);
  }

  unmask(text: string, vault: Vault): string {
    return PIIGuard.unmask(text, vault);
  }
}
