# Funciones para escribir fechas y horas en español

from datetime import date, datetime, timedelta

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]


def fecha_corta(valor):
    """Convierte una fecha a texto, si no hay fecha devuelve un guion"""
    if valor is None:
        return "-"
    return f"{valor.day} {MESES[valor.month - 1]} {valor.year}"


def hoy_texto():
    """Fecha de hoy en formato DD/MM/AAAA"""
    return date.today().strftime("%d/%m/%Y")


def fecha_con_dia(valor):
    """Fecha con el día de la semana"""
    if valor is None:
        return "-"
    return f"{DIAS[valor.weekday()]} {valor.day} {MESES[valor.month - 1]} {valor.year}"


def hora(valor):
    """Convierte la hora de MySQL a formato HH:MM"""
    if valor is None:
        return "-"
    if isinstance(valor, timedelta):
        minutos = int(valor.total_seconds() // 60)
        return f"{minutos // 60:02d}:{minutos % 60:02d}"
    return valor.strftime("%H:%M")


def rango_horas(inicio, fin):
    """Devuelve el rango de horas inicio - fin"""
    return hora(inicio) + " - " + hora(fin)


def horas_texto(valor):
    """Convierte las horas decimales a texto"""
    numero = float(valor or 0)
    if numero == int(numero):
        return f"{int(numero)} h"
    return f"{numero:.1f} h"


def perfil_en_secciones(p):
    """Arma las secciones de datos de un voluntario para mostrarlas"""
    return [
        ("Datos personales", [
            ("Cédula", f"{p['cedula']} {p['extension_cedula'] or ''}".strip()),
            ("Fecha de nacimiento", fecha_corta(p["fecha_nacimiento"])),
            ("Género", p["genero"] or "-"),
            ("Ocupación", p["ocupacion"] or "-"),
        ]),
        ("Contacto", [
            ("Teléfono", p["telefono"] or "-"),
            ("Dirección", p["direccion"] or "-"),
        ]),
        ("Contacto de emergencia", [
            ("Nombre", p["contacto_emergencia"] or "-"),
            ("Teléfono", p["telefono_emergencia"] or "-"),
        ]),
        ("Cuenta", [
            ("Usuario", p["usuario"]),
            ("Correo", p["correo"]),
            ("Registrado el", fecha_corta(p["fecha_registro"])),
            ("Aprobado el", fecha_corta(p["fecha_aprobacion"]) if p["fecha_aprobacion"] else "Aún no"),
        ]),
    ]
