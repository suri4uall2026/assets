# Command line

```bash
cat ticket.txt | indic-pii-guard mask           # print masked text
indic-pii-guard scan ticket.txt                 # JSON list of entities
indic-pii-guard mask --redact ticket.txt        # [PAN] instead of <PAN_1>
indic-pii-guard mask --types AADHAAR,PAN ticket.txt
indic-pii-guard check $(git ls-files)           # exit 1 if any file contains PII
indic-pii-guard serve --port 8787               # run the proxy server
```
