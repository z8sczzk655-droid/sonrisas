# Sonrisas — landing de citas

Landing de una página para la clínica dental Sonrisas. Los pacientes agendan una cita, la cita
queda guardada y la clínica la ve en `/admin`.

## Arrancar en local

```bash
python3 server.py
```

- Sitio: http://localhost:3000
- Panel: http://localhost:3000/admin. La clave aparece en la terminal y se guarda en
  `data/admin_clave.txt`.
- En local, las citas se guardan en `data/citas.json`. Solo hace falta Python 3.

## En Vercel

- `public/`: la página. Vercel la sirve tal cual (`vercel.json` → `outputDirectory`).
- `api/index.py`: la API de citas, como función de Python.
- **Base de datos:** Upstash Redis, que se crea en Vercel → Storage → *Upstash for Redis* y
  se conecta al proyecto. La integración crea `KV_REST_API_URL` y `KV_REST_API_TOKEN`.
- **Variables de entorno:**
  - `ADMIN_CLAVE`: obligatoria; es la clave del panel `/admin`.
  - `ZONA_HORARIA`: opcional; por defecto `America/Mexico_City`.
- Sin base de datos, la API responde 503 en lugar de perder citas.

## Qué editar

- **Servicios, horario y duración de las citas:** el bloque `CLINICA` en `api/index.py`.
  El horario actual es de ejemplo.
- **Datos de contacto:** busca los textos entre corchetes `[...]` en `public/index.html`.
- **Diseño:** `DESIGN.md` y las variables de `public/styles.css`.
