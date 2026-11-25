<?php
/*
 * РГР варіант 23 — ВИПРАВЛЕНО (було: чорний список str_replace('&&',';'), рівень medium — обходився через '|').
 * CWE-78/CWE-88: валідація IPv4 за білим списком + запуск ping без оболонки (proc_open з масивом).
 * CWE-352: додано перевірку анти-CSRF токена (checkToken) — закриває ланцюжок V-06.
 * Детальне порівняння з impossible.php — у звіті, Розділ 4.
 */

require_once DVWA_WEB_PAGE_TO_ROOT . 'dvwa/includes/net_validate.php';

if( isset( $_POST[ 'Submit' ] ) ) {
	// CWE-352: перевірка анти-CSRF токена
	checkToken( $_REQUEST[ 'user_token' ], $_SESSION[ 'session_token' ], 'index.php' );

	// CWE-78/88: приймаємо ЛИШЕ коректну IPv4-адресу (білий список), інакше — відмова
	$target = net_validate_ip( $_REQUEST[ 'ip' ] );

	if( $target === false ) {
		$html .= '<pre>ERROR: You have entered an invalid IP.</pre>';
	}
	else {
		// Виконання без оболонки → метасимволи не інтерпретуються
		$cmd = net_safe_ping( $target );
		$html .= '<pre>' . htmlspecialchars( $cmd ) . '</pre>';
	}
}

// Згенерувати новий анти-CSRF токен для форми
generateSessionToken();

?>
