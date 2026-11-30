# Modelo de actividades para el administrador
# Listar, crear, editar, iniciar, finalizar, cancelar y crear lugares
# Solo tiene SQL, las reglas están en el controlador
# Cada cambio se anota en la bitácora en la misma transacción

from modelo import detalle_modelo
from modelo.conexion import conectar

_CONTEOS = """
    (SELECT COUNT(*) FROM postulacion p WHERE p.id_actividad = a.id_actividad AND p.estado = 'aceptada') AS aceptadas,
    (SELECT COUNT(*) FROM postulacion p WHERE p.id_actividad = a.id_actividad AND p.estado = 'pendiente') AS pendientes,
    (SELECT COUNT(*) FROM postulacion p WHERE p.id_actividad = a.id_actividad AND p.estado = 'rechazada') AS rechazadas
"""


def _consultar(sql, parametros=(), uno=False):
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, parametros)
        return cursor.fetchone() if uno else cursor.fetchall()
    finally:
        conexion.close()


def _bitacora(cursor, id_usuario, accion, id_actividad, detalle, cambios=None):
    detalle_modelo.anotar(cursor, id_usuario, accion, "actividad", id_actividad, detalle, cambios)


# consultas

def listar(estado=None, texto=""):
    #Actividades con su categoría, lugar y aceptados, estado=None trae todas
    sql = f"""
        SELECT a.id_actividad, a.nombre, a.fecha, a.hora_inicio, a.hora_fin, a.cupo, a.estado,
               c.nombre AS categoria, c.color, l.nombre AS lugar, {_CONTEOS}
        FROM actividad a
        JOIN categoria_actividad c ON c.id_categoria = a.id_categoria
        JOIN lugar l ON l.id_lugar = a.id_lugar
        WHERE (%s IS NULL OR a.estado = %s)
          AND (%s = '' OR a.nombre LIKE CONCAT('%%', %s, '%%'))
        ORDER BY a.fecha DESC, a.hora_inicio DESC
    """
    return _consultar(sql, (estado, estado, texto, texto))


def contar_por_estado():
    #Cuenta las actividades por estado
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT estado, COUNT(*) FROM actividad GROUP BY estado")
        return {estado: cantidad for estado, cantidad in cursor.fetchall()}
    finally:
        conexion.close()


def obtener(id_actividad):
    sql = f"""
        SELECT a.*, c.nombre AS categoria, c.color, l.nombre AS lugar, l.direccion, l.macrodistrito, {_CONTEOS}
        FROM actividad a
        JOIN categoria_actividad c ON c.id_categoria = a.id_categoria
        JOIN lugar l ON l.id_lugar = a.id_lugar
        WHERE a.id_actividad = %s
    """
    return _consultar(sql, (id_actividad,), uno=True)


def listar_categorias():
    return _consultar("SELECT id_categoria, nombre FROM categoria_actividad ORDER BY nombre")


def listar_lugares():
    return _consultar("SELECT id_lugar, nombre, direccion FROM lugar WHERE activo = 1 ORDER BY nombre")


def existe_actividad(nombre, fecha, excepto_id=0):
    #Revisa si ya hay otra actividad con ese nombre en esa fecha, las canceladas no cuentan
    sql = """
        SELECT 1 AS existe FROM actividad
        WHERE nombre = %s AND fecha = %s AND id_actividad <> %s AND estado <> 'cancelada' LIMIT 1
    """
    return _consultar(sql, (nombre, fecha, excepto_id), uno=True) is not None


# cambios

