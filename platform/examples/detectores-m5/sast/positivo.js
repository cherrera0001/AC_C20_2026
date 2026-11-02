// FIXTURE SINTÉTICO C4A (M5): no es infraestructura ni código real; solo para pruebas de detectores.
const { exec } = require('child_process');
const express = require('express');
const app = express();

app.get('/u', (req, res) => {
  const q = `SELECT * FROM users WHERE id = ${req.query.id}`;
  db.query(q);
  exec(`ls ${req.query.dir}`);
  eval(req.body.code);
  document.getElementById('x').innerHTML = req.query.nombre;
});
