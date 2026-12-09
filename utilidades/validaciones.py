# Validaciones de cada campo de los formularios.
#
# Cada función recibe lo que escribió el usuario y devuelve DOS cosas:
#     (valor_limpio, mensaje_de_error)
# Si todo está bien, el mensaje es "" (texto vacío).
# Estas funciones no usan tkinter ni la base de datos, así que se pueden probar solas.

import re
from decimal import Decimal
from datetime import date, datetime

import config

LETRAS = "A-Za-zÁÉÍÓÚÜÑáéíóúüñ"
# Letras separadas por espacio, guion o apóstrofe (ej: "Maria Elena", "De la Cruz", "D'Angelo")
_SOLO_LETRAS = re.compile(rf"^[{LETRAS}]+(?:[ '\-][{LETRAS}]+)*$")
_USUARIO = re.compile(r"^[A-Za-z0-9_]+$")
_CORREO = re.compile(r"^[a-z0-9._%+\-]+@[a-z0-9\-]+(?:\.[a-z0-9\-]+)*\.[a-z]{2,}$")
_DIRECCION = re.compile(rf"^[{LETRAS}0-9 .,#°/\-()]+$")


class Incompleto(str):
    """Mensaje de un error que puede ser solo porque la persona todavía está escribiendo
    (por ejemplo "debe tener 8 dígitos" cuando lleva 3). Mientras escribe no se muestra;
    sí se muestra al salir del campo y al presionar el botón de guardar."""


def limpiar(texto):
    """Quita espacios de los lados y deja un solo espacio entre palabras."""
    return " ".join(texto.split())


# ---------------------------------------------------------------- textos con letras

def validar_letras(texto, pedir, sujeto, plural, minimo, maximo, formato="titulo"):
    """Para nombres, apellidos, ciudad, etc.: solo letras y espacios.
    pedir  -> "tus nombres"           (para "Escribe tus nombres.")
    sujeto -> "Los nombres"           (para "Los nombres no pueden tener números.")
    formato "titulo" pone cada palabra con mayúscula; "oracion" solo la primera."""
    texto = limpiar(texto)
    puede = "pueden" if plural else "puede"
    debe = "deben" if plural else "debe"

    if texto == "":
        return "", f"Escribe {pedir}."
    if any(c.isdigit() for c in texto):
        return texto, f"{sujeto} no {puede} tener números."
    if not _SOLO_LETRAS.match(texto):
        return texto, f"{sujeto} solo {puede} tener letras y espacios (sin símbolos)."
    if len(texto) < minimo:
        return texto, Incompleto(f"{sujeto} {debe} tener al menos {minimo} letras.")
    if len(texto) > maximo:
        return texto, f"{sujeto} no {puede} pasar de {maximo} caracteres."

    if formato == "titulo":
        texto = texto.title()
    else:
        texto = texto[:1].upper() + texto[1:].lower()
    return texto, ""


def validar_nombres(texto):
    return validar_letras(texto, "tus nombres", "Los nombres", True, 2, 60)


def validar_apellido_paterno(texto):
    return validar_letras(texto, "tu apellido paterno", "El apellido paterno", False, 2, 40)


def validar_apellido_materno(texto):
    return validar_letras(texto, "tu apellido materno", "El apellido materno", False, 2, 40)


def validar_ocupacion(texto):
    return validar_letras(texto, "tu ocupación", "La ocupación", False, 3, 80, formato="oracion")


def validar_contacto_emergencia(texto):
    valor, error = validar_letras(texto, "el nombre de tu contacto de emergencia",
                                  "El nombre del contacto", False, 5, 100)
    if error == "" and " " not in valor:
        return valor, Incompleto("Escribe el nombre y el apellido de tu contacto de emergencia.")
    return valor, error


# ---------------------------------------------------------------- cuenta

def validar_usuario(texto):
    texto = texto.strip()
    if texto == "":
        return "", "Escribe un nombre de usuario."
    if " " in texto:
        return texto, "El usuario no puede tener espacios."
    if not _USUARIO.match(texto):
        return texto, "El usuario solo puede tener letras (sin tildes ni ñ), números y guion bajo (_)."
    if texto[0].isdigit() or texto[0] == "_":
        return texto, "El usuario debe empezar con una letra."
    if len(texto) < 4:
        return texto, Incompleto("El usuario debe tener al menos 4 caracteres.")
    if len(texto) > 20:
        return texto, "El usuario no puede pasar de 20 caracteres."
    return texto, ""


