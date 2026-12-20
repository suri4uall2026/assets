# Masking basics

## Mask and unmask

```python
from indic_pii_guard import PIIGuard

guard = PIIGuard()
result = guard.mask("Call 98765 43210 about PAN ABCPE1234F")

result.text      # 'Call <PHONE_1> about PAN <PAN_1>'
result.entities  # [Entity(type='PHONE', ...), Entity(type='PAN', ...)]
result.mapping   # {'<PHONE_1>': '98765 43210', '<PAN_1>': 'ABCPE1234F'}

guard.unmask("Done for <PAN_1>.", result.vault)  # 'Done for ABCPE1234F.'
```

`unmask` tolerates small changes a model may make, such as `< PAN_1 >`. Unknown
placeholders are left as they are.

## Keep placeholders consistent with a Vault

Reuse one `Vault` across a conversation. The same real-world value always gets the
same placeholder, even when it is written differently:

```python
from indic_pii_guard import PIIGuard, Vault

guard, vault = PIIGuard(), Vault()
guard.mask("call 9876543210", vault=vault).text      # 'call <PHONE_1>'
guard.mask("or +91 98765 43210", vault=vault).text   # 'or <PHONE_1>'
```

## Choose what to detect

```python
PIIGuard(types=["AADHAAR", "PAN"])   # only these types
PIIGuard(mode="redact")              # '[PAN]' instead of reversible placeholders
```

See [What it detects](../detectors.md) for every type.

## Detect without masking

```python
from indic_pii_guard import detect

for e in detect("GSTIN 07KAAPU8063N1ZT"):
    print(e.type, e.start, e.end, e.text)
```