def crear(d, id_usuario, detalle):
    #Inserta la actividad y devuelve su id
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            INSERT INTO actividad (id_categoria, id_lugar, nombre, descripcion, fecha,
                                   hora_inicio, hora_fin, cupo, imagen)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (d["id_categoria"], d["id_lugar"], d["nombre"], d["descripcion"], d["fecha"],
              d["hora_inicio"], d["hora_fin"], d["cupo"], d["imagen"]))
        id_actividad = cursor.lastrowid
        _bitacora(cursor, id_usuario, "Crear actividad", id_actividad, detalle)
        conexion.commit()
        return id_actividad
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def actualizar(id_actividad, d, id_usuario, detalle):
    #Guarda los cambios, devuelve False si ya no está programada
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            SELECT a.estado, a.nombre, a.descripcion, a.fecha, a.hora_inicio, a.hora_fin, a.cupo,
                   c.nombre, l.nombre
            FROM actividad a
            JOIN categoria_actividad c ON c.id_categoria = a.id_categoria
            JOIN lugar l ON l.id_lugar = a.id_lugar
            WHERE a.id_actividad = %s FOR UPDATE
        """, (id_actividad,))
        fila = cursor.fetchone()
        if fila is None or fila[0] != "programada":
            conexion.rollback()
            return False
        cursor.execute("""
            UPDATE actividad
            SET id_categoria = %s, id_lugar = %s, nombre = %s, descripcion = %s, fecha = %s,
                hora_inicio = %s, hora_fin = %s, cupo = %s, imagen = COALESCE(%s, imagen)
            WHERE id_actividad = %s
        """, (d["id_categoria"], d["id_lugar"], d["nombre"], d["descripcion"], d["fecha"],
              d["hora_inicio"], d["hora_fin"], d["cupo"], d["imagen"], id_actividad))
        cursor.execute("SELECT c.nombre, l.nombre FROM categoria_actividad c, lugar l "
                       "WHERE c.id_categoria = %s AND l.id_lugar = %s", (d["id_categoria"], d["id_lugar"]))
        nuevos = cursor.fetchone() or (None, None)
        cambios = [("nombre", fila[1], d["nombre"]), ("descripcion", fila[2], d["descripcion"]),
                   ("fecha", fila[3], d["fecha"]), ("hora de inicio", fila[4], d["hora_inicio"]),
                   ("hora de fin", fila[5], d["hora_fin"]), ("cupo", fila[6], d["cupo"]),
                   ("categoria", fila[7], nuevos[0]), ("lugar", fila[8], nuevos[1])]
        if d["imagen"]:
            cambios.append(("imagen", "anterior", "nueva"))
        _bitacora(cursor, id_usuario, "Editar actividad", id_actividad, detalle, cambios)
        conexion.commit()
        return True
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def contar_sin_salida(id_actividad):
    #Cuenta los presentes que todavía no tienen hora de salida
    sql = """
        SELECT COUNT(*) AS cantidad
        FROM asistencia s
        JOIN postulacion p ON p.id_postulacion = s.id_postulacion
        WHERE p.id_actividad = %s AND s.estado = 'presente' AND s.hora_salida IS NULL
    """
    return _consultar(sql, (id_actividad,), uno=True)["cantidad"]


def cambiar_estado(id_actividad, estado_esperado, estado_nuevo, id_usuario, accion, detalle):
    #Cambia la actividad de un estado a otro
    #Devuelve False si ya no estaba en el estado esperado
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("UPDATE actividad SET estado = %s WHERE id_actividad = %s AND estado = %s",
                       (estado_nuevo, id_actividad, estado_esperado))
        if cursor.rowcount == 0:
            conexion.rollback()
            return False
        _bitacora(cursor, id_usuario, accion, id_actividad, detalle, [("estado", estado_esperado, estado_nuevo)])
        conexion.commit()
        return True
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def cancelar(id_actividad, id_usuario, detalle):
    #Cancela una actividad programada y sus postulaciones pasan a cancelada
    #No se borra nada, las dos cosas van juntas
    #Devuelve False si ya no estaba programada
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("UPDATE actividad SET estado = 'cancelada' WHERE id_actividad = %s AND estado = 'programada'",
                       (id_actividad,))
        if cursor.rowcount == 0:
            conexion.rollback()
            return False
        cursor.execute("""
            UPDATE postulacion SET estado = 'cancelada', observacion = 'La actividad fue cancelada'
            WHERE id_actividad = %s AND estado IN ('pendiente', 'aceptada')
        """, (id_actividad,))
        _bitacora(cursor, id_usuario, "Cancelar actividad", id_actividad, detalle, [("estado", "programada", "cancelada")])
        conexion.commit()
        return True
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def crear_lugar(nombre, direccion, macrodistrito, referencia, id_usuario, detalle):
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("INSERT INTO lugar (nombre, direccion, macrodistrito, referencia) VALUES (%s, %s, %s, %s)",
                       (nombre, direccion, macrodistrito, referencia))
        id_lugar = cursor.lastrowid
        cursor.execute("""
            INSERT INTO bitacora (id_usuario, accion, tabla_afectada, id_registro, detalle)
            VALUES (%s, 'Crear lugar', 'lugar', %s, %s)
        """, (id_usuario, id_lugar, detalle))
        conexion.commit()
        return id_lugar
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
