<?php
// FIXTURE SINTÉTICO C4A (M5): no es infraestructura ni código real; solo para pruebas de detectores.
$sql = "SELECT * FROM users WHERE id = " . $_GET['id'];
mysqli_query($conn, $sql);
echo $_GET['nombre'];
