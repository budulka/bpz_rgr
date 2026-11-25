<?php
/*
 * РГР варіант 23 — ВИПРАВЛЕНО (було: "... WHERE user_id = '$id'" — конкатенація → SQLi).
 * CWE-89 SQL Injection. Захист: ПІДГОТОВЛЕНІ ЗАПИТИ з параметрами (prepared statements),
 * дані ніколи не стають частиною тексту SQL. Підхід узгоджено з авторським impossible.php (PDO);
 * тут використано mysqli prepared statements відповідно до наявного з'єднання модуля.
 * (Окремо: зберігання паролів MD5 — CWE-916 — розглянуто в рекомендаціях, Розділ 5 звіту.)
 */

if( isset( $_REQUEST[ 'Submit' ] ) ) {
	// Get input
	$id = $_REQUEST[ 'id' ];

	switch ($_DVWA['SQLI_DB']) {
		case MYSQL:
			$con = $GLOBALS["___mysqli_ston"];
			$stmt = mysqli_prepare( $con, "SELECT first_name, last_name FROM users WHERE user_id = ?" );
			if( $stmt === false ) {
				die( '<pre>' . mysqli_error( $con ) . '</pre>' );
			}
			mysqli_stmt_bind_param( $stmt, "s", $id );
			mysqli_stmt_execute( $stmt );
			$result = mysqli_stmt_get_result( $stmt );

			while( $row = mysqli_fetch_assoc( $result ) ) {
				$first = $row["first_name"];
				$last  = $row["last_name"];
				$html .= "<pre>ID: " . htmlspecialchars( $id ) . "<br />First name: {$first}<br />Surname: {$last}</pre>";
			}

			mysqli_stmt_close( $stmt );
			mysqli_close( $con );
			break;
		case SQLITE:
			global $sqlite_db_connection;

			$stmt = $sqlite_db_connection->prepare( 'SELECT first_name, last_name FROM users WHERE user_id = :id' );
			$stmt->bindValue( ':id', $id, SQLITE3_TEXT );
			$results = $stmt->execute();
			if ($results) {
				while ($row = $results->fetchArray()) {
					$first = $row["first_name"];
					$last  = $row["last_name"];
					$html .= "<pre>ID: " . htmlspecialchars( $id ) . "<br />First name: {$first}<br />Surname: {$last}</pre>";
				}
			}
			break;
	}
}

?>
