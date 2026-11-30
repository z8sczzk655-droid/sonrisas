"""Sonrisas — API de citas (WSGI, sin dependencias).

En Vercel corre como función serverless y guarda las citas en Upstash Redis
(variables KV_REST_API_URL / KV_REST_API_TOKEN que crea la integración de Vercel).
En local, sin esas variables, guarda en data/citas.json.
"""

import hmac
import json
import os
import re
import secrets
import threading
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, unquote
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent.parent
PUBLIC_DIR = RAIZ / "public"
DATA_DIR = RAIZ / "data"

EN_VERCEL = bool(os.environ.get("VERCEL"))
ZONA = ZoneInfo(os.environ.get("ZONA_HORARIA", "America/Mexico_City"))

# ─── Configuración de la clínica (EDITAR con los datos reales) ───────────────
CLINICA = {
    "servicios": [
        {"id": "valoracion", "nombre": "Valoración general", "descripcion": "Revisión completa y plan de tratamiento."},
        {"id": "limpieza", "nombre": "Limpieza dental", "descripcion": "Profilaxis y eliminación de sarro."},
        {"id": "ortodoncia", "nombre": "Ortodoncia", "descripcion": "Brackets y alineadores transparentes."},
        {"id": "blanqueamiento", "nombre": "Blanqueamiento", "descripcion": "Aclarado del esmalte supervisado."},
        {"id": "endodoncia", "nombre": "Endodoncia", "descripcion": "Tratamiento de conductos."},
        {"id": "urgencia", "nombre": "Urgencia dental", "descripcion": "Dolor, golpes o piezas rotas."},
    ],
    # Horario de EJEMPLO. 0 = domingo … 6 = sábado. None = cerrado.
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
# ─────────────────────────────────────────────────────────────────────────────


class SinAlmacen(Exception):
    pass


# ─── Almacenamiento ─────────────────────────────────────────────────────────
# Modelo: hash "citas" (id → JSON de la cita) y hash "dia:<fecha>" (hora → id).
# Reservar = HSETNX en el día, que es atómico: dos pacientes no pueden quedarse la misma hora.

class Redis:
    def __init__(self, url, token):
        self.url, self.token = url.rstrip("/"), token

    def cmd(self, *args):
        req = Request(self.url, data=json.dumps(args).encode(), method="POST",
                      headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"})
        with urlopen(req, timeout=8) as r:
            resp = json.loads(r.read())
        if "error" in resp:
            raise RuntimeError(resp["error"])
        return resp["result"]

    def ocupadas(self, fecha):
        return set(self.cmd("HKEYS", f"dia:{fecha}") or [])

    def reservar(self, cita):
        if not self.cmd("HSETNX", f"dia:{cita['fecha']}", cita["hora"], cita["id"]):
            return False
        self.cmd("HSET", "citas", cita["id"], json.dumps(cita, ensure_ascii=False))
        return True

    def todas(self):
        plano = self.cmd("HGETALL", "citas") or []
        return [json.loads(v) for v in plano[1::2]]

    def cancelar(self, id_):
        crudo = self.cmd("HGET", "citas", id_)
        if not crudo:
            return None
        cita = json.loads(crudo)
        cita["estado"] = "cancelada"
        self.cmd("HSET", "citas", id_, json.dumps(cita, ensure_ascii=False))
        if self.cmd("HGET", f"dia:{cita['fecha']}", cita["hora"]) == id_:
            self.cmd("HDEL", f"dia:{cita['fecha']}", cita["hora"])
        return cita


class Archivo:
    """Para desarrollo local: data/citas.json."""
    lock = threading.Lock()
    ruta = DATA_DIR / "citas.json"

    def _leer(self):
        try:
            return json.loads(self.ruta.read_text("utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _guardar(self, citas):
        DATA_DIR.mkdir(exist_ok=True)
        tmp = self.ruta.with_suffix(".tmp")
        tmp.write_text(json.dumps(citas, ensure_ascii=False, indent=2), "utf-8")
        tmp.replace(self.ruta)

    def ocupadas(self, fecha):
        return {c["hora"] for c in self._leer() if c["fecha"] == fecha and c.get("estado") != "cancelada"}

    def reservar(self, cita):
        with self.lock:
            citas = self._leer()
            if any(c["fecha"] == cita["fecha"] and c["hora"] == cita["hora"] and c.get("estado") != "cancelada" for c in citas):
                return False
            citas.append(cita)
            self._guardar(citas)
            return True

    def todas(self):
        return self._leer()

    def cancelar(self, id_):
        with self.lock:
            citas = self._leer()
            cita = next((c for c in citas if c["id"] == id_), None)
            if cita:
                cita["estado"] = "cancelada"
                self._guardar(citas)
            return cita


def crear_almacen():
    url = os.environ.get("KV_REST_API_URL") or os.environ.get("UPSTASH_REDIS_REST_URL")
    token = os.environ.get("KV_REST_API_TOKEN") or os.environ.get("UPSTASH_REDIS_REST_TOKEN")
    if url and token:
        return Redis(url, token)
    return None if EN_VERCEL else Archivo()


ALMACEN = crear_almacen()


def almacen():
    if ALMACEN is None:
        raise SinAlmacen()
    return ALMACEN


def clave_admin():
    if os.environ.get("ADMIN_CLAVE"):
        return os.environ["ADMIN_CLAVE"]
    if EN_VERCEL:
        return None  # en Vercel la clave tiene que venir de las variables de entorno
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


def horas_del_dia(fecha_str):
    """Horas del horario para ese día que aún no han pasado (sin mirar reservas)."""
    d = parse_fecha(fecha_str)
    if not d:
        return []
    momento = ahora()
    hoy = momento.date()
    if d < hoy or d > hoy + timedelta(days=CLINICA["diasAdelante"]):
        return []
    rango = CLINICA["horario"][dia_semana(d)]
    if not rango:
        return []
    min_ahora = momento.hour * 60 + momento.minute + 60 if d == hoy else -1  # 1 h de margen hoy
    horas, dur = [], CLINICA["duracionMin"]
    t = a_min(rango[0])
    while t + dur <= a_min(rango[1]):
        if t > min_ahora:
            horas.append(f"{t // 60:02d}:{t % 60:02d}")
        t += dur
    return horas


def horas_libres(fecha_str):
    horas = horas_del_dia(fecha_str)
    if not horas:
        return []
    ocupadas = almacen().ocupadas(fecha_str)
    return [h for h in horas if h not in ocupadas]


def proxima_hora():
    d = ahora().date()
    for _ in range(CLINICA["diasAdelante"] + 1):
        libres = horas_libres(d.isoformat())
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
    if not any(s["id"] == cita["servicio"] for s in CLINICA["servicios"]):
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
    if not ADMIN_CLAVE:
        return False
    clave = environ.get("HTTP_X_ADMIN_CLAVE", "")
    return hmac.compare_digest(clave.encode(), ADMIN_CLAVE.encode())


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


def rutas(environ, start):
    metodo = environ["REQUEST_METHOD"]
    ruta = environ.get("PATH_INFO", "/") or "/"
    query = parse_qs(environ.get("QUERY_STRING", ""))
    if "__ruta" in query:  # en Vercel, vercel.json reescribe /api/<ruta> a /api/index?__ruta=<ruta>
        ruta = "/api/" + query["__ruta"][0].strip("/")

    if metodo == "GET":
        if ruta == "/api/clinica":
            try:
                proxima = proxima_hora()
            except SinAlmacen:
                proxima = None
            return json_resp(start, 200, {**CLINICA, "proxima": proxima, "hoy": ahora().date().isoformat()})
        if ruta == "/api/disponibilidad":
            fecha = query.get("fecha", [""])[0]
            return json_resp(start, 200, {"fecha": fecha, "horas": horas_libres(fecha)})
        if ruta == "/api/citas":
            if not es_admin(environ):
                return json_resp(start, 401, {"error": "Clave incorrecta"})
            citas = sorted(almacen().todas(), key=lambda c: c["fecha"] + c["hora"])
            return json_resp(start, 200, {"citas": citas, "servicios": CLINICA["servicios"]})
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
                     "creada": ahora().isoformat(timespec="seconds")}
            if not almacen().reservar(nueva):
                return json_resp(start, 409, {"errores": {"hora": "Esa hora acaba de ocuparse. Elige otra."}})
            return json_resp(start, 201, {"cita": nueva})

        m = re.fullmatch(r"/api/citas/([\w-]+)/cancelar", ruta)
        if m:
            if not es_admin(environ):
                return json_resp(start, 401, {"error": "Clave incorrecta"})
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
    except Exception as e:  # p. ej. Redis no responde
        print("Error:", repr(e))
        return json_resp(start, 500, {"error": "No pudimos completar la operación. Intenta de nuevo."})


app = application  # nombre que busca Vercel
