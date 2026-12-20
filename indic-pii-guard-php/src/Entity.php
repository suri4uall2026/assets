<?php

declare(strict_types=1);

namespace IndicPiiGuard;

/** A detected identifier. Offsets count Unicode characters, as in Python. */
final class Entity
{
    public function __construct(
        public readonly string $type,
        public readonly int $start,
        public readonly int $end,
        public readonly string $text,
        public readonly string $source = 'rules',
    ) {
    }
}
