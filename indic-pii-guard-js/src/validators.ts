/**
 * Checksum and format validators for Indian identifiers.
 * Ported from the Python package (indic_pii_guard/validators.py); keep in sync.
 */

const D = [
  [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
  [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
  [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
  [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
  [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
  [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
  [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
  [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
  [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
  [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
];
const P = [
  [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
  [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
  [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
  [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
  [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
  [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
  [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
  [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
];
const INV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9];

const digits = (v: string): string => v.replace(/\D/g, "");

export function verhoeffValid(num: string): boolean {
  let c = 0;
  const rev = num.split("").reverse();
  rev.forEach((ch, i) => {
    c = D[c][P[i % 8][Number(ch)]];
  });
  return c === 0;
}

export function verhoeffCheckDigit(num: string): string {
  let c = 0;
  const rev = num.split("").reverse();
  rev.forEach((ch, i) => {
    c = D[c][P[(i + 1) % 8][Number(ch)]];
  });
  return String(INV[c]);
}

/** 12 digits, first digit 2-9, Verhoeff checksum valid. */
export function isAadhaar(value: string): boolean {
  const d = digits(value);
  return d.length === 12 && "23456789".includes(d[0]) && verhoeffValid(d);
}

const PAN_RE = /^[A-Z]{3}[ABCFGHJLPT][A-Z][0-9]{4}[A-Z]$/;
export function isPan(value: string): boolean {
  return PAN_RE.test(value.toUpperCase().replace(/ /g, ""));
}

const B36 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
const GSTIN_RE = /^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/;

export function gstinCheckChar(first14: string): string {
  let total = 0;
  first14
    .toUpperCase()
    .split("")
    .forEach((ch, i) => {
      const prod = B36.indexOf(ch) * (i % 2 === 0 ? 1 : 2);
      total += Math.floor(prod / 36) + (prod % 36);
    });
  return B36[(36 - (total % 36)) % 36];
}

export function isGstin(value: string): boolean {
  const v = value.toUpperCase();
  if (!GSTIN_RE.test(v)) return false;
  const state = Number(v.slice(0, 2));
  if (!((state >= 1 && state <= 38) || state === 97 || state === 99)) return false;
  return gstinCheckChar(v.slice(0, 14)) === v[14];
}

export function luhnValid(num: string): boolean {
  let total = 0;
  num
    .split("")
    .reverse()
    .forEach((ch, i) => {
      let n = Number(ch);
      if (i % 2 === 1) {
        n *= 2;
        if (n > 9) n -= 9;
      }
      total += n;
    });
  return total % 10 === 0;
}

export function isCard(value: string): boolean {
  const d = digits(value);
  return d.length >= 13 && d.length <= 19 && "23456".includes(d[0]) && luhnValid(d);
}

const IFSC_RE = /^[A-Z]{4}0[A-Z0-9]{6}$/;
export function isIfsc(value: string): boolean {
  return IFSC_RE.test(value.toUpperCase());
}

export function isIndianMobile(value: string): boolean {
  let d = digits(value);
  if (d.length === 12 && d.startsWith("91")) d = d.slice(2);
  else if (d.length === 11 && d.startsWith("0")) d = d.slice(1);
  return d.length === 10 && "6789".includes(d[0]);
}

export const VEHICLE_STATE_CODES: ReadonlySet<string> = new Set(
  (
    "AN AP AR AS BR CG CH DD DL DN GA GJ HP HR JH JK KA KL LA LD MH ML MN MP " +
    "MZ NL OD OR PB PY RJ SK TN TR TS UK UP WB"
  ).split(" "),
);

export function isVehicleReg(value: string): boolean {
  const v = value.toUpperCase().replace(/[\s-]/g, "");
  if (/^\d{2}BH\d{4}[A-Z]{1,2}$/.test(v)) return true;
  const m = /^([A-Z]{2})(\d{1,2})([A-Z]{1,3})(\d{4})$/.exec(v);
  return !!m && VEHICLE_STATE_CODES.has(m[1]) && m[4] !== "0000";
}

/** ABHA (Ayushman Bharat Health Account) number: 14 digits, no public checksum. */
export function isAbha(value: string): boolean {
  return digits(value).length === 14;
}

/** The hyphenated `91-XXXX-XXXX-XXXX` layout printed on ABHA cards. */
export function isAbhaFormatted(value: string): boolean {
  return /^91-\d{4}-\d{4}-\d{4}$/.test(value);
}

/** EPFO Universal Account Number: 12 digits (no public checksum). */
export function isUan(value: string): boolean {
  return digits(value).length === 12;
}

/** State code + 2-digit RTO + issue year (1950 to this year) + 7-digit serial. */
export function isDrivingLicence(value: string): boolean {
  const v = value.toUpperCase().replace(/[\s-]/g, "");
  const m = /^([A-Z]{2})(\d{2})(\d{4})(\d{7})$/.exec(v);
  if (!m || !VEHICLE_STATE_CODES.has(m[1])) return false;
  const year = Number(m[3]);
  return year >= 1950 && year <= new Date().getFullYear() && m[4] !== "0000000";
}
