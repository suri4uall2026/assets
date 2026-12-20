<?php

declare(strict_types=1);

namespace IndicPiiGuard;

/** @internal One detector: a regex candidate, optionally confirmed by a validator or context. */
final class Rule
{
    /**
     * @param callable(string): bool|null $validate
     * @param string|null $context regex that must match the text just before the candidate
     * @param string|null $strongContext regex that, when it matches right before the candidate, outranks everything
     */
    public function __construct(
        public readonly string $type,
        public readonly string $pattern,
        public readonly int $priority,
        public readonly mixed $validate = null,
        public readonly ?string $context = null,
        public readonly int $contextWindow = 40,
        public readonly ?string $strongContext = null,
    ) {
    }
}
