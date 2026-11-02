# FIXTURE SINTÉTICO C4A (M5): no es infraestructura ni código real; solo para pruebas de detectores.
import yaml
from flask import request


def buscar(cur):
    # cur.execute(f"SELECT * FROM users WHERE name = '{x}'")
    cur.execute("SELECT * FROM users WHERE name = %s", (request.args["n"],))
    return yaml.safe_load(request.data) or yaml.load(request.data, Loader=yaml.SafeLoader)
