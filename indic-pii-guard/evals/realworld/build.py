"""Build the hand-written "real-world style" benchmark.

Unlike evals/generate.py, these samples were written by hand to look like real
support tickets, chats, OCR output, call transcripts, logs and config files,
including formats the rules were NOT designed around. Every identifier value is
still randomly generated (valid checksums, not tied to any person).

Markup: [[TYPE:value]] marks a gold entity. {NAME} is replaced by a generated value.

    python evals/realworld/build.py      # writes evals/realworld/realworld.jsonl
"""

from __future__ import annotations

import json
import random
import re
from pathlib import Path

from indic_pii_guard import synthetic as s

rng = random.Random(20261220)
A = [s.aadhaar(rng, sep="") for _ in range(6)]
V = {
    "A1": f"{A[0][:4]} {A[0][4:8]} {A[0][8:]}",
    "A2": A[1],
    "A3": f"{A[2][:4]}-{A[2][4:8]}-{A[2][8:]}",
    "A4_DOTS": f"{A[3][:4]}.{A[3][4:8]}.{A[3][8:]}",
    "A5_L1": f"{A[4][:4]} {A[4][4:8]}",
    "A5_L2": A[4][8:],
    "A6_LAST4": A[5][8:],
    "P1": s.pan(rng),
    "P2": s.pan(rng),
    "G1": s.gstin(rng),
    "C1": s.card(rng),
    "C1_RAW": s.card(rng).replace(" ", ""),
    "I1": s.ifsc(rng),
    "B1": s.bank_account(rng),
    "B2": s.bank_account(rng),
    "VH": s.vehicle(rng),
    "EP": s.voter_id(rng),
    "PP": s.passport(rng),
}
V["P1_LOWER"] = V["P1"].lower()
V["P2_SPACED"] = f"{V['P2'][:5]} {V['P2'][5:9]} {V['P2'][9]}"
V["VH_LOWER"] = V["VH"].replace(" ", "").lower()
V["B2_SPACED"] = " ".join(V["B2"][i : i + 4] for i in range(0, len(V["B2"]), 4))

SAMPLES = [
    # --- support tickets / emails -------------------------------------------------
    "Subject: Refund not received\n\nHi team,\nMy order was paid via UPI ([[UPI_ID:ravi.k21@okhdfcbank]]) "
    "but the refund has not come. Order ID 4823901177. Please call me at [[PHONE:+91-98490-12345]].\nRegards,\nRavi",
    "Dear Support, KYC failed again. Aadhaar: [[AADHAAR:{A1}]], PAN: [[PAN:{P1}]]. Kindly update ASAP.",
    "Please update my bank details. Account No. [[BANK_ACCOUNT:{B1}]] IFSC [[IFSC:{I1}]]. Old account to be closed.",
    "Invoice #INV-2026-00812 for GSTIN [[GSTIN:{G1}]] shows wrong amount (Rs 98,765.43). Ticket ref 5512983340.",
    "Hello, I paid twice. Card used: [[CARD:{C1}]]. Txn ids 202612201130 and 202612201131.",
    "My son's passport number is [[PASSPORT:{PP}]], please add it to the booking for 12/01/2027.",
    "Reply to [[EMAIL:priya.sharma@example.in]] please, not my old ID <[[EMAIL:old.priya@example.com]]>.",
    "Customer says acc no. [[BANK_ACCOUNT:{B2_SPACED}]] is wrong, please re-verify with branch.",
    # --- WhatsApp / chat style ----------------------------------------------------
    "bhai mera pan [[PAN:{P1_LOWER}]] hai, form me daal do pls",
    "Sir payment kar diya [[UPI_ID:SURESH.G@OKICICI]] pe, screenshot bhej raha hu",
    "ok call me on [[PHONE:9876501234]] after 7, or whatsapp [[PHONE:91 9988776655]]",
    "Aadhaar no [[AADHAAR:{A2}]] hai, OTP nahi aa raha",
    "gaadi no [[VEHICLE_REG:{VH_LOWER}]] ka challan check karo",
    "Landline pe call karo [[PHONE:040-2345 6789]], mobile band hai",
    "Mera number ९८७६५४३२१० hai",  # Devanagari digits: honest negative-for-now (not labelled as gold)
    "Haan voter id [[VOTER_ID:{EP}]] hai mere paas, address proof ke liye",
    # --- OCR output from scanned forms --------------------------------------------
    "APPLICATION FORM\nName: R. KUMAR\nAadhaar No: [[AADHAAR:{A5_L1}\n{A5_L2}]]\nMobile: [[PHONE:(+91) 98765 43210]]",
    "PERMANENT ACCOUNT NUMBER\n[[PAN:{P2_SPACED}]]\nINCOME TAX DEPARTMENT",
    "Aadhaar: [[AADHAAR:{A4_DOTS}]]   DOB: 01/01/1990",
    "Address: Flat 302, Madhapur, Hyderabad [[PIN_CODE:500081]]\nPh: [[PHONE:+91 9849012345]]",
    "Pin: [[PIN_CODE:500 072]]  State: Telangana",
    "Your Aadhaar ends with XXXX XXXX {A6_LAST4}",  # masked Aadhaar: correctly NOT a full identifier
    # --- call-centre transcripts ----------------------------------------------------
    "Agent: Can I have your registered mobile? Customer: yes it's [[PHONE:98480 22334]]. Agent: and PAN? "
    "Customer: [[PAN:{P1}]].",
    "Customer: my aadhaar is [[AADHAAR:{A3}]], Agent: thank you, verifying now.",
    # --- logs / CSV / config --------------------------------------------------------
    "2026-12-20T11:30:02Z INFO payment ok user=[[UPI_ID:anil99@ybl]] amount=4500 card=[[CARD:{C1_RAW}]]",
    "name,phone,pan\nRavi,[[PHONE:9876512345]],[[PAN:{P2}]]",
    'TEST_USER = {{"aadhaar": "[[AADHAAR:{A2}]]", "mobile": "[[PHONE:+919812345678]]"}}',
    "export DB_HOST=10.0.0.12 PORT=5432 RETRIES=3",
    # --- hard negatives ---------------------------------------------------------------
    "Tracking id 763414839607 not updating since 2 days.",
    "SKU XYZTP4567K is out of stock",  # PAN-shaped product code: an honest trap
    "Version 2.14.0 released on 12-03-2025 with 300 fixes.",
    "Order total Rs 1,23,456 paid in 12 EMIs",
    "Call center hours: 9876 to 1234? No, 9 am to 6 pm.",
    "Meeting room 5000 72 seats booked",
]

MARK = re.compile(r"\[\[([A-Z_]+):(.*?)\]\]", re.DOTALL)


def render(template: str) -> dict:
    filled = template.format(**V) if "{" in template else template
    text, labels, pos = "", [], 0
    for m in MARK.finditer(filled):
        text += filled[pos : m.start()]
        labels.append({"type": m.group(1), "start": len(text), "end": len(text) + len(m.group(2))})
        text += m.group(2)
        pos = m.end()
    text += filled[pos:]
    return {"text": text, "labels": labels}


def main() -> None:
    out = Path(__file__).with_name("realworld.jsonl")
    with open(out, "w", encoding="utf-8") as f:
        for t in SAMPLES:
            f.write(json.dumps(render(t), ensure_ascii=False) + "\n")
    print(f"wrote {len(SAMPLES)} samples to {out}")


if __name__ == "__main__":
    main()
