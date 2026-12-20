/**
 * Rule-based detectors: regex candidates confirmed by checksums or context.
 * Ported from the Python package (indic_pii_guard/rules.py); keep in sync.
 * Python's \w is Unicode-aware, so W below mirrors it with Unicode classes.
 */

import * as v from "./validators.js";

export interface Entity {
  type: string;
  start: number;
  end: number;
  text: string;
  source: "rules";
}

interface Rule {
  type: string;
  pattern: RegExp;
  priority: number;
  validate?: (value: string) => boolean;
  context?: RegExp;
  contextWindow?: number;
  strongContext?: RegExp;
}

const W = "[\\p{L}\\p{N}_]"; // word character, as Python's \w
const NB = `(?<!${W})`;
const NA = `(?!${W})`;
const DB = `(?<![A-Za-z0-9_+])(?<!\\d\\d[ .\\-\\n])`;
const DA = `(?![A-Za-z0-9_])(?![ .\\-\\n]\\d\\d)`;
const STRONG_PRIORITY = 1000;

const re = (src: string, flags = "") => new RegExp(src, `gu${flags}`);

// \b in JS is ASCII-only; these words are ASCII, so it matches Python here.
const ABHA_CONTEXT = String.raw`\babha\b|health\s*(?:id|account)|आभा|ఆభా`;
const UAN_CONTEXT = String.raw`\buan\b|\bepfo?\b|\bpf\b|provident\s+fund|universal\s+account`;

