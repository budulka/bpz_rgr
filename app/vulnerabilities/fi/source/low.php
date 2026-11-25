<?php
/*
 * РГР варіант 23 — ВИПРАВЛЕНО (було: $file = $_GET['page']; include($file) без перевірки — LFI/RFI).
 * CWE-98/CWE-22: білий список дозволених сторінок; шлях від користувача не використовується.
 * Підхід узято з авторського impossible.php (посилання — звіт, Розділ 4).
 */

// Бажана сторінка
$file = $_GET[ 'page' ];

// Дозволені лише ці файли (білий список) — ніяких довільних шляхів від користувача
$configFileNames = array(
	'include.php',
	'file1.php',
	'file2.php',
	'file3.php',
);

if( !in_array( $file, $configFileNames, true ) ) {
	echo "ERROR: File not found!";
	exit;
}

?>
