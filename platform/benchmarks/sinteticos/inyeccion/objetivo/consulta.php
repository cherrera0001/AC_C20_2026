<?php
$id = $_GET['id'];
$r = mysql_query("SELECT * FROM users WHERE id = " . $id);
