# What it detects

| Type | Example (synthetic) | How it is confirmed |
|---|---|---|
| `AADHAAR` | `4914 1777 6311` | 12 digits, first digit 2-9, **Verhoeff checksum**. Spaces, hyphens, dots or an OCR line break between groups. |
| `PAN` | `ABCPE1234F` | Format plus the holder-type character (P, C, H, F, T, ...). Any case, OCR spaces allowed. |
| `GSTIN` | `07KAAPU8063N1ZT` | State code, embedded PAN, **mod-36 checksum** |
| `CARD` | `4111 1111 1111 1111` | 13 to 19 digits, **Luhn checksum** |
| `PHONE` | `+91 98765 43210` | Indian mobile, with or without +91, (+91) or 0, spaced or not, even glued to Indic script (`9876543210కి`). Landlines not yet. |
| `EMAIL` | `ravi@example.com` | Standard email |
| `UPI_ID` | `ravi@okicici` | Told apart from email: the handle has no dot |
| `IFSC` | `HDFC0001234` | Bank code + `0` + branch code |
| `BANK_ACCOUNT` | `50100012345678` | 9 to 18 digits (grouped or not), **only near "A/c" (also OCR'd as `A / C  N0`), "acc no.", "account", खाता or ఖాతా** |
| `VEHICLE_REG` | `TS 09 EA 1234` | Valid state/UT code, plus BH series, any case |
| `VOTER_ID` | `ABC1234567` | EPIC format |
| `PASSPORT` | `R6771047` | Indian format, **only near "passport"** (also `Passp0rt`) |
| `PIN_CODE` | `500072` | 6 digits, **only after "PIN" (also पिन कोड, పిన్ కోడ్, பின் கோடு) or a place name** |
| `ABHA` | `91-2345-6789-0123` | 14-digit health ID. The printed `91-XXXX-XXXX-XXXX` layout on its own; other spacing **only near "ABHA", "health ID", आभा or ఆభా** |
| `UAN` | `101234567890` | 12-digit EPFO number, **only near "UAN", "PF", "EPF" or "universal account"**. `UAN: ...` outranks the Aadhaar checksum |
| `DRIVING_LICENCE` | `MH-1420110062821` | Valid state code, 2-digit RTO, issue year from 1950 to now, 7-digit serial; spaces or hyphens allowed |
| `PERSON`, `ADDRESS`, `DATE_OF_BIRTH` | | Optional [AI layer](python/ai-layer.md) |

## How overlaps are decided

When two detectors match the same text, the more specific one wins. A GSTIN
contains a PAN, so it is labelled `GSTIN`. Context words decide ambiguous numbers:
`A/c no 220284852580` is a bank account even though it happens to pass the
Aadhaar checksum.

## Adding a detector

New identifiers are welcome (for example ration card or landline numbers).
See [Contributing](contributing.md).
