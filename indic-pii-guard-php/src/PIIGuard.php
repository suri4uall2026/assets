<?php

declare(strict_types=1);

namespace IndicPiiGuard;

/**
 * Mask Indian PII before text reaches an LLM, and restore it after.
 *
 *     $guard = new PIIGuard();
 *     $result = $guard->mask($text);          // send $result->text to the model
 *     $reply = PIIGuard::unmask($reply, $result->vault);
 */
final class PIIGuard
{
    private const PLACEHOLDER_RE = '/<\s*([A-Z_]+)_(\d+)\s*>/';

    /** @var list<string>|null */
    private readonly ?array $types;

    /**
     * @param list<string>|null $types entity types to detect (default: all)
     * @param string $mode 'placeholder' (reversible, default) or 'redact'
     */
    public function __construct(?array $types = null, private readonly string $mode = 'placeholder')
    {
        if ($mode !== 'placeholder' && $mode !== 'redact') {
            throw new \InvalidArgumentException("mode must be 'placeholder' or 'redact'");
        }
        $this->types = $types === null ? null : array_values($types);
        if ($this->types !== null) {
            Rules::detect('', $this->types); // validate names early
        }
    }

    /** @return list<Entity> */
    public function detect(string $text): array
    {
        return Rules::detect($text, $this->types);
    }

    public function mask(string $text, ?Vault $vault = null): MaskResult
    {
        $vault ??= new Vault();
        $entities = $this->detect($text);
        $out = '';
        $pos = 0;
        foreach ($entities as $e) {
            $out .= mb_substr($text, $pos, $e->start - $pos, 'UTF-8');
            $out .= $this->mode === 'redact' ? "[{$e->type}]" : $vault->placeholderFor($e->type, $e->text);
            $pos = $e->end;
        }
        $out .= mb_substr($text, $pos, null, 'UTF-8');
        return new MaskResult($out, $entities, $vault);
    }

    /** Put original values back. Tolerates `< PAN_1 >` style spacing. */
    public static function unmask(string $text, Vault $vault): string
    {
        return (string) preg_replace_callback(
            self::PLACEHOLDER_RE,
            static fn (array $m) => $vault->original("<{$m[1]}_{$m[2]}>") ?? $m[0],
            $text,
        );
    }
}
