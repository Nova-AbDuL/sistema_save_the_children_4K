# Modelo del detalle de la bitácora
from modelo.conexion import conectar


def _texto(valor):
    if valor is None:
        return None
    if isinstance(valor, bool):
        return "Sí" if valor else "No"
    return str(valor)[:255]


def anotar(cursor, id_usuario, accion, tabla, id_registro, detalle, cambios=None):
    cursor.execute("""
        INSERT INTO bitacora (id_usuario, accion, tabla_afectada, id_registro, detalle)
        VALUES (%s, %s, %s, %s, %s)
    """, (id_usuario, accion, tabla, id_registro, detalle))
    id_bitacora = cursor.lastrowid
    for campo, antes, despues in cambios or []:
        if _texto(antes) == _texto(despues):
            continue
        cursor.execute("""
            INSERT INTO bitacora_detalle (id_bitacora, campo, valor_anterior, valor_nuevo)
            VALUES (%s, %s, %s, %s)
        """, (id_bitacora, campo, _texto(antes), _texto(despues)))


def listar(id_bitacora):
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("""
            SELECT campo, valor_anterior, valor_nuevo FROM bitacora_detalle
            WHERE id_bitacora = %s ORDER BY id_detalle
        """, (id_bitacora,))
        return cursor.fetchall()
    finally:
        conexion.close()