def validar_correo(texto):
    texto = texto.strip().lower()
    if texto == "":
        return "", "Escribe tu correo."
    if " " in texto:
        return texto, "El correo no puede tener espacios."
    if ".." in texto or not _CORREO.match(texto):
        return texto, Incompleto("El correo no es válido. Ejemplo: nombre@gmail.com")
    if len(texto) > 80:
        return texto, "El correo no puede pasar de 80 caracteres."
    return texto, ""


def validar_contrasena(texto):
    """No se le quitan espacios: lo que escribió es lo que vale."""
    if texto == "":
        return "", "Escribe una contraseña."
    if " " in texto:
        return texto, "La contraseña no puede tener espacios."
    if len(texto) < 8:
        return texto, Incompleto("La contraseña debe tener al menos 8 caracteres.")
    if len(texto) > 50:
        return texto, "La contraseña no puede pasar de 50 caracteres."
    if len(texto.encode("utf-8")) > 72:   # bcrypt solo lee los primeros 72 bytes
        return texto, "La contraseña es muy larga: usa menos tildes o símbolos especiales."
    if not any(c.isalpha() for c in texto):
        return texto, Incompleto("La contraseña debe tener al menos una letra.")
    if not any(c.isdigit() for c in texto):
        return texto, Incompleto("La contraseña debe tener al menos un número.")
    return texto, ""


def validar_repetir_contrasena(clave, repetida):
    if repetida == "":
        return "", "Repite tu contraseña."
    if clave != repetida:
        mensaje = "Las contraseñas no coinciden."
        if clave.startswith(repetida):   # todavía la está escribiendo
            mensaje = Incompleto(mensaje)
        return repetida, mensaje
    return repetida, ""


# ---------------------------------------------------------------- datos personales

def validar_cedula(texto):
    texto = texto.strip()
    if texto == "":
        return "", "Escribe tu cédula de identidad."
    if not re.fullmatch(r"[0-9]+", texto):
        return texto, "La cédula solo puede tener números (sin puntos, guiones ni letras)."
    if len(texto) < 6 or len(texto) > 8:
        mensaje = "La cédula debe tener entre 6 y 8 dígitos."
        return texto, Incompleto(mensaje) if len(texto) < 6 else mensaje
    return texto, ""


def validar_opcion(valor, opciones, pedir):
    """Para listas desplegables: tiene que haber elegido una opción de la lista."""
    if valor not in opciones:
        return "", f"Selecciona {pedir}."
    return valor, ""


def calcular_edad(nacimiento, hoy=None):
    hoy = hoy or date.today()
    return hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))


def validar_fecha_nacimiento(texto, hoy=None):
    """Acepta DD/MM/AAAA. Si está bien, devuelve la fecha como AAAA-MM-DD (formato de MySQL)."""
    hoy = hoy or date.today()
    texto = texto.strip()
    if texto == "":
        return "", "Elige tu fecha de nacimiento (día, mes y año)."
    if not re.fullmatch(r"[0-9]{2}/[0-9]{2}/[0-9]{4}", texto):
        mensaje = "Usa el formato DD/MM/AAAA. Ejemplo: 25/03/2001."
        if re.fullmatch(r"[0-9/]*", texto):   # solo números y barras: todavía la está escribiendo
            mensaje = Incompleto(mensaje)
        return texto, mensaje
    try:
        nacimiento = datetime.strptime(texto, "%d/%m/%Y").date()
    except ValueError:
        return texto, "Esa fecha no existe. Revisa el día y el mes."
    if nacimiento > hoy:
        return texto, "La fecha de nacimiento no puede ser futura."
    edad = calcular_edad(nacimiento, hoy)
    if edad < config.EDAD_MINIMA:
        return texto, f"Debes tener {config.EDAD_MINIMA} años o más para registrarte como voluntario."
    if edad > 100:
        return texto, "Revisa el año de nacimiento, no parece correcto."
    return nacimiento.isoformat(), ""


