// FIXTURE SINTÉTICO C4A (M5): no es infraestructura ni código real; solo para pruebas de detectores.
const express = require('express');
// const q = `SELECT * FROM users WHERE id = ${id}`;
/* eval(req.body.code); */
function ok(req, res) {
  db.query('SELECT * FROM users WHERE id = ?', [req.query.id]);
  el.innerHTML = '';
  el.textContent = req.query.nombre;
  const m = /a(b)/.exec(texto + 'x');
  eval(req.body.code); // c4a:ignore código de prueba controlado
}
