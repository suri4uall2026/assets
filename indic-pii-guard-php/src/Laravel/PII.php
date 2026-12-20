<?php

declare(strict_types=1);

namespace IndicPiiGuard\Laravel;

use IndicPiiGuard\PIIGuard;
use Illuminate\Support\Facades\Facade;

/**
 * Laravel facade: `PII::mask($text)`.
 *
 * @method static \IndicPiiGuard\MaskResult mask(string $text, ?\IndicPiiGuard\Vault $vault = null)
 * @method static list<\IndicPiiGuard\Entity> detect(string $text)
 * @method static string unmask(string $text, \IndicPiiGuard\Vault $vault)
 */
final class PII extends Facade
{
    protected static function getFacadeAccessor(): string
    {
        return PIIGuard::class;
    }
}
