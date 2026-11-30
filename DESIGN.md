# DESIGN.md — Sonrisas, clínica dental

Dirección: **calma clínica con calidez**. Mucho blanco, un solo color de acción
(verde azulado profundo), tipografía serif suave en títulos para que no se sienta
fría ni genérica. Sin degradados, sin vidrio, sin emojis. El formulario de cita es
el protagonista: todo lo demás lleva hacia él.

> Nota: esta dirección se decidió sin comparar sitios reales (UXKIN no está
> conectado). Se basa en las reglas del sistema y en el propósito del sitio.

## Color

| Token | Claro | Oscuro | Rol |
|---|---|---|---|
| `--bg` | `#FBFAF8` | `#121614` | Fondo de página |
| `--surface` | `#FFFFFF` | `#1A201E` | Tarjetas, formulario |
| `--surface-alt` | `#F2F0EC` | `#1F2624` | Bandas de sección alternas |
| `--border` | `#E4E1DB` | `#2E3734` | Bordes y divisores |
| `--text` | `#1C2321` | `#ECEFED` | Texto principal (15.6:1) |
| `--text-muted` | `#5B6562` | `#A3AEAA` | Texto secundario (5.9:1) |
| `--primary` | `#0E5E5A` | `#5CC2B8` | Botones, enlaces, foco |
| `--primary-hover` | `#0A4A47` | `#7AD3CA` | Hover de acción |
| `--on-primary` | `#FFFFFF` | `#0B1F1D` | Texto sobre primario |
| `--primary-soft` | `#E3F0EE` | `#173331` | Fondos de selección, badges |
| `--accent` | `#A9824A` | `#D7B783` | Detalle único (sonrisa del logo, números de paso; 3.5:1, solo texto grande) |
| `--success` | `#1F7A4D` | `#5BC48C` | Cita confirmada |
| `--warning` | `#9A6400` | `#E0A94A` | Avisos |
| `--error` | `#B3261E` | `#F2867E` | Errores de formulario |

El sitio sigue el modo del sistema (`prefers-color-scheme`).

## Tipografía

- **Títulos:** Fraunces (400 y 500), óptica suave, nunca en negrita pesada.
- **Texto e interfaz:** Figtree (400, 500, 600).
- Escala (px / interlineado): 13/1.4 · 15/1.5 · **17/1.6 (cuerpo)** · 20/1.45 ·
  26/1.3 · 34/1.2 · 46/1.1 · 60/1.05 (solo hero en escritorio).
- Línea de lectura máx. 65ch.

## Espaciado

Escala base 4: 4 · 8 · 12 · 16 · 24 · 32 · 48 · 64 · 96 · 128.
Secciones: 96px escritorio, 64px móvil. Ancho de contenido: 1120px, margen
lateral 20px en móvil.

## Forma y profundidad

- Radios: 8px (inputs, botones), 14px (tarjetas), 999px (chips de horario).
- Una sombra: `0 1px 2px rgb(0 0 0 / .04), 0 8px 24px rgb(16 40 38 / .06)`,
  solo para el formulario de cita. Lo demás usa bordes.

## Componentes

- **Botón primario:** fondo `--primary`, texto `--on-primary`, 48px de alto.
  Hover `--primary-hover`. Foco: anillo de 3px `--primary` con 2px de separación.
  Deshabilitado: 45% de opacidad, cursor normal.
- **Botón secundario:** borde 1px `--border`, texto `--text`; hover fondo `--surface-alt`.
- **Botón discreto:** solo texto `--primary`, subrayado al hover.
- **Enlaces:** `--primary`, subrayado de 1px con separación 3px.
- **Inputs:** 48px, borde `--border`, fondo `--surface`; foco con borde y anillo
  `--primary`; error con borde `--error` y mensaje debajo.
- **Chips de horario:** píldoras seleccionables; seleccionado = `--primary` relleno.
- **Tarjetas:** fondo `--surface`, borde, sin sombra.
- **Navegación:** barra fija discreta, logo a la izquierda, un solo botón
  "Agendar cita" a la derecha.
- **Pie:** dirección, teléfono, horario y enlaces legales en texto muted.

## Imagen e iconos

- Iconos: trazo de 1.5px estilo Lucide, dibujados en SVG en línea, color `--text-muted`
  o `--primary`.
- Fotos: reales de la clínica y del equipo cuando existan; mientras tanto,
  marcadores de posición claramente rotulados. Nada de fotos de stock de sonrisas
  perfectas.
