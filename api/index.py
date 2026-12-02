"""Sonrisas — API de citas (WSGI).

Proyecto de portafolio: una clínica dental ficticia con agenda en línea.
Base de datos SQL: PostgreSQL en Vercel (variable DATABASE_URL, la crea la integración de Neon)
y SQLite en local cuando no hay DATABASE_URL. El esquema está en db/schema.sql y es el mismo para
los dos motores.
"""

import hmac
import json
import os
import re
import secrets
import sqlite3
import sys
import threading
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, unquote
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _demo as demo  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
PUBLIC_DIR = RAIZ / "public"
DATA_DIR = RAIZ / "data"
SCHEMA = RAIZ / "db" / "schema.sql"

EN_VERCEL = bool(os.environ.get("VERCEL"))
ZONA = ZoneInfo(os.environ.get("ZONA_HORARIA", "America/Mexico_City"))
DB_URL = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
DEMO_CLAVE = "demo"  # clave pública del botón "Entrar como demo"

# ─── Configuración de la clínica ────────────────────────────────────────────
# Los servicios y el equipo viven en la base de datos (se cargan desde api/_demo.py).
CLINICA = {
    # 0 = domingo … 6 = sábado. None = cerrado.
    "horario": {
        0: None,
        1: ["09:00", "19:00"],
        2: ["09:00", "19:00"],
        3: ["09:00", "19:00"],
        4: ["09:00", "19:00"],
        5: ["09:00", "19:00"],
        6: ["09:00", "14:00"],
    },
    "duracionMin": 30,
    "diasAdelante": 60,
}
IDS_SERVICIO = {s["id"] for s in demo.SERVICIOS}
# ─────────────────────────────────────────────────────────────────────────────


class SinAlmacen(Exception):
    pass


# ─── Base de datos ──────────────────────────────────────────────────────────

# SQLite guarda fechas como texto ISO; lo hacemos explícito (el adaptador por defecto está obsoleto).
sqlite3.register_adapter(date, lambda d: d.isoformat())
sqlite3.register_adapter(datetime, lambda d: d.isoformat(timespec="seconds"))


class Sesion:
    """Una conexión abierta. Las consultas se escriben con "?" y se traducen a "%s" en Postgres."""

    def __init__(self, con, pg):
        self.con, self.pg = con, pg

    def _sql(self, sql):
        return sql.replace("?", "%s") if self.pg else sql

    def q(self, sql, params=()):
        return self.con.execute(self._sql(sql), params)

    def filas(self, sql, params=()):
        return self.q(sql, params).fetchall()

    def uno(self, sql, params=()):
        return self.q(sql, params).fetchone()

    def muchas(self, sql, lista):
        self.con.cursor().executemany(self._sql(sql), lista)


def texto_fecha(v):
    return v.isoformat(timespec="seconds") if isinstance(v, datetime) else str(v)


COLUMNAS_CITA = "id, servicio_id, fecha, hora, nombre, telefono, email, nota, estado, creada"


def fila_a_cita(f):
    c = dict(zip(["id", "servicio", "fecha", "hora", "nombre", "telefono", "email", "nota", "estado", "creada"], f))
    c["fecha"], c["creada"] = texto_fecha(c["fecha"]), texto_fecha(c["creada"])
    return c


