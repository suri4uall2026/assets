<?php

declare(strict_types=1);

namespace IndicPiiGuard;

final class MaskResult
{
    /** @param list<Entity> $entities */
    public function __construct(
        public readonly string $text,
        public readonly array $entities,
        public readonly Vault $vault,
    ) {
    }

    /** @return array<string, string> placeholder => original value */
    public function mapping(): array
    {
        return $this->vault->mapping();
    }
}
