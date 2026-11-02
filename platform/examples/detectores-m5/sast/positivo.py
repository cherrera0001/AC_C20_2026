# FIXTURE SINTÉTICO C4A (M5): no es infraestructura ni código real; solo para pruebas de detectores.
import yaml
from flask import Flask, request

app = Flask(__name__)


def buscar(cur):
    cur.execute(f"SELECT * FROM users WHERE name = '{request.args['n']}'")
    datos = yaml.load(request.data)
    return datos


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)