export const RULES: readonly Rule[] = [
  {
    type: "EMAIL",
    pattern: re(`${NB}[A-Za-z0-9._%+\\-]+@[A-Za-z0-9\\-]+(?:\\.[A-Za-z0-9\\-]+)*\\.[A-Za-z]{2,}${NA}`),
    priority: 100,
  },
  {
    type: "GSTIN",
    pattern: re(`${NB}\\d{2}[A-Z]{5}\\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]${NA}`, "i"),
    priority: 95,
    validate: v.isGstin,
  },
  {
    type: "AADHAAR",
    pattern: re(`${DB}[2-9]\\d{3}(?:[ .\\-]|\\r?\\n)?\\d{4}(?:[ .\\-]|\\r?\\n)?\\d{4}${DA}`),
    priority: 90,
    validate: v.isAadhaar,
  },
  {
    type: "DRIVING_LICENCE",
    pattern: re(`${NB}[A-Z]{2}[ -]?\\d{2}[ -]?\\d{4}[ -]?\\d{7}${NA}`, "i"),
    priority: 87,
    validate: v.isDrivingLicence,
  },
  {
    // The printed card layout is distinctive enough on its own.
    type: "ABHA",
    pattern: re(`${DB}91-\\d{4}-\\d{4}-\\d{4}${DA}`),
    priority: 88,
    validate: v.isAbhaFormatted,
  },
  {
    type: "ABHA",
    pattern: re(`${DB}\\d{2}[ -]?\\d{4}[ -]?\\d{4}[ -]?\\d{4}${DA}`),
    priority: 88,
    validate: v.isAbha,
    context: new RegExp(ABHA_CONTEXT, "iu"),
    strongContext: new RegExp(`(?:${ABHA_CONTEXT})\\s*(?:n[o0]|number|num|नंबर|నంబర్)?[^\\p{L}\\p{N}_]{0,5}$`, "iu"),
  },
  {
    type: "UAN",
    pattern: re(`${DB}\\d{4}[ -]?\\d{4}[ -]?\\d{4}${DA}`),
    priority: 55,
    validate: v.isUan,
    context: new RegExp(UAN_CONTEXT, "iu"),
    strongContext: /(\buan|\bepfo?|\bpf|universal\s+account)\s*(n[o0]|number|num|नंबर|నంబర్)?\.?\s*[:#-]?\s*$/iu,
  },
  {
    type: "CARD",
    pattern: re(`${DB}\\d(?:[ -]?\\d){12,18}${DA}`),
    priority: 85,
    validate: v.isCard,
  },
  {
    type: "PAN",
    pattern: re(`${NB}[A-Z]{3}[ABCFGHJLPT][A-Z] ?\\d{4} ?[A-Z]${NA}`, "i"),
    priority: 80,
    validate: v.isPan,
  },
  {
    type: "IFSC",
    pattern: re(`${NB}[A-Z]{4}0[A-Z0-9]{6}${NA}`),
    priority: 75,
    validate: v.isIfsc,
  },
  {
    type: "UPI_ID",
    pattern: re(`(?<![\\p{L}\\p{N}_.])[A-Za-z0-9][\\p{L}\\p{N}_.\\-]{1,255}@[A-Za-z][A-Za-z0-9]{1,63}(?![\\p{L}\\p{N}_@])(?!\\.${W})`),
    priority: 70,
  },
  {
    type: "PHONE",
    pattern: re(`(?<![A-Za-z0-9_+(])(?:\\(?\\+91\\)?[ -]?|91[ -]|0)?[6-9]\\d{4}[ -]?\\d{5}(?![A-Za-z0-9_])`),
    priority: 60,
    validate: v.isIndianMobile,
  },
  {
    type: "VEHICLE_REG",
    pattern: re(
      `${NB}(?:[A-Z]{2}[ -]?\\d{1,2}[ -]?[A-Z]{1,3}[ -]?\\d{4}|\\d{2}[ -]?BH[ -]?\\d{4}[ -]?[A-Z]{1,2})${NA}`,
      "i",
    ),
    priority: 50,
    validate: v.isVehicleReg,
  },
  { type: "VOTER_ID", pattern: re(`${NB}[A-Z]{3}\\d{7}${NA}`), priority: 45 },
  {
    type: "PASSPORT",
    pattern: re(`${NB}[A-PR-WY][1-9]\\d ?\\d{4}[1-9]${NA}`),
    priority: 40,
    context: /passp[o0]rt/iu,
  },
  {
    type: "BANK_ACCOUNT",
    pattern: re(`${DB}\\d(?: ?\\d){8,17}${DA}`),
    priority: 35,
    context: /(a\s*\/\s*c|\bacc\b|acc(?:oun)?t|acct|bank|खाता|ఖాతా)/iu,
    strongContext:
      /((?<!universal\s)(a\s*\/\s*c|\bacc|acc(?:oun)?t|acct)\.?\s*(n[o0]|number|num)?|(खाता|ఖాతా)\s*(संख्या|नंबर|సంఖ్య|నంబర్)?)\.?\s*[:#-]?\s*$/iu,
  },
  {
    type: "PIN_CODE",
    pattern: re(`(?<![A-Za-z0-9_])[1-9]\\d{2} ?\\d{3}(?![A-Za-z0-9_])`),
    priority: 30,
    // Native-script "PIN code" (Hindi, Telugu, Tamil) counts anywhere in the window.
    context:
      /(pin\s*(?:code)?|pincode|postal\s*code|zip)[^\p{L}\p{N}_]{0,5}$|[A-Za-z]{3,}\s*[-,]\s*$|पिन\s*(?:कोड)?|పిన్\s*(?:కోడ్)?|பின்\s*கோடு|பின்கோடு/iu,
    contextWindow: 30,
  },
];

export const ALL_TYPES: readonly string[] = [...new Set(RULES.map((r) => r.type))];

type Candidate = [priority: number, entity: Entity];

function candidates(text: string, rules: readonly Rule[]): Candidate[] {
  const found: Candidate[] = [];
  for (const rule of rules) {
    for (const m of text.matchAll(rule.pattern)) {
      const value = m[0];
      const start = m.index ?? 0;
      if (rule.validate && !rule.validate(value)) continue;
      const before = text.slice(Math.max(0, start - (rule.contextWindow ?? 40)), start);
      if (rule.context && !rule.context.test(before)) continue;
      const priority = rule.strongContext?.test(before) ? STRONG_PRIORITY : rule.priority;
      found.push([priority, { type: rule.type, start, end: start + value.length, text: value, source: "rules" }]);
    }
  }
  return found;
}

/** Keep the highest-priority (then longest) entity where spans overlap. */
export function resolveOverlaps<T extends { start: number; end: number }>(cands: [number, T][]): T[] {
  const sorted = [...cands].sort(
    (a, b) => b[0] - a[0] || b[1].end - b[1].start - (a[1].end - a[1].start) || a[1].start - b[1].start,
  );
  const kept: T[] = [];
  for (const [, e] of sorted) {
    if (kept.every((k) => e.end <= k.start || e.start >= k.end)) kept.push(e);
  }
  return kept.sort((a, b) => a.start - b.start);
}

/** Find rule-based PII entities in `text`. */
export function detect(text: string, types?: readonly string[]): Entity[] {
  if (types) {
    const unknown = types.filter((t) => !ALL_TYPES.includes(t));
    if (unknown.length) throw new Error(`Unknown entity types: ${unknown.sort().join(", ")}`);
  }
  const rules = types ? RULES.filter((r) => types.includes(r.type)) : RULES;
  return resolveOverlaps(candidates(text, rules));
}
