<?php

declare(strict_types=1);

namespace IndicPiiGuard\Laravel;

use IndicPiiGuard\PIIGuard;
use Illuminate\Support\ServiceProvider;

/**
 * Registers a shared PIIGuard in the Laravel container (auto-discovered).
 *
 *     app(PIIGuard::class)->mask($text);
 */
final class PIIGuardServiceProvider extends ServiceProvider
{
    public function register(): void
    {
        $this->app->singleton(PIIGuard::class, static fn () => new PIIGuard());
    }
}
