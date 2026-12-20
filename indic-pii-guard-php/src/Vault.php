<?php

declare(strict_types=1);

namespace IndicPiiGuard;

/**
 * Placeholder <-> original value store.
 *
 * Reuse one Vault across a conversation so the same number always maps to the
 * same placeholder. Keep it in memory only: it holds the raw PII. Placeholders
 * (`<PAN_1>`) use the same format as the Python and JS packages.
 */
final class Vault implements \Countable
{
    private const NUMERIC_TYPES = ['AADHAAR', 'CARD', 'PHONE', 'BANK_ACCOUNT', 'PIN_CODE', 'ABHA', 'UAN'];
    private const TEXT_TYPES = ['PERSON', 'ADDRESS', 'LOCATION', 'ORGANIZATION', 'DATE_OF_BIRTH'];

    /** @var array<string, string> */
    private array $byKey = [];
    /** @var array<string, string> */
    private array $originals = [];
    /** @var array<string, int> */
    private array $counters = [];

    /** Same real-world value -> same key, whatever the spacing or case. */
    public static function normalize(string $type, string $value): string
    {
        if ($type === 'PHONE') {
            return substr(Validators::digits($value), -10);
        }
        if (in_array($type, self::NUMERIC_TYPES, true)) {
            return Validators::digits($value);
        }
        if ($type === 'EMAIL' || $type === 'UPI_ID') {
            return mb_strtolower($value, 'UTF-8');
        }
        if (in_array($type, self::TEXT_TYPES, true)) {
            return mb_strtolower(implode(' ', preg_split('/\s+/u', trim($value)) ?: []), 'UTF-8');
        }
        return (string) preg_replace('/[\s-]/u', '', mb_strtoupper($value, 'UTF-8'));
    }

    public function placeholderFor(string $type, string $value): string
    {
        $key = $type . "\0" . self::normalize($type, $value);
        if (!isset($this->byKey[$key])) {
            $n = ($this->counters[$type] ?? 0) + 1;
            $this->counters[$type] = $n;
            $placeholder = "<{$type}_{$n}>";
            $this->byKey[$key] = $placeholder;
            $this->originals[$placeholder] = $value;
        }
        return $this->byKey[$key];
    }

    public function original(string $placeholder): ?string
    {
        return $this->originals[$placeholder] ?? null;
    }

    /** @return array<string, string> placeholder => original value */
    public function mapping(): array
    {
        return $this->originals;
    }

    public function count(): int
    {
        return count($this->originals);
    }
}
