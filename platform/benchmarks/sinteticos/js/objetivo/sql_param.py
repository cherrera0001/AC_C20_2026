def buscar(cur, request):
    uid = request.args["id"]
    cur.execute("SELECT * FROM t WHERE id = %s", (uid,))
