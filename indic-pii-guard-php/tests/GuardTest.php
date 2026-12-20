<?php

declare(strict_types=1);

namespace IndicPiiGuard\Tests;

use IndicPiiGuard\PIIGuard;
use IndicPiiGuard\Rules;
use IndicPiiGuard\StreamUnmasker;
use IndicPiiGuard\Validators;
use IndicPiiGuard\Vault;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

/** All identifiers below are synthetic (random values with valid checksums). */
final class GuardTest extends TestCase
{
    private const AADHAAR = '9877 8932 8793';
    private const PAN = 'ZFDFJ2180T';
    private const GSTIN = '26OUXTU2908C1ZM';
    private const CARD = '5011 0843 6469 7482';
    private const ABHA = '91-1237-8991-4330';
    private const UAN = '101467300245';

    /** @return list<string> */
    private static function types(string $text): array
    {
        return array_map(static fn ($e) => $e->type, Rules::detect($text));
    }

    /** @return array<string, array{string, string}> */
    public static function eachType(): array
    {
        return [
            'aadhaar' => ['AADHAAR', 'aadhaar ' . self::AADHAAR . ' ok'],
            'pan' => ['PAN', 'PAN: ' . self::PAN],
            'gstin' => ['GSTIN', 'GST ' . self::GSTIN],
            'phone' => ['PHONE', 'call +91 98765 43210'],
            'email' => ['EMAIL', 'mail ravi@example.com'],
            'upi' => ['UPI_ID', 'pay ravi.k@okhdfcbank now'],
            'card' => ['CARD', 'card ' . self::CARD],
            'ifsc' => ['IFSC', 'IFSC HDFC0001234'],
            'vehicle' => ['VEHICLE_REG', 'car TS 09 EA 1234'],
            'voter' => ['VOTER_ID', 'EPIC ABC1234567'],
            'passport' => ['PASSPORT', 'passport no R6771047'],
            'account' => ['BANK_ACCOUNT', 'A/c number 50100012345678'],
            'pin' => ['PIN_CODE', 'Kukatpally, Hyderabad - 500072'],
            'abha' => ['ABHA', 'ABHA ' . self::ABHA],
            'uan' => ['UAN', 'UAN: ' . self::UAN],
            'licence' => ['DRIVING_LICENCE', 'DL no MH-1420110062821'],
        ];
    }

    #[DataProvider('eachType')]
    public function testDetectsEachType(string $type, string $text): void
    {
        self::assertSame([$type], self::types($text));
    }

    /** @return array<string, array{string}> */
    public static function negatives(): array
    {
        return [
            'bad checksum' => ['Order 1234 5678 9012 is out for delivery'],
            'no pin context' => ['Invoice number 500072 dated today'],
            'year' => ['The year 2024 had 365 days'],
            'ticket' => ['Ticket 5876543210 closed'],
            'not a state' => ['Model XX 09 EA 1234 is not a plate'],
            'context only' => ['Account manager will call'],
            'uan without context' => ['order ' . self::UAN . ' shipped'],
        ];
    }

    #[DataProvider('negatives')]
    public function testNegatives(string $text): void
    {
        self::assertSame([], Rules::detect($text));
    }

    public function testContextBeatsChecksum(): void
    {
        self::assertSame(['AADHAAR'], self::types('aadhaar ' . self::AADHAAR));
        self::assertSame(['UAN'], self::types('UAN: ' . self::AADHAAR));
        self::assertSame(['BANK_ACCOUNT'], self::types('A/c no ' . str_replace(' ', '', self::AADHAAR)));
    }

    public function testOffsetsCountCharactersInIndicText(): void
    {
        $text = 'మా అక్క: 9876543210కి కాల్ చేయి';
        $e = Rules::detect($text)[0];
        self::assertSame(['PHONE', 9, 19, '9876543210'], [$e->type, $e->start, $e->end, $e->text]);
        self::assertSame('9876543210', mb_substr($text, $e->start, $e->end - $e->start));
    }

    public function testMaskAndUnmaskRoundTrip(): void
    {
        $guard = new PIIGuard();
        $text = 'PAN ' . self::PAN . ', Aadhaar ' . self::AADHAAR . ', UPI ravi.k@okhdfcbank, call 98765 43210.';
        $r = $guard->mask($text);
        self::assertSame('PAN <PAN_1>, Aadhaar <AADHAAR_1>, UPI <UPI_ID_1>, call <PHONE_1>.', $r->text);
        self::assertSame($text, PIIGuard::unmask($r->text, $r->vault));
        self::assertSame('Refund for ' . self::PAN . ' sent.', PIIGuard::unmask('Refund for < PAN_1 > sent.', $r->vault));
        self::assertSame('<PAN_9> stays', PIIGuard::unmask('<PAN_9> stays', $r->vault));
    }

    public function testSharedVaultKeepsPlaceholdersStable(): void
    {
        $guard = new PIIGuard();
        $vault = new Vault();
        $guard->mask('call 98765 43210', $vault);
        $second = $guard->mask('again +91 9876543210, or 91234 56789', $vault);
        self::assertSame('again <PHONE_1>, or <PHONE_2>', $second->text);
        self::assertCount(2, $vault);
    }

    public function testRedactModeAndTypeFilter(): void
    {
        $text = 'PAN ' . self::PAN . ' phone 98765 43210';
        self::assertSame('PAN [PAN] phone [PHONE]', (new PIIGuard(null, 'redact'))->mask($text)->text);
        self::assertSame('PAN <PAN_1> phone 98765 43210', (new PIIGuard(['PAN']))->mask($text)->text);
    }

    public function testUnknownTypeAndModeAreRejected(): void
    {
        $this->expectException(\InvalidArgumentException::class);
        new PIIGuard(['NOPE']);
    }

    public function testBadModeIsRejected(): void
    {
        $this->expectException(\InvalidArgumentException::class);
        new PIIGuard(null, 'hide');
    }

    public function testStreamUnmaskerNeverEmitsHalfAPlaceholder(): void
    {
        $guard = new PIIGuard();
        $r = $guard->mask('PAN ' . self::PAN);
        $u = new StreamUnmasker($r->vault);
        $out = '';
        foreach (['Refund for <', 'PA', 'N_', '1', '> is done. 3 < 4'] as $chunk) {
            $piece = $u->feed($chunk);
            self::assertStringNotContainsString('<PA', $piece);
            $out .= $piece;
        }
        $out .= $u->flush();
        self::assertSame('Refund for ' . self::PAN . ' is done. 3 < 4', $out);
    }

    public function testValidators(): void
    {
        self::assertTrue(Validators::isAadhaar(self::AADHAAR));
        self::assertFalse(Validators::isAadhaar('415275892903'));
        self::assertTrue(Validators::isGstin(self::GSTIN));
        self::assertTrue(Validators::isCard(self::CARD));
        self::assertTrue(Validators::isPan(self::PAN));
        self::assertTrue(Validators::isDrivingLicence('MH-1420110062821'));
        self::assertFalse(Validators::isDrivingLicence('MH1420990062821'));
        self::assertFalse(Validators::isDrivingLicence('XX1420110062821'));
        $body = '23456789012';
        self::assertTrue(Validators::verhoeffValid($body . Validators::verhoeffCheckDigit($body)));
    }
}