class BaseSQL:
    def __init__(self, url=None, ruta=None):
        self.url, self.ruta, self.pg = url, ruta, bool(url)
        if self.pg:
            import psycopg  # solo hace falta en producción (requirements.txt)
            self._psycopg = psycopg
            self.Integridad = psycopg.IntegrityError
        else:
            self.Integridad = sqlite3.IntegrityError
        self.lista = False
        self.lock = threading.Lock()

    @contextmanager
    def sesion(self):
        if self.pg:
            # prepare_threshold=None: sin sentencias preparadas, compatible con el pooler de Neon.
            con = self._psycopg.connect(self.url, connect_timeout=8, prepare_threshold=None)
        else:
            DATA_DIR.mkdir(exist_ok=True)
            con = sqlite3.connect(self.ruta, timeout=10)
            con.execute("PRAGMA foreign_keys = ON")
        try:
            yield Sesion(con, self.pg)
            con.commit()
        except BaseException:
            con.rollback()
            raise
        finally:
            con.close()

    def preparar(self):
        """Crea las tablas y carga la demo la primera vez. Una vez por proceso."""
        if self.lista:
            return
        with self.lock:
            if self.lista:
                return
            sentencias = "\n".join(l for l in SCHEMA.read_text("utf-8").splitlines() if not l.strip().startswith("--"))
            with self.sesion() as s:
                for sql in filter(str.strip, sentencias.split(";")):
                    s.q(sql)
                if s.uno("SELECT COUNT(*) FROM servicios")[0] == 0:
                    self._sembrar(s)
            self.lista = True

    def _sembrar(self, s):
        s.q("DELETE FROM citas")
        s.q("DELETE FROM servicios")
        s.q("DELETE FROM dentistas")
        s.muchas("INSERT INTO servicios (id, nombre, descripcion, duracion_min, precio_mxn, orden) VALUES (?, ?, ?, ?, ?, ?)",
                 [(x["id"], x["nombre"], x["descripcion"], x["duracion_min"], x["precio_mxn"], i) for i, x in enumerate(demo.SERVICIOS)])
        s.muchas("INSERT INTO dentistas (id, nombre, especialidad, bio, anios_experiencia, orden) VALUES (?, ?, ?, ?, ?, ?)",
                 [(x["id"], x["nombre"], x["especialidad"], x["bio"], x["anios_experiencia"], i) for i, x in enumerate(demo.DENTISTAS)])
        momento = ahora()
        citas = demo.generar_citas(momento.date(), horas_horario, momento)
        s.muchas(f"INSERT INTO citas ({COLUMNAS_CITA}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                 [(c["id"], c["servicio"], date.fromisoformat(c["fecha"]), c["hora"], c["nombre"], c["telefono"],
                   c["email"], c["nota"], c["estado"], datetime.fromisoformat(c["creada"])) for c in citas])

    # ── Consultas ──

    def publico(self, desde, hasta):
        """Todo lo que necesita la página en una sola conexión."""
        with self.sesion() as s:
            servicios = [dict(zip(["id", "nombre", "descripcion", "duracion_min", "precio_mxn"], f)) for f in s.filas(
                "SELECT id, nombre, descripcion, duracion_min, precio_mxn FROM servicios ORDER BY orden")]
            dentistas = [dict(zip(["id", "nombre", "especialidad", "bio", "anios_experiencia"], f)) for f in s.filas(
                "SELECT id, nombre, especialidad, bio, anios_experiencia FROM dentistas ORDER BY orden")]
            ocupadas = {(texto_fecha(f), h) for f, h in s.filas(
                "SELECT fecha, hora FROM citas WHERE estado = 'confirmada' AND fecha BETWEEN ? AND ?", (desde, hasta))}
        return servicios, dentistas, ocupadas

    def ocupadas(self, fecha):
        with self.sesion() as s:
            return {h for (h,) in s.filas("SELECT hora FROM citas WHERE fecha = ? AND estado = 'confirmada'", (fecha,))}

    def reservar(self, cita):
        try:
            with self.sesion() as s:
                s.q(f"INSERT INTO citas ({COLUMNAS_CITA}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (cita["id"], cita["servicio"], date.fromisoformat(cita["fecha"]), cita["hora"], cita["nombre"],
                     cita["telefono"], cita["email"], cita["nota"], cita["estado"], datetime.fromisoformat(cita["creada"])))
            return True
        except self.Integridad:  # el índice citas_una_por_hora rechazó la reserva
            return False

    def panel(self):
        with self.sesion() as s:
            citas = [fila_a_cita(f) for f in s.filas(f"SELECT {COLUMNAS_CITA} FROM citas ORDER BY fecha, hora")]
            servicios = [{"id": i, "nombre": n} for i, n in s.filas("SELECT id, nombre FROM servicios ORDER BY orden")]
        return citas, servicios

    def cancelar(self, id_):
        with self.sesion() as s:
            s.q("UPDATE citas SET estado = 'cancelada' WHERE id = ?", (id_,))
            f = s.uno(f"SELECT {COLUMNAS_CITA} FROM citas WHERE id = ?", (id_,))
        return fila_a_cita(f) if f else None

    def estadisticas(self, hoy):
        semana = hoy + timedelta(days=6)
        with self.sesion() as s:
            hoy_n, proximas, canceladas, total = s.uno(SQL_RESUMEN, (hoy, hoy))
            ingresos = s.uno(SQL_INGRESOS, (hoy,))[0]
            por_servicio = [{"nombre": n, "citas": c} for n, c in s.filas(SQL_POR_SERVICIO)]
            por_dia = {texto_fecha(f): c for f, c in s.filas(SQL_POR_DIA, (hoy, semana))}
        dias = [(hoy + timedelta(days=i)).isoformat() for i in range(7)]
        return {
            "hoy": int(hoy_n or 0), "proximas": int(proximas or 0), "canceladas": int(canceladas or 0),
            "total": int(total or 0), "ingresosProximosMxn": int(ingresos or 0),
            "porServicio": por_servicio,
            "porDia": [{"fecha": d, "citas": int(por_dia.get(d, 0))} for d in dias],
            "motor": "PostgreSQL" if self.pg else "SQLite",
            "sql": SQL_POR_SERVICIO.strip(),
        }

    def restablecer(self):
        with self.sesion() as s:
            self._sembrar(s)


