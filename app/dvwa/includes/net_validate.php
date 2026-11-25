<?php
/*
 * РГР «Аудит захищеності», варіант 23 — власний модуль безпечної перевірки й виконання ping.
 * Усуває CWE-78 (OS Command Injection) і CWE-88 (Argument Injection) у модулі vulnerabilities/exec.
 *
 * Принцип: дані користувача НІКОЛИ не стають кодом оболонки.
 *   (1) net_validate_ip() — сувора валідація за БІЛИМ списком: приймається лише синтаксично
 *       коректна IPv4-адреса (filter_var з FILTER_FLAG_IPV4), інакше — відмова. Це гарантує,
 *       що вхід складається лише з цифр і крапок і не може починатися з '-' (захист від CWE-88).
 *   (2) net_safe_ping() — запуск ping БЕЗ оболонки через proc_open() з МАСИВОМ аргументів
 *       (execvp напряму, без /bin/sh), тож метасимволи оболонки втрачають будь-яке значення.
 *       '--' додатково відокремлює опції від позиційного аргументу.
 *
 * Порівняння з авторським impossible.php (валідація 4 октетів через is_numeric): наш підхід
 * строгіший (filter_var відкидає '999.1.1.1', від'ємні, з пробілами) і, головне, НЕ викликає
 * оболонку взагалі, тоді як усі рівні DVWA (включно з impossible) використовують shell_exec().
 * Див. звіт, Розділ 4.
 *
 * Функції винесено окремо, щоб: а) юніт-тестувати валідацію (PHPUnit); б) додати net_validate_ip
 * як санітайзер у власне правило Semgrep (semgrep-rules/php-os-command-injection.yml).
 */

if ( ! function_exists( 'net_validate_ip' ) ) {
	/**
	 * Повертає нормалізовану IPv4-адресу або false, якщо вхід не є коректною IPv4.
	 * @param mixed $ip
	 * @return string|false
	 */
	function net_validate_ip( $ip ) {
		$ip = trim( (string) $ip );
		$valid = filter_var( $ip, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4 );
		return ( $valid === false ) ? false : $valid;
	}
}

if ( ! function_exists( 'net_safe_ping' ) ) {
	/**
	 * Виконує `ping` для вже валідованої адреси без запуску оболонки.
	 * @param string $ip валідна IPv4-адреса (результат net_validate_ip)
	 * @return string об'єднаний stdout+stderr команди
	 */
	function net_safe_ping( $ip ) {
		if ( stristr( php_uname( 's' ), 'Windows NT' ) ) {
			$cmd = array( 'ping', '-n', '4', '--', $ip );
		} else {
			$cmd = array( 'ping', '-c', '4', '--', $ip );
		}

		$descriptors = array(
			0 => array( 'pipe', 'r' ),
			1 => array( 'pipe', 'w' ),
			2 => array( 'pipe', 'w' ),
		);

		$proc = proc_open( $cmd, $descriptors, $pipes );
		if ( ! is_resource( $proc ) ) {
			return 'ERROR: unable to start ping';
		}
		fclose( $pipes[0] );
		$out = stream_get_contents( $pipes[1] );
		$err = stream_get_contents( $pipes[2] );
		fclose( $pipes[1] );
		fclose( $pipes[2] );
		proc_close( $proc );

		return $out . $err;
	}
}
