# DESIGN.md — Sonrisas, clínica dental (ficticia)

Dirección: **cálida y amigable**. Fondo crema, un color de acción terracota, apoyos en verde
salvia y amarillo girasol, formas redondeadas y una ilustración simple en el hero. Debe sentirse
como una clínica familiar donde no da miedo ir. El formulario de cita sigue siendo el protagonista.

> Nota: esta dirección se decidió sin comparar sitios reales (UXKIN no está conectado).

## Color

| Token | Claro | Oscuro | Rol |
|---|---|---|---|
| `--bg` | `#FFF8F1` | `#1C1613` | Fondo de página |
| `--surface` | `#FFFFFF` | `#271F1B` | Tarjetas, formulario |
| `--surface-alt` | `#FCEEE3` | `#2F2520` | Bandas de sección alternas |
| `--border` | `#EEDFD2` | `#43362E` | Bordes y divisores |
| `--text` | `#2B2320` | `#F6ECE4` | Texto principal (14.6:1) |
| `--text-muted` | `#6B5C54` | `#C4B3A8` | Texto secundario (6.1:1) |
| `--primary` | `#B8442B` | `#F2906F` | Botones, enlaces, foco (blanco encima: 5.4:1) |
| `--primary-hover` | `#9A3720` | `#F6AB91` | Hover de acción |
| `--on-primary` | `#FFFFFF` | `#2B130B` | Texto sobre primario |
| `--primary-soft` | `#FBE1D6` | `#4A2A20` | Etiquetas, iconos, números de paso |
| `--on-primary-soft` | `#8E321D` | `#F7B9A2` | Texto sobre `--primary-soft` |
| `--sage` / `--sage-soft` | `#476F51` / `#E2EEE3` | `#93C5A0` / `#263A2C` | Confianza: franja demo, viñetas, barras |
| `--sun` / `--sun-soft` | `#F4B740` / `#FDEFC8` | `#F6C35C` / `#3D3120` | Detalles: estrellas, números de paso (nunca texto) |
| `--peach` | `#F6C9B4` | `#5A3A2D` | Fondos decorativos (blob, avatares) |
| `--success` | `#2E7D4F` | `#6FCB95` | Cita confirmada |
| `--error` | `#B3261E` | `#F2867E` | Errores de formulario |

El sitio sigue el modo del sistema (`prefers-color-scheme`).

## Tipografía

- **Títulos:** Fraunces con eje `SOFT` 100 (letras redondeadas), peso 500. Las palabras clave del
  título van en cursiva y color primario (`<em>`).
- **Texto e interfaz:** Nunito (400, 600, 700, 800).
- Cuerpo 17px/1.6. h1 hasta 68px, h2 hasta 42px.

## Espaciado

Escala base 4: 4 · 8 · 12 · 16 · 24 · 32 · 48 · 64 · 96 · 128.
Secciones: 96px escritorio, 64px móvil. Ancho de contenido 1160px.

## Forma y profundidad

- Radios: 12px (inputs), 20px (tarjetas), 28px (formulario, cifras, mapa), píldora (botones, chips).
- Avatares con forma de blob orgánico.
- Sombra cálida solo en el formulario y las tarjetas flotantes del hero.
- Divisores punteados dentro de tarjetas; separadores de sección en forma de ola.

## Componentes

- **Botón primario:** píldora terracota de 50px, texto blanco, sombra suave del mismo tono.
- **Botón secundario:** píldora blanca con borde.
- **Eyebrow:** píldora `--primary-soft` sobre cada título de sección.
- **Tarjetas de servicio:** icono en cuadrado redondeado (alternando terracota, salvia y girasol),
  duración y precio al pie.
- **Equipo:** avatar blob con iniciales, especialidad en primario, años en una etiqueta.
- **Pasos:** número en círculo girasol.
- **FAQ:** `<details>` con botón "+" que gira.
- **Franja de portafolio:** banda salvia arriba de todo que aclara que la clínica es ficticia.

## Imagen e iconos

- Iconos de trazo 2px estilo Lucide, en SVG en línea.
- Ilustración propia en SVG (diente sonriente sobre un blob) y mapa ilustrado. Sin fotos de stock
  ni emojis.