SQL_RESUMEN = """
SELECT
  COALESCE(SUM(CASE WHEN estado = 'confirmada' AND fecha = ? THEN 1 ELSE 0 END), 0),
  COALESCE(SUM(CASE WHEN estado = 'confirmada' AND fecha >= ? THEN 1 ELSE 0 END), 0),
  COALESCE(SUM(CASE WHEN estado = 'cancelada' THEN 1 ELSE 0 END), 0),
  COUNT(*)
FROM citas
"""
SQL_INGRESOS = """
SELECT COALESCE(SUM(s.precio_mxn), 0)
FROM citas c JOIN servicios s ON s.id = c.servicio_id
WHERE c.estado = 'confirmada' AND c.fecha >= ?
"""
SQL_POR_SERVICIO = """
SELECT s.nombre, COUNT(c.id) AS citas
FROM servicios s
LEFT JOIN citas c ON c.servicio_id = s.id AND c.estado = 'confirmada'
GROUP BY s.id, s.nombre, s.orden
ORDER BY citas DESC, s.orden
"""
SQL_POR_DIA = """
SELECT fecha, COUNT(*) FROM citas
WHERE estado = 'confirmada' AND fecha BETWEEN ? AND ?
GROUP BY fecha
"""


def crear_almacen():
    if DB_URL:
        return BaseSQL(url=DB_URL)
    return None if EN_VERCEL else BaseSQL(ruta=DATA_DIR / "sonrisas.db")


ALMACEN = crear_almacen()


def almacen():
    if ALMACEN is None:
        raise SinAlmacen()
    ALMACEN.preparar()
    return ALMACEN


def clave_admin():
    if os.environ.get("ADMIN_CLAVE"):
        return os.environ["ADMIN_CLAVE"]
    if EN_VERCEL:
        return None  # en Vercel solo funciona el acceso demo, salvo que definas ADMIN_CLAVE
    archivo = DATA_DIR / "admin_clave.txt"
    DATA_DIR.mkdir(exist_ok=True)
    if not archivo.exists():
        archivo.write_text(secrets.token_urlsafe(9))
    return archivo.read_text().strip()


ADMIN_CLAVE = clave_admin()


# ─── Lógica de horarios ─────────────────────────────────────────────────────

def ahora():
    return datetime.now(ZONA)


def a_min(hhmm):
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m


