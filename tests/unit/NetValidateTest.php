<?php
/*
 * Юніт-тести функції валідації net_validate_ip() — ядра виправлення CWE-78/CWE-88.
 * Запуск:  php phpunit.phar tests/unit   (phpunit.phar — https://phar.phpunit.de/phpunit-11.phar)
 */

use PHPUnit\Framework\TestCase;
use PHPUnit\Framework\Attributes\DataProvider;

require_once __DIR__ . '/../../app/dvwa/includes/net_validate.php';

final class NetValidateTest extends TestCase
{
    public static function validIps(): array
    {
        return [
            'loopback'   => ['127.0.0.1'],
            'private'    => ['192.168.1.10'],
            'public'     => ['8.8.8.8'],
            'zero'       => ['0.0.0.0'],
            'broadcast'  => ['255.255.255.255'],
            'з пробілами'=> ['  10.0.0.5  '],   // trim() має прибрати пробіли
        ];
    }

    #[DataProvider('validIps')]
    public function testAcceptsValidIpv4(string $ip): void
    {
        $this->assertIsString(net_validate_ip($ip), "коректна IPv4 має прийматися: $ip");
    }

    public static function maliciousInputs(): array
    {
        // Кожен клас метасимволів оболонки + некоректні адреси (зокрема ті, що обходили medium/high).
        return [
            'порожній'        => [''],
            'крапка з комою'  => ['127.0.0.1; id'],
            'подвійний амп.'  => ['127.0.0.1 && id'],
            'конвеєр з проб.' => ['127.0.0.1 | id'],
            'конвеєр без проб'=> ['127.0.0.1|id'],
            'перевід рядка'   => ["127.0.0.1\n id"],
            'підстановка $()' => ['127.0.0.1 $(id)'],
            'зворотні лапки'  => ['127.0.0.1 `id`'],
            'починається з -' => ['-oProxyCommand=id'],   // CWE-88: інжекція аргументів
            'октет > 255'     => ['999.1.1.1'],
            'три октети'      => ['127.0.0.1.1'],
            'літери'          => ['localhost'],
            'задовгий'        => [str_repeat('9', 5000)],
        ];
    }

    #[DataProvider('maliciousInputs')]
    public function testRejectsMaliciousOrInvalid($input): void
    {
        $this->assertFalse(net_validate_ip($input), 'шкідливий/некоректний вхід має відхилятися');
    }

    public function testRejectedInputNeverStartsWithDash(): void
    {
        // Будь-який прийнятий результат — валідна IPv4, отже не може починатися з '-'.
        $this->assertNotSame('-', substr((string) net_validate_ip('127.0.0.1'), 0, 1));
    }
}
