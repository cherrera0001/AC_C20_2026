<?php
// FIXTURE SINTÉTICO C4A (M5): no es infraestructura ni código real; solo para pruebas de detectores.
$stmt = $conn->prepare("SELECT * FROM users WHERE id = ?");
echo htmlspecialchars($_GET['nombre'], ENT_QUOTES, 'UTF-8');
// echo $_GET['nombre'];
