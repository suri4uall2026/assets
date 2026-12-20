<?php

declare(strict_types=1);

namespace IndicPiiGuard;

/**
 * Checksum and format validators for Indian identifiers.
 *
 * Ported from the Python package (indic_pii_guard/validators.py); keep in sync.
 * Every validator takes the raw matched string (separators allowed).
 */
final class Validators
{
    private const VERHOEFF_D = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
        [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
        [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
        [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
        [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
        [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
        [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
        [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
        [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
    ];
    private const VERHOEFF_P = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
        [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
        [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
        [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
        [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
        [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
        [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
    ];
    private const VERHOEFF_INV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9];
    private const B36 = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ';

    /** Registration state/UT codes used on number plates and driving licences. */
    public const VEHICLE_STATE_CODES = [
        'AN', 'AP', 'AR', 'AS', 'BR', 'CG', 'CH', 'DD', 'DL', 'DN', 'GA', 'GJ', 'HP', 'HR', 'JH', 'JK',
        'KA', 'KL', 'LA', 'LD', 'MH', 'ML', 'MN', 'MP', 'MZ', 'NL', 'OD', 'OR', 'PB', 'PY', 'RJ', 'SK',
        'TN', 'TR', 'TS', 'UK', 'UP', 'WB',
    ];

    public static function digits(string $value): string
    {
        return (string) preg_replace('/\D/', '', $value);
    }

    public static function verhoeffValid(string $number): bool
    {
        $c = 0;
        $rev = strrev($number);
        for ($i = 0, $n = strlen($rev); $i < $n; $i++) {
            $c = self::VERHOEFF_D[$c][self::VERHOEFF_P[$i % 8][(int) $rev[$i]]];
        }
        return $c === 0;
    }

    public static function verhoeffCheckDigit(string $number): string
    {
        $c = 0;
        $rev = strrev($number);
        for ($i = 0, $n = strlen($rev); $i < $n; $i++) {
            $c = self::VERHOEFF_D[$c][self::VERHOEFF_P[($i + 1) % 8][(int) $rev[$i]]];
        }
        return (string) self::VERHOEFF_INV[$c];
    }

    /** 12 digits, first digit 2-9, Verhoeff checksum valid. */
    public static function isAadhaar(string $value): bool
    {
        $d = self::digits($value);
        return strlen($d) === 12 && strpbrk($d[0], '23456789') !== false && self::verhoeffValid($d);
    }

    public static function isPan(string $value): bool
    {
        return preg_match('/^[A-Z]{3}[ABCFGHJLPT][A-Z][0-9]{4}[A-Z]$/', strtoupper(str_replace(' ', '', $value))) === 1;
    }

    public static function gstinCheckChar(string $first14): string
    {
        $total = 0;
        $s = strtoupper($first14);
        for ($i = 0; $i < 14; $i++) {
            $prod = strpos(self::B36, $s[$i]) * ($i % 2 === 0 ? 1 : 2);
            $total += intdiv($prod, 36) + $prod % 36;
        }
        return self::B36[(36 - $total % 36) % 36];
    }

    public static function isGstin(string $value): bool
    {
        $v = strtoupper($value);
        if (preg_match('/^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/', $v) !== 1) {
            return false;
        }
        $state = (int) substr($v, 0, 2);
        if (!((1 <= $state && $state <= 38) || $state === 97 || $state === 99)) {
            return false;
        }
        return self::gstinCheckChar(substr($v, 0, 14)) === $v[14];
    }

    public static function luhnValid(string $number): bool
    {
        $total = 0;
        $rev = strrev($number);
        for ($i = 0, $n = strlen($rev); $i < $n; $i++) {
            $d = (int) $rev[$i];
            if ($i % 2 === 1) {
                $d *= 2;
                if ($d > 9) {
                    $d -= 9;
                }
            }
            $total += $d;
        }
        return $total % 10 === 0;
    }

    public static function isCard(string $value): bool
    {
        $d = self::digits($value);
        $n = strlen($d);
        return $n >= 13 && $n <= 19 && strpbrk($d[0], '23456') !== false && self::luhnValid($d);
    }

    public static function isIfsc(string $value): bool
    {
        return preg_match('/^[A-Z]{4}0[A-Z0-9]{6}$/', strtoupper($value)) === 1;
    }

    public static function isIndianMobile(string $value): bool
    {
        $d = self::digits($value);
        if (strlen($d) === 12 && str_starts_with($d, '91')) {
            $d = substr($d, 2);
        } elseif (strlen($d) === 11 && str_starts_with($d, '0')) {
            $d = substr($d, 1);
        }
        return strlen($d) === 10 && strpbrk($d[0], '6789') !== false;
    }

    public static function isVehicleReg(string $value): bool
    {
        $v = (string) preg_replace('/[\s-]/', '', strtoupper($value));
        if (preg_match('/^\d{2}BH\d{4}[A-Z]{1,2}$/', $v) === 1) {
            return true;
        }
        return preg_match('/^([A-Z]{2})(\d{1,2})([A-Z]{1,3})(\d{4})$/', $v, $m) === 1
            && in_array($m[1], self::VEHICLE_STATE_CODES, true)
            && $m[4] !== '0000';
    }

    /** ABHA (Ayushman Bharat Health Account) number: 14 digits, no public checksum. */
    public static function isAbha(string $value): bool
    {
        return strlen(self::digits($value)) === 14;
    }

    /** The hyphenated `91-XXXX-XXXX-XXXX` layout printed on ABHA cards. */
    public static function isAbhaFormatted(string $value): bool
    {
        return preg_match('/^91-\d{4}-\d{4}-\d{4}$/', $value) === 1;
    }

    /** EPFO Universal Account Number: 12 digits (no public checksum). */
    public static function isUan(string $value): bool
    {
        return strlen(self::digits($value)) === 12;
    }

    /** State code + 2-digit RTO + issue year (1950 to this year) + 7-digit serial. */
    public static function isDrivingLicence(string $value): bool
    {
        $v = (string) preg_replace('/[\s-]/', '', strtoupper($value));
        if (preg_match('/^([A-Z]{2})(\d{2})(\d{4})(\d{7})$/', $v, $m) !== 1
            || !in_array($m[1], self::VEHICLE_STATE_CODES, true)) {
            return false;
        }
        $year = (int) $m[3];
        return $year >= 1950 && $year <= (int) date('Y') && $m[4] !== '0000000';
    }
}
