"""Servidor local de Sonrisas.  Uso:  python3 server.py   (puerto 3000)

La lógica vive en api/index.py, que es lo mismo que corre en Vercel.
En local las citas se guardan en data/citas.json.
"""

import os
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

from api.index import ADMIN_CLAVE, application


class Servidor(ThreadingMixIn, WSGIServer):
    daemon_threads = True


class Registro(WSGIRequestHandler):
    def log_message(self, fmt, *args):
        print(f"{self.command} {self.path} → {args[1] if len(args) > 1 else ''}")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "3000"))
    print(f"Sonrisas en http://localhost:{port}")
    print(f"Panel de citas: http://localhost:{port}/admin  ·  clave: {ADMIN_CLAVE}", flush=True)
    make_server("127.0.0.1", port, application, server_class=Servidor, handler_class=Registro).serve_forever()