def parse_fecha(s):
    if not isinstance(s, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return None
    try:
        return date.fromisoformat(s)
    except ValueError:
        return None


def dia_semana(d):  # 0 = domingo, como en JavaScript
    return (d.weekday() + 1) % 7


def horas_horario(d):
    """Todas las horas de cita del horario de ese día."""
    rango = CLINICA["horario"][dia_semana(d)]
    if not rango:
        return []
    horas, dur, t = [], CLINICA["duracionMin"], a_min(rango[0])
    while t + dur <= a_min(rango[1]):
        horas.append(f"{t // 60:02d}:{t % 60:02d}")
        t += dur
    return horas


def horas_del_dia(fecha_str):
    """Horas del horario para ese día que aún no han pasado (sin mirar reservas)."""
    d = parse_fecha(fecha_str)
    if not d:
        return []
    momento = ahora()
    hoy = momento.date()
    if d < hoy or d > hoy + timedelta(days=CLINICA["diasAdelante"]):
        return []
    min_ahora = momento.hour * 60 + momento.minute + 60 if d == hoy else -1  # 1 h de margen hoy
    return [h for h in horas_horario(d) if a_min(h) > min_ahora]


def horas_libres(fecha_str):
    horas = horas_del_dia(fecha_str)
    if not horas:
        return []
    ocupadas = almacen().ocupadas(parse_fecha(fecha_str))
    return [h for h in horas if h not in ocupadas]


def proxima_hora(ocupadas):
    d = ahora().date()
    for _ in range(CLINICA["diasAdelante"] + 1):
        libres = [h for h in horas_del_dia(d.isoformat()) if (d.isoformat(), h) not in ocupadas]
        if libres:
            return {"fecha": d.isoformat(), "hora": libres[0]}
        d += timedelta(days=1)
    return None


def validar_cita(b):
    def txt(k, maximo):
        v = b.get(k)
        return v.strip()[:maximo] if isinstance(v, str) else ""

    cita = {
        "servicio": txt("servicio", 40), "fecha": txt("fecha", 10), "hora": txt("hora", 5),
        "nombre": txt("nombre", 80), "telefono": txt("telefono", 25),
        "email": txt("email", 120), "nota": txt("nota", 500),
    }
    e = {}
    if cita["servicio"] not in IDS_SERVICIO:
        e["servicio"] = "Elige un servicio."
    if not parse_fecha(cita["fecha"]):
        e["fecha"] = "Elige una fecha."
    if not re.fullmatch(r"\d{2}:\d{2}", cita["hora"]):
        e["hora"] = "Elige una hora."
    if len(cita["nombre"]) < 2:
        e["nombre"] = "Escribe tu nombre completo."
    if len(re.sub(r"\D", "", cita["telefono"])) < 7:
        e["telefono"] = "Escribe un teléfono válido."
    if cita["email"] and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", cita["email"]):
        e["email"] = "Revisa el correo."
    return cita, e


# ─── HTTP ───────────────────────────────────────────────────────────────────

TIPOS = {
    ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml",
    ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".ico": "image/x-icon",
}
ESTADOS = {200: "200 OK", 201: "201 Created", 400: "400 Bad Request", 401: "401 Unauthorized",
           404: "404 Not Found", 405: "405 Method Not Allowed", 409: "409 Conflict",
           500: "500 Internal Server Error", 503: "503 Service Unavailable"}
SEGURIDAD = [("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "same-origin"), ("X-Frame-Options", "DENY")]


def responder(start, status, cuerpo, tipo, extra=()):
    start(ESTADOS[status], [("Content-Type", tipo), ("Content-Length", str(len(cuerpo))), *SEGURIDAD, *extra])
    return [cuerpo]


def json_resp(start, status, data):
    cuerpo = json.dumps(data, ensure_ascii=False).encode("utf-8")
    return responder(start, status, cuerpo, "application/json; charset=utf-8", [("Cache-Control", "no-store")])


def leer_cuerpo(environ):
    n = int(environ.get("CONTENT_LENGTH") or 0)
    if n > 10_000:
        raise ValueError("demasiado grande")
    datos = json.loads(environ["wsgi.input"].read(n) or b"{}")
    if not isinstance(datos, dict):
        raise ValueError("JSON inválido")
    return datos


def es_admin(environ):
    clave = environ.get("HTTP_X_ADMIN_CLAVE", "").encode()
    if hmac.compare_digest(clave, DEMO_CLAVE.encode()):
        return True
    return bool(ADMIN_CLAVE) and hmac.compare_digest(clave, ADMIN_CLAVE.encode())


def estatico(start, ruta):
    """Solo en local: en Vercel los archivos de public/ los sirve la CDN."""
    if ruta == "/":
        ruta = "/index.html"
    elif ruta == "/admin":
        ruta = "/admin.html"
    archivo = (PUBLIC_DIR / ruta.lstrip("/")).resolve()
    if PUBLIC_DIR not in archivo.parents or not archivo.is_file():
        return responder(start, 404, "No encontrado".encode(), "text/plain; charset=utf-8")
    return responder(start, 200, archivo.read_bytes(), TIPOS.get(archivo.suffix, "application/octet-stream"),
                     [("Cache-Control", "no-cache")])


def info_clinica():
    hoy = ahora().date()
    try:
        servicios, dentistas, ocupadas = almacen().publico(hoy, hoy + timedelta(days=CLINICA["diasAdelante"]))
        proxima = proxima_hora(ocupadas)
    except SinAlmacen:  # sin base de datos la página sigue mostrando servicios y equipo
        servicios, dentistas, proxima = demo.SERVICIOS, demo.DENTISTAS, None
    return {**CLINICA, "servicios": servicios, "dentistas": dentistas, "proxima": proxima, "hoy": hoy.isoformat()}


def rutas(environ, start):
    metodo = environ["REQUEST_METHOD"]
    ruta = environ.get("PATH_INFO", "/") or "/"
    query = parse_qs(environ.get("QUERY_STRING", ""))
    if "__ruta" in query:  # en Vercel, vercel.json reescribe /api/<ruta> a /api/index?__ruta=<ruta>
        ruta = "/api/" + query["__ruta"][0].strip("/")
    no_autorizado = lambda: json_resp(start, 401, {"error": "Clave incorrecta"})  # noqa: E731

    if metodo == "GET":
        if ruta == "/api/clinica":
            return json_resp(start, 200, info_clinica())
        if ruta == "/api/disponibilidad":
            fecha = query.get("fecha", [""])[0]
            return json_resp(start, 200, {"fecha": fecha, "horas": horas_libres(fecha)})
        if ruta == "/api/citas":
            if not es_admin(environ):
                return no_autorizado()
            citas, servicios = almacen().panel()
            return json_resp(start, 200, {"citas": citas, "servicios": servicios})
        if ruta == "/api/estadisticas":
            if not es_admin(environ):
                return no_autorizado()
            return json_resp(start, 200, almacen().estadisticas(ahora().date()))
        if ruta.startswith("/api/"):
            return json_resp(start, 404, {"error": "No encontrado"})
        return estatico(start, unquote(ruta))

    if metodo == "POST":
        if ruta == "/api/citas":
            cita, errores = validar_cita(leer_cuerpo(environ))
            if errores:
                return json_resp(start, 400, {"errores": errores})
            if cita["hora"] not in horas_del_dia(cita["fecha"]):
                return json_resp(start, 409, {"errores": {"hora": "Esa hora ya no está disponible. Elige otra."}})
            nueva = {"id": str(uuid.uuid4()), **cita, "estado": "confirmada",
                     "creada": ahora().replace(tzinfo=None).isoformat(timespec="seconds")}
            if not almacen().reservar(nueva):
                return json_resp(start, 409, {"errores": {"hora": "Esa hora acaba de ocuparse. Elige otra."}})
            return json_resp(start, 201, {"cita": nueva})

        if ruta == "/api/demo/restablecer":
            if not es_admin(environ):
                return no_autorizado()
            almacen().restablecer()
            return json_resp(start, 200, {"ok": True})

        m = re.fullmatch(r"/api/citas/([\w-]+)/cancelar", ruta)
        if m:
            if not es_admin(environ):
                return no_autorizado()
            cita = almacen().cancelar(m.group(1))
            if not cita:
                return json_resp(start, 404, {"error": "No existe"})
            return json_resp(start, 200, {"cita": cita})
        return json_resp(start, 404, {"error": "No encontrado"})

    return json_resp(start, 405, {"error": "Método no permitido"})


def application(environ, start):
    try:
        return rutas(environ, start)
    except (ValueError, json.JSONDecodeError) as e:
        return json_resp(start, 400, {"error": str(e)})
    except SinAlmacen:
        return json_resp(start, 503, {"error": "La base de datos de citas no está configurada."})
    except Exception as e:  # p. ej. la base de datos no responde
        print("Error:", repr(e))
        return json_resp(start, 500, {"error": "No pudimos completar la operación. Intenta de nuevo."})


app = application  # nombre que busca Vercel
