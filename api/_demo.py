"""Datos ficticios de la demo. Nada de esto corresponde a personas o clínicas reales.

Los teléfonos usan el prefijo 5550 y los correos el dominio reservado .example.
El guion bajo del nombre evita que Vercel publique este archivo como otra función.
"""

import random
import uuid
from datetime import datetime, time, timedelta

SERVICIOS = [
    {"id": "valoracion", "nombre": "Valoración general", "descripcion": "Revisión completa, radiografía y un plan claro de tratamiento.", "duracion_min": 30, "precio_mxn": 450},
    {"id": "limpieza", "nombre": "Limpieza dental", "descripcion": "Profilaxis con ultrasonido y pulido para una boca fresca.", "duracion_min": 30, "precio_mxn": 750},
    {"id": "ortodoncia", "nombre": "Ortodoncia", "descripcion": "Brackets estéticos o alineadores transparentes.", "duracion_min": 30, "precio_mxn": 1200},
    {"id": "blanqueamiento", "nombre": "Blanqueamiento", "descripcion": "Aclarado del esmalte en consultorio, sin sensibilidad.", "duracion_min": 30, "precio_mxn": 3500},
    {"id": "infantil", "nombre": "Odontopediatría", "descripcion": "Consultas pensadas para que los peques salgan sonriendo.", "duracion_min": 30, "precio_mxn": 550},
    {"id": "urgencia", "nombre": "Urgencia dental", "descripcion": "Dolor, golpes o piezas rotas: te atendemos el mismo día.", "duracion_min": 30, "precio_mxn": 900},
]

DENTISTAS = [
    {"id": "lucia", "nombre": "Dra. Lucía Ferrer", "especialidad": "Odontología general", "anios_experiencia": 12,
     "bio": "Fundadora de Sonrisas. Explica cada paso con calma y sin tecnicismos."},
    {"id": "mateo", "nombre": "Dr. Mateo Ríos", "especialidad": "Ortodoncia", "anios_experiencia": 9,
     "bio": "Especialista en alineadores. Fan de las sonrisas parejas y del café de olla."},
    {"id": "camila", "nombre": "Dra. Camila Duarte", "especialidad": "Odontopediatría", "anios_experiencia": 7,
     "bio": "Convierte la primera visita al dentista en una aventura para los niños."},
    {"id": "andres", "nombre": "Dr. Andrés Solís", "especialidad": "Endodoncia y urgencias", "anios_experiencia": 15,
     "bio": "El que llega cuando duele. Manos tranquilas y anestesia bien puesta."},
]

NOMBRES = ["Ana", "Carlos", "Valeria", "Diego", "Sofía", "Javier", "Regina", "Emiliano", "Mariana", "Luis",
           "Fernanda", "Tomás", "Daniela", "Rodrigo", "Ximena", "Pablo", "Paula", "Héctor", "Renata", "Iván"]
APELLIDOS = ["Navarro", "Ortega", "Cruz", "Salazar", "Vega", "Mendoza", "Rojas", "Campos", "Ibarra", "Luna",
             "Paredes", "Fuentes", "Aguilar", "Montes", "Beltrán", "Cortés", "Delgado", "Lara"]
NOTAS = ["", "", "", "Primera visita.", "Me duele una muela del lado izquierdo.", "Vengo con mi hija de 6 años.",
         "Tengo sensibilidad al frío.", "Quiero saber si soy candidato a alineadores.", "Se me rompió un pedazo de diente.",
         "Prefiero que me llamen por WhatsApp.", "Revisión de seguimiento."]
PESOS = {"valoracion": 4, "limpieza": 5, "ortodoncia": 3, "blanqueamiento": 2, "infantil": 2, "urgencia": 2}


def generar_citas(hoy, horas_de, ahora=None, semilla=2026):
    """~40 citas de ejemplo entre 14 días atrás y 21 días adelante.

    hoy: date de hoy en la zona de la clínica.
    horas_de(date) -> lista de horas "HH:MM" del horario de ese día (sin mirar reservas).
    """
    r = random.Random(semilla)
    ids = list(PESOS)
    pesos = list(PESOS.values())
    citas, usadas = [], set()
    min_ahora = (ahora.hour * 60 + ahora.minute) if ahora else -1

    for dia in range(-14, 22):
        fecha = hoy + timedelta(days=dia)
        horas = horas_de(fecha)
        if not horas:
            continue
        # Más movimiento en los días cercanos, como en una agenda real.
        n = r.randint(1, 3) if abs(dia) <= 7 else r.randint(0, 2)
        for hora in r.sample(horas, min(n, len(horas))):
            h, m = map(int, hora.split(":"))
            if dia == 0 and h * 60 + m <= min_ahora:
                continue  # hoy, solo horas que aún no pasan
            if (fecha, hora) in usadas:
                continue
            usadas.add((fecha, hora))
            nombre, apellido = r.choice(NOMBRES), r.choice(APELLIDOS)
            correo = f"{nombre}.{apellido}".lower()
            for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u")):
                correo = correo.replace(a, b)
            dia_creada = min(fecha - timedelta(days=r.randint(1, 10)), hoy - timedelta(days=1))
            creada = datetime.combine(dia_creada, time(r.randint(8, 21), r.randint(0, 59)))
            citas.append({
                "id": str(uuid.UUID(int=r.getrandbits(128), version=4)),
                "servicio": r.choices(ids, pesos)[0],
                "fecha": fecha.isoformat(),
                "hora": hora,
                "nombre": f"{nombre} {apellido}",
                "telefono": f"(55) 5550 {r.randint(1000, 9999)}",
                "email": f"{correo}@correo.example" if r.random() < 0.7 else "",
                "nota": r.choice(NOTAS),
                "estado": "cancelada" if r.random() < 0.12 else "confirmada",
                "creada": creada.isoformat(timespec="seconds"),
            })
    return citas
