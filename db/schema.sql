-- Sonrisas — esquema de la base de datos.
-- Corre igual en PostgreSQL (producción, Neon en Vercel) y en SQLite (desarrollo local).
-- La API lo ejecuta al arrancar; cada sentencia es idempotente.

CREATE TABLE IF NOT EXISTS servicios (
  id            TEXT PRIMARY KEY,
  nombre        TEXT    NOT NULL,
  descripcion   TEXT    NOT NULL,
  duracion_min  INTEGER NOT NULL CHECK (duracion_min > 0),
  precio_mxn    INTEGER NOT NULL CHECK (precio_mxn >= 0),
  orden         INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS dentistas (
  id                 TEXT PRIMARY KEY,
  nombre             TEXT    NOT NULL,
  especialidad       TEXT    NOT NULL,
  bio                TEXT    NOT NULL,
  anios_experiencia  INTEGER NOT NULL,
  orden              INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS citas (
  id           TEXT PRIMARY KEY,
  servicio_id  TEXT NOT NULL REFERENCES servicios (id),
  fecha        DATE NOT NULL,
  hora         TEXT NOT NULL,
  nombre       TEXT NOT NULL,
  telefono     TEXT NOT NULL,
  email        TEXT NOT NULL DEFAULT '',
  nota         TEXT NOT NULL DEFAULT '',
  estado       TEXT NOT NULL DEFAULT 'confirmada' CHECK (estado IN ('confirmada', 'cancelada')),
  creada       TIMESTAMP NOT NULL
);

-- Una hora solo puede tener una cita confirmada: la base de datos rechaza la segunda reserva,
-- así dos personas que pulsan "Confirmar" a la vez no pueden quedarse la misma hora.
CREATE UNIQUE INDEX IF NOT EXISTS citas_una_por_hora
  ON citas (fecha, hora) WHERE estado = 'confirmada';

CREATE INDEX IF NOT EXISTS citas_por_fecha ON citas (fecha);
