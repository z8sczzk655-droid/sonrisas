# Sonrisas — agenda de citas con PostgreSQL (proyecto de portafolio)

Landing de una **clínica dental ficticia** donde cualquiera puede agendar una cita y verla
aparecer en el panel de la clínica. La página, la API y la base de datos son reales; la clínica,
el equipo, los pacientes y los testimonios son inventados.

- **Sitio:** agenda una cita en 3 pasos; solo se ofrecen horas libres.
- **Panel `/admin`:** botón **"Entrar como demo"** (sin clave), estadísticas calculadas con SQL,
  búsqueda, cancelación de citas y botón **"Restablecer demo"** para volver a los datos de ejemplo.

## Stack

| Capa | Tecnología |
|---|---|
| Frontend | HTML, CSS y JavaScript sin frameworks |
| API | Python (WSGI), una función serverless en Vercel |
| Base de datos | PostgreSQL (Neon) en producción · SQLite en local, con el mismo esquema |
| Hosting | Vercel |

## Base de datos

El esquema está en [`db/schema.sql`](db/schema.sql): tablas `servicios`, `dentistas` y `citas`.

Lo más interesante:

- **Sin reservas dobles:** un índice único parcial
  `ON citas (fecha, hora) WHERE estado = 'confirmada'` hace que la propia base de datos rechace
  la segunda reserva de una misma hora, aunque dos personas confirmen a la vez. La API traduce
  ese rechazo en un 409 y la página pide elegir otra hora.
- **Estadísticas con SQL:** el panel usa agregaciones (`SUM(CASE …)`, `LEFT JOIN … GROUP BY`) para
  citas por servicio, por día y el ingreso estimado.
- **Datos ficticios:** [`api/_demo.py`](api/_demo.py) genera ~40 citas alrededor de la fecha de hoy
  con una semilla fija. Se cargan solas la primera vez y con "Restablecer demo".

## Arrancar en local

```bash
python3 server.py
```

- Sitio: http://localhost:3000 · Panel: http://localhost:3000/admin
- Sin configurar nada usa SQLite (`data/sonrisas.db`). Solo hace falta Python 3.
- Para probar contra PostgreSQL: `pip install "psycopg[binary]"` y
  `DATABASE_URL=postgres://… python3 server.py`.

## API

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/clinica` | Servicios, equipo, horario y próxima hora libre |
| GET | `/api/disponibilidad?fecha=AAAA-MM-DD` | Horas libres de un día |
| POST | `/api/citas` | Crear una cita |
| GET | `/api/citas` | Todas las citas (panel) |
| GET | `/api/estadisticas` | Métricas del panel |
| POST | `/api/citas/:id/cancelar` | Cancelar una cita (panel) |
| POST | `/api/demo/restablecer` | Volver a los datos de ejemplo (panel) |

Las rutas del panel piden la cabecera `x-admin-clave`; la clave pública de la demo es `demo`.

## En Vercel

1. Vercel → Storage → **Neon (Postgres)** → conectar al proyecto. Crea `DATABASE_URL`.
2. Variables opcionales: `ADMIN_CLAVE` (una clave privada además de la demo) y `ZONA_HORARIA`
   (por defecto `America/Mexico_City`).
3. Desplegar. En la primera petición se crean las tablas y se cargan los datos de ejemplo.

Sin base de datos, la página sigue mostrando servicios y equipo y la API de citas responde 503.

## Qué editar

- **Servicios, equipo y citas de ejemplo:** `api/_demo.py`. Pulsa "Restablecer demo" para aplicarlos.
- **Horario y duración de las citas:** el bloque `CLINICA` en `api/index.py`.
- **Tu nombre y enlaces:** busca `[Tu nombre]`, `[GitHub]` y `[LinkedIn]` en `public/index.html`.
- **Diseño:** `DESIGN.md` y las variables de `public/styles.css`.
