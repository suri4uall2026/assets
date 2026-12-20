"""Generate separate, synthetic stress sets for score.py, never from user records."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from generate import render

# Handwritten contexts. Keep noise in the templates so render labels the final
# text directly, including after emoji, combining marks and line breaks.
SCENARIOS = {
    "tickets": [
        "Re: [#{NEG_TICKET}] marked delivered AGAIN\n"
        "> Order {NEG_ORDER} closed automatically.\n"
        "guard says no parcel. call {PHONE} after 7 pls, not the no on file!",
        "Fwd: {NEG_INVOICE} // tax missing\nFrom: <{EMAIL}>\n"
        "GSTIN={GSTIN} was on the first bill... attaching both pdfs.\n-- Sent from mobile",
        "[reopened] refund bounced | ref {NEG_TICKET}\n"
        "Agent note: typo in previous IFSC. use IFSC: {IFSC} / a/c no. {BANK_ACCOUNT}\n"
        "Customer: पैसे कब आएंगे?",
        "Subject: challan not mine!!\nRegn: {VEHICLE_REG}\n"
        "photo shows a bike, mine's a car. reply-to: {EMAIL} (can't take calls)",
        "AUTO-REPLY: case {NEG_TICKET} merged into {NEG_TICKET}\n"
        "Do not reply above this line.\n> app v3.2.1 freezes at 99% on order {NEG_ORDER}",
    ],
    "chats": [
        "09:42 ✓✓ पैसे कट गए 😭\n09:43 shop: upi id bhejo\n09:45 me: {UPI_ID} पे वापस कर दो",
        "[7:01 pm] అక్క: పార్సిల్ రాలేదు\n[7:02 pm] me: tracking {NEG_ORDER}\n[7:04 pm] అక్క: {PHONE}కి కాల్ చేయి",
        "10:11 • <Media omitted>\n10:12 A: பின் கோடு?\n10:13 B: {PIN_CODE} தான்.. delivery உண்டா?",
        "22:58 me: old no {PHONE}\n22:59 me: 🚫 wait!!\n23:00 me: अब इसपे करो→{PHONE} (edited)",
        "08:30 forwarded many times\nभाई ये order id है {NEG_ORDER} ...otp नहीं 😂\n08:31 <message deleted>",
    ],
    "ocr": [
        "KYC / पृष्ठ 1 | 2\nAadh aar N0. : {AADHAAR}  |  P A N:{PAN}\n[ ] verified  [x] re-scan",
        "REFUND RE0UEST\nA / C  N0\n{BANK_ACCOUNT}\t| I F S C\n{IFSC}\n--- fold here ---",
        "[scan 02] पता प्रमाण / ID PR00F\nEPIC | {VOTER_ID}\nPassp0rt No.:{PASSPORT} | exp: __/__/____",
        "DISPUTE F0RM   {NEG_TICKET}\nCard N° | {CARD} |\nAMT Rs. 1,2OO.OO\nSign here .......",
        "TAX INV0ICE | {NEG_INVOICE}\nOrder N0\t{NEG_ORDER}\nQTY  02   RATE  1,499/-\nPage l of l",
    ],
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out_dir", type=Path, help="Directory for one JSONL file per scenario")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--repeats", type=int, default=20, help="Samples per template")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for scenario, templates in SCENARIOS.items():
        rng = random.Random(f"{args.seed}:{scenario}")
        path = args.out_dir / f"{scenario}.jsonl"
        with path.open("w", encoding="utf-8") as out:
            for _ in range(args.repeats):
                for template in templates:
                    out.write(json.dumps(render(template, rng), ensure_ascii=False) + "\n")
        print(f"wrote {len(templates) * args.repeats} samples to {path}")


if __name__ == "__main__":
    main()