def validar_telefono(texto, pedir="tu teléfono"):
    """Celular boliviano: 8 dígitos que empiezan con 6 o 7. Acepta espacios y +591."""
    limpio = texto.replace(" ", "")
    if limpio.startswith("+591"):
        limpio = limpio[4:]
    if limpio == "":
        return "", f"Escribe {pedir}."
    if not re.fullmatch(r"[0-9]+", limpio):
        return limpio, "El teléfono solo puede tener números."
    if limpio[0] not in "67":
        return limpio, "El número de celular debe empezar con 6 o 7."
    if len(limpio) != 8:
        mensaje = "El teléfono debe tener 8 dígitos."
        return limpio, Incompleto(mensaje) if len(limpio) < 8 else mensaje
    return limpio, ""


def validar_direccion(texto, pedir="tu dirección"):
    texto = limpiar(texto)
    if texto == "":
        return "", f"Escribe {pedir}."
    if len(texto) < 5:
        return texto, Incompleto("La dirección es muy corta. Escribe calle, número y zona.")
    if len(texto) > 150:
        return texto, "La dirección no puede pasar de 150 caracteres."
    if not _DIRECCION.match(texto):
        return texto, "La dirección tiene símbolos no permitidos. Solo letras, números y . , # - / ( )"
    if not any(c.isalpha() for c in texto):
        return texto, Incompleto("La dirección debe incluir el nombre de la calle o la zona, no solo números.")
    return texto, ""


# ---------------------------------------------------------------- actividades y lugares

_TEXTO_LIBRE = re.compile(rf"^[{LETRAS}0-9 .,:;'\-()¡!¿?/#&]+$")


def validar_nombre_actividad(texto):
    texto = limpiar(texto)
    if texto == "":
        return "", "Escribe el nombre de la actividad."
    if len(texto) < 3:
        return texto, Incompleto("El nombre debe tener al menos 3 caracteres.")
    if len(texto) > 100:
        return texto, "El nombre no puede pasar de 100 caracteres."
    if not _TEXTO_LIBRE.match(texto):
        return texto, "El nombre tiene símbolos no permitidos."
    if not any(c.isalpha() for c in texto):
        return texto, "El nombre debe tener letras, no solo números."
    return texto[:1].upper() + texto[1:], ""


def validar_descripcion(texto):
    texto = limpiar(texto)
    if texto == "":
        return "", "Escribe una descripción de la actividad."
    if len(texto) < 10:
        return texto, Incompleto("La descripción debe tener al menos 10 caracteres.")
    if len(texto) > 255:
        return texto, f"La descripción no puede pasar de 255 caracteres (tiene {len(texto)})."
    return texto[:1].upper() + texto[1:], ""


def validar_fecha_actividad(texto, hoy=None):
    """DD/MM/AAAA, desde hoy hasta dentro de 2 años. Devuelve AAAA-MM-DD."""
    hoy = hoy or date.today()
    texto = texto.strip()
    if texto == "":
        return "", "Elige la fecha."
    if not re.fullmatch(r"[0-9]{2}/[0-9]{2}/[0-9]{4}", texto):
        mensaje = "Usa el formato DD/MM/AAAA. Ejemplo: 05/12/2026."
        if re.fullmatch(r"[0-9/]*", texto):
            mensaje = Incompleto(mensaje)
        return texto, mensaje
    try:
        fecha = datetime.strptime(texto, "%d/%m/%Y").date()
    except ValueError:
        return texto, "Esa fecha no existe. Revisa el día y el mes."
    if fecha < hoy:
        return texto, "La fecha no puede ser anterior a hoy."
    if (fecha - hoy).days > 730:
        return texto, "La fecha es muy lejana (máximo 2 años desde hoy)."
    return fecha.isoformat(), ""


def validar_hora(texto, pedir="la hora"):
    """HH:MM en formato de 24 horas. Devuelve "HH:MM"."""
    texto = texto.strip()
    if texto == "":
        return "", f"Escribe {pedir} (HH:MM)."
    if not re.fullmatch(r"[0-9]{1,2}:[0-9]{2}", texto):
        mensaje = "Usa el formato HH:MM. Ejemplo: 09:30."
        if re.fullmatch(r"[0-9:]*", texto):
            mensaje = Incompleto(mensaje)
        return texto, mensaje
    horas, minutos = (int(x) for x in texto.split(":"))
    if horas > 23 or minutos > 59:
        return texto, "Esa hora no existe. Usa 00:00 a 23:59."
    return f"{horas:02d}:{minutos:02d}", ""


