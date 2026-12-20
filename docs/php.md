# PHP / Laravel

```bash
composer require suri4uall/indic-pii-guard
```

```php
use IndicPiiGuard\PIIGuard;

$guard = new PIIGuard();
$result = $guard->mask('PAN ABCPE1234F, call 98765 43210');
// $result->text === 'PAN <PAN_1>, call <PHONE_1>'

PIIGuard::unmask('Refund for <PAN_1> sent.', $result->vault);
// 'Refund for ABCPE1234F sent.'
```

In Laravel, the service provider and `PII` facade are auto-discovered:
`PII::mask($text)`.

The PHP port finds exactly what the Python package finds (checked on 1,417
shared fixtures in CI) and uses the same placeholders. It is rule-only: names
and addresses need the Python package's AI layer.

Full reference: [indic-pii-guard-php/README.md](https://github.com/suri4uall2026/assets/tree/main/indic-pii-guard-php).
