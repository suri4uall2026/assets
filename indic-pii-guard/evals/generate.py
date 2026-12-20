"""Build a synthetic, labelled eval set (English, Hinglish, Hindi and Telugu, with hard negatives).

    python evals/generate.py            # writes evals/dataset.jsonl
    python evals/generate.py --n 2000 --seed 1

All identifiers are randomly generated. No real personal data.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from indic_pii_guard import synthetic as s

# {TYPE} slots are filled with a generated value and labelled.
# {NEG_*} slots are filled with look-alikes that must NOT be detected.
TEMPLATES = [
    "My Aadhaar number is {AADHAAR} and PAN is {PAN}.",
    "Mera aadhaar {AADHAAR} hai, please KYC update kar do.",
    "Call me on {PHONE} after 6pm.",
    "Bhai mera number {PHONE} hai, wahan whatsapp karo.",
    "Send the refund to {UPI_ID} please.",
    "UPI {UPI_ID} pe paise bhej do.",
    "Invoice for GSTIN {GSTIN}, contact {EMAIL}.",
    "Our GST no. is {GSTIN}.",
    "Card ending issue: full number {CARD}, please block it.",
    "Bank details: A/c no {BANK_ACCOUNT}, IFSC {IFSC}.",
    "Account number {BANK_ACCOUNT} hai aur IFSC code {IFSC}.",
    "Vehicle {VEHICLE_REG} was parked outside.",
    "Gaadi number {VEHICLE_REG} ka challan aaya.",
    "Voter ID {VOTER_ID} attached for address proof.",
    "Passport No: {PASSPORT}, expiring next year.",
    "Flat 302, Madhapur, Hyderabad - {PIN_CODE}.",
    "Pincode {PIN_CODE} me delivery hoti hai kya?",
    "Email {EMAIL} or ring {PHONE}.",
    "Order {NEG_ORDER} is delayed, ticket {NEG_TICKET}.",
    "Tracking id {NEG_ORDER} not updating since 2 days.",
    "Invoice {NEG_INVOICE} amount Rs 4,500 for 12 items.",
    "Reference {NEG_TICKET} raised by support.",
    "Version 2.14.0 released on 12-03-2025 with 300 fixes.",
    "PAN {PAN}, Aadhaar {AADHAAR}, mobile {PHONE}, UPI {UPI_ID}.",
    "ABHA number: {ABHA}, please link it to the hospital record.",
    "Mera ABHA {ABHA} hai, report upload kar do.",
    "UAN {UAN} for PF withdrawal is not activated.",
    "PF UAN number {UAN} KYC pending hai.",
    "DL no {DRIVING_LICENCE} expired last month.",
    "Driving licence {DRIVING_LICENCE} renewal ke liye apply kiya.",
    # Hindi (Devanagari)
    "मेरा आधार नंबर {AADHAAR} है।",
    "मेरा मोबाइल नंबर {PHONE} है, शाम को कॉल करें।",
    "पैन कार्ड {PAN} और पिन कोड {PIN_CODE} है।",
    "UPI {UPI_ID} पर पैसे भेज दो।",
    "मेरा खाता नंबर {BANK_ACCOUNT} है, IFSC {IFSC}।",
    "आभा नंबर {ABHA} अस्पताल में जमा करें।",
    "ऑर्डर {NEG_ORDER} अभी तक नहीं आया।",
    # Telugu
    "నా ఆధార్ నంబర్ {AADHAAR}.",
    "నా ఫోన్ నంబర్ {PHONE}, సాయంత్రం కాల్ చేయండి.",
    "పాన్ {PAN}, పిన్ కోడ్ {PIN_CODE}.",
    "నా బ్యాంక్ ఖాతా నంబర్ {BANK_ACCOUNT}, IFSC {IFSC}.",
    "UPI {UPI_ID} కి డబ్బులు పంపండి.",
    "ఆర్డర్ {NEG_ORDER} ఇంకా రాలేదు.",
]

GEN = {
    "AADHAAR": lambda r: s.aadhaar(r, sep=r.choice([" ", "", "-"])),
    "PAN": s.pan,
    "GSTIN": s.gstin,
    "PHONE": s.phone,
    "UPI_ID": s.upi,
    "EMAIL": s.email,
    "CARD": s.card,
    "BANK_ACCOUNT": s.bank_account,
    "IFSC": s.ifsc,
    "VEHICLE_REG": s.vehicle,
    "VOTER_ID": s.voter_id,
    "PASSPORT": s.passport,
    "PIN_CODE": s.pin_code,
    "ABHA": s.abha,
    "UAN": s.uan,
    "DRIVING_LICENCE": s.driving_licence,
    "NEG_ORDER": s.invalid_aadhaar,  # 12 digits, bad checksum
    "NEG_TICKET": lambda r: str(r.randint(1, 5)) + "".join(str(r.randint(0, 9)) for _ in range(9)),
    "NEG_INVOICE": lambda r: f"INV{r.randint(10000, 99999)}",
}


def render(template: str, rng: random.Random) -> dict:
    text, labels, i = "", [], 0
    while i < len(template):
        if template[i] == "{":
            j = template.index("}", i)
            slot = template[i + 1 : j]
            value = GEN[slot](rng)
            if not slot.startswith("NEG_"):
                labels.append({"type": slot, "start": len(text), "end": len(text) + len(value)})
            text += value
            i = j + 1
        else:
            text += template[i]
            i += 1
    return {"text": text, "labels": labels}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1200)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", default=str(Path(__file__).with_name("dataset.jsonl")))
    args = ap.parse_args()

    rng = random.Random(args.seed)
    with open(args.out, "w", encoding="utf-8") as f:
        for _ in range(args.n):
            f.write(json.dumps(render(rng.choice(TEMPLATES), rng), ensure_ascii=False) + "\n")
    print(f"wrote {args.n} samples to {args.out}")


if __name__ == "__main__":
    main()
