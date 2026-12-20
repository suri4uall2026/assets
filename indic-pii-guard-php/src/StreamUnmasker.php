<?php

declare(strict_types=1);

namespace IndicPiiGuard;

/**
 * Restore PII in a streamed reply without ever emitting half a placeholder.
 *
 *     $unmasker = new StreamUnmasker($vault);
 *     foreach ($stream as $chunk) { echo $unmasker->feed($chunk); }
 *     echo $unmasker->flush();
 */
final class StreamUnmasker
{
    /** A string that could still grow into a placeholder: "<", "<PA", "<PAN_1", "< PAN_1 ". */
    private const PARTIAL = '/^<\s*(?:[A-Z_]+\d*\s*)?$/';
    private const MAX_PLACEHOLDER = 48;

    private string $buf = '';

    public function __construct(private readonly Vault $vault)
    {
    }

    public function feed(string $chunk): string
    {
        $this->buf .= $chunk;
        $i = strrpos($this->buf, '<');
        $tail = $i === false ? '' : substr($this->buf, $i);
        if ($tail !== '' && !str_contains($tail, '>') && strlen($tail) <= self::MAX_PLACEHOLDER
            && preg_match(self::PARTIAL, $tail) === 1) {
            $ready = substr($this->buf, 0, (int) $i);
            $this->buf = $tail;
        } else {
            $ready = $this->buf;
            $this->buf = '';
        }
        return PIIGuard::unmask($ready, $this->vault);
    }

    public function flush(): string
    {
        $ready = $this->buf;
        $this->buf = '';
        return PIIGuard::unmask($ready, $this->vault);
    }
}
