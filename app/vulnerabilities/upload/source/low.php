<?php
/*
 * РГР варіант 23 — ВИПРАВЛЕНО (було: move_uploaded_file за ім'ям від користувача, без перевірки типу — webshell).
 * CWE-434 Unrestricted Upload of File with Dangerous Type.
 * Захист: (1) перевірка ТИПУ ЗА ВМІСТОМ (getimagesize) — лише реальні зображення;
 *         (2) білий список MIME → фіксоване безпечне розширення;
 *         (3) випадкове ім'я файлу (не контролюється користувачем).
 * Додатково (захист у глибину, див. Розділ 5 звіту): заборона виконання PHP у hackable/uploads/
 * засобами Apache. Тут — мінімально достатнє виправлення на рівні коду.
 */

if( isset( $_POST[ 'Upload' ] ) ) {
	$uploads_dir = DVWA_WEB_PAGE_TO_ROOT . 'hackable/uploads/';

	$tmp_name = $_FILES[ 'uploaded' ][ 'tmp_name' ];

	// (1) Тип за ВМІСТОМ, а не за розширенням чи Content-Type від клієнта
	$info = @getimagesize( $tmp_name );

	// (2) Білий список дозволених типів зображень → безпечне розширення
	$allowed = array(
		IMAGETYPE_JPEG => 'jpg',
		IMAGETYPE_PNG  => 'png',
		IMAGETYPE_GIF  => 'gif',
	);

	if( $info === false || !isset( $allowed[ $info[2] ] ) ) {
		$html .= '<pre>Your image was not uploaded. We can only accept JPEG, PNG or GIF images.</pre>';
	}
	else {
		// (3) Випадкове ім'я + фіксоване безпечне розширення (унеможливлює .php)
		$ext = $allowed[ $info[2] ];
		$safe_name = bin2hex( random_bytes( 16 ) ) . '.' . $ext;
		$target_path = $uploads_dir . $safe_name;

		if( !move_uploaded_file( $tmp_name, $target_path ) ) {
			$html .= '<pre>Your image was not uploaded.</pre>';
		}
		else {
			$html .= "<pre>{$target_path} succesfully uploaded!</pre>";
		}
	}
}

?>