def validar_cupo(texto):
    texto = texto.strip()
    if texto == "":
        return "", "Escribe el cupo (cuántos voluntarios caben)."
    if not texto.isdigit():
        return texto, "El cupo solo puede tener números enteros."
    cupo = int(texto)
    if cupo < 1:
        return texto, "El cupo debe ser de al menos 1."
    if cupo > 500:
        return texto, "El cupo no puede pasar de 500."
    return cupo, ""


def validar_nombre_lugar(texto):
    texto = limpiar(texto)
    if texto == "":
        return "", "Escribe el nombre del lugar."
    if len(texto) < 3:
        return texto, Incompleto("El nombre del lugar debe tener al menos 3 caracteres.")
    if len(texto) > 100:
        return texto, "El nombre del lugar no puede pasar de 100 caracteres."
    if not _TEXTO_LIBRE.match(texto) or not any(c.isalpha() for c in texto):
        return texto, "El nombre del lugar tiene símbolos no permitidos."
    return texto[:1].upper() + texto[1:], ""


def validar_referencia(texto):
    """La referencia es opcional: vacío está bien."""
    texto = limpiar(texto)
    if texto == "":
        return "", ""
    if len(texto) > 150:
        return texto, "La referencia no puede pasar de 150 caracteres."
    if not _TEXTO_LIBRE.match(texto):
        return texto, "La referencia tiene símbolos no permitidos."
    return texto, ""


# ---------------------------------------------------------------- donaciones

MONTO_MAXIMO = 1000000


def validar_ci_nit(texto, tipo_donante):
    """Persona: cédula (6 a 8 dígitos). Empresa: NIT (7 a 12 dígitos). Solo números."""
    texto = texto.strip()
    es_empresa = tipo_donante == "empresa"
    nombre = "NIT" if es_empresa else "cédula"
    if texto == "":
        return "", f"Escribe el {nombre}." if es_empresa else "Escribe la cédula de identidad."
    if not re.fullmatch(r"[0-9]+", texto):
        return texto, f"El {nombre} solo puede tener números (sin puntos, guiones ni letras)."
    minimo, maximo = (7, 12) if es_empresa else (6, 8)
    if len(texto) < minimo:
        return texto, Incompleto(f"El {nombre} debe tener entre {minimo} y {maximo} dígitos.")
    if len(texto) > maximo:
        return texto, f"El {nombre} debe tener entre {minimo} y {maximo} dígitos."
    return texto, ""


def validar_razon_social(texto):
    texto = limpiar(texto)
    if texto == "":
        return "", "Escribe el nombre de la empresa."
    if len(texto) < 3:
        return texto, Incompleto("El nombre de la empresa debe tener al menos 3 caracteres.")
    if len(texto) > 100:
        return texto, "El nombre de la empresa no puede pasar de 100 caracteres."
    if not _TEXTO_LIBRE.match(texto) or not any(c.isalpha() for c in texto):
        return texto, "El nombre de la empresa tiene símbolos no permitidos."
    return texto, ""


def validar_apellido_materno_opcional(texto):
    """En los donantes el apellido materno puede quedar vacío."""
    if limpiar(texto) == "":
        return "", ""
    return validar_apellido_materno(texto)


def validar_telefono_donante(texto):
    """Celular (8 dígitos que empiezan con 6 o 7) o fijo (7 dígitos que empiezan con 2, 3 o 4)."""
    limpio = texto.replace(" ", "")
    if limpio.startswith("+591"):
        limpio = limpio[4:]
    if limpio == "":
        return "", "Escribe el teléfono."
    if not re.fullmatch(r"[0-9]+", limpio):
        return limpio, "El teléfono solo puede tener números."
    if limpio[0] in "67":
        if len(limpio) != 8:
            mensaje = "El celular debe tener 8 dígitos."
            return limpio, Incompleto(mensaje) if len(limpio) < 8 else mensaje
        return limpio, ""
    if limpio[0] in "234":
        if len(limpio) != 7:
            mensaje = "El teléfono fijo debe tener 7 dígitos."
            return limpio, Incompleto(mensaje) if len(limpio) < 7 else mensaje
        return limpio, ""
    return limpio, "Un celular empieza con 6 o 7, y un fijo con 2, 3 o 4."


def validar_monto(texto):
    """Acepta 150, 150.5 o 150,50. Mayor que 0, con hasta 2 decimales y máximo 1.000.000.
    Devuelve el monto como Decimal."""
    texto = texto.strip().replace(",", ".")
    if texto == "":
        return "", "Escribe el monto."
    if not re.fullmatch(r"[0-9]+(\.[0-9]*)?", texto):
        return texto, "El monto solo puede tener números y un punto decimal. Ejemplo: 150.50"
    if "." in texto and len(texto.split(".")[1]) > 2:
        return texto, "El monto puede tener como máximo 2 decimales."
    monto = Decimal(texto.rstrip(".") or "0")
    if monto <= 0:
        return texto, "El monto debe ser mayor que 0."
    if monto > MONTO_MAXIMO:
        return texto, "El monto no puede pasar de 1.000.000."
    return monto.quantize(Decimal("0.01")), ""


def validar_comprobante(texto):
    texto = texto.strip().upper()
    if texto == "":
        return "", "Escribe el número de comprobante."
    if not re.fullmatch(r"[A-Z0-9\-/]+", texto):
        return texto, "El comprobante solo puede tener letras, números, guion y barra."
    if len(texto) < 3:
        return texto, Incompleto("El comprobante debe tener al menos 3 caracteres.")
    if len(texto) > 30:
        return texto, "El comprobante no puede pasar de 30 caracteres."
    return texto, ""


def validar_descripcion_especie(texto):
    texto = limpiar(texto)
    if texto == "":
        return "", "Describe qué vas a donar. Ejemplo: 20 frazadas nuevas."
    if len(texto) < 5:
        return texto, Incompleto("La descripción es muy corta. Di qué y cuánto donas.")
    if len(texto) > 150:
        return texto, f"La descripción no puede pasar de 150 caracteres (tiene {len(texto)})."
    if not _TEXTO_LIBRE.match(texto) or not any(c.isalpha() for c in texto):
        return texto, "La descripción tiene símbolos no permitidos."
    return texto[:1].upper() + texto[1:], ""


def validar_observacion_donacion(texto):
    """Opcional: vacío está bien."""
    texto = limpiar(texto)
    if texto == "":
        return "", ""
    if len(texto) > 150:
        return texto, f"El mensaje no puede pasar de 150 caracteres (tiene {len(texto)})."
    if not _TEXTO_LIBRE.match(texto):
        return texto, "El mensaje tiene símbolos no permitidos."
    return texto, ""


def _leer_fecha(texto):
    """DD/MM/AAAA -> (date, "") o (None, error)."""
    texto = texto.strip()
    if texto == "":
        return None, "Elige la fecha."
    if not re.fullmatch(r"[0-9]{2}/[0-9]{2}/[0-9]{4}", texto):
        mensaje = "Usa el formato DD/MM/AAAA. Ejemplo: 05/12/2026."
        return None, Incompleto(mensaje) if re.fullmatch(r"[0-9/]*", texto) else mensaje
    try:
        return datetime.strptime(texto, "%d/%m/%Y").date(), ""
    except ValueError:
        return None, "Esa fecha no existe. Revisa el día y el mes."


def validar_fecha_donacion(texto, hoy=None):
    """Fecha en que llegó la donación: no puede ser futura ni de hace más de 1 año."""
    hoy = hoy or date.today()
    fecha, error = _leer_fecha(texto)
    if error:
        return texto, error
    if fecha > hoy:
        return texto, "La fecha no puede ser futura."
    if (hoy - fecha).days > 365:
        return texto, "La fecha es muy antigua (máximo 1 año atrás)."
    return fecha.isoformat(), ""


def validar_fecha_recojo(texto, hoy=None):
    """Día en que se recoge la donación: desde hoy hasta 90 días."""
    hoy = hoy or date.today()
    fecha, error = _leer_fecha(texto)
    if error:
        return texto, error
    if fecha < hoy:
        return texto, "La fecha de recojo no puede ser anterior a hoy."
    if (fecha - hoy).days > 90:
        return texto, "La fecha de recojo es muy lejana (máximo 90 días)."
    return fecha.isoformat(), ""


# ---------------------------------------------------------------- filtros de fecha

def validar_fecha_filtro(texto):
    """Fecha opcional para filtrar (DD/MM/AAAA). Vacío está bien. Devuelve AAAA-MM-DD."""
    if texto.strip() == "":
        return "", ""
    fecha, error = _leer_fecha(texto)
    if error:
        return texto, error
    return fecha.isoformat(), ""
