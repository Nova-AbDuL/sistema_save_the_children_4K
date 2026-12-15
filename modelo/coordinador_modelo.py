# Modelo de coordinadores
from modelo import documento_modelo
from modelo import detalle_modelo
from modelo.conexion import conectar

_NOMBRE = "CONCAT(u.nombres, ' ', u.apellido_paterno, ' ', COALESCE(u.apellido_materno, ''))"
_ES_COORDINADOR = "u.id_rol = (SELECT id_rol FROM rol WHERE panel = 'coordinador')"


def _consultar(sql, parametros=(), uno=False):
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, parametros)
        return cursor.fetchone() if uno else cursor.fetchall()
    finally:
        conexion.close()


def _bitacora(cursor, id_usuario, accion, tabla, id_registro, detalle, cambios=None):
    detalle_modelo.anotar(cursor, id_usuario, accion, tabla, id_registro, detalle[:255], cambios)


def listar(activo=None, texto=""):
    return _consultar(f"""
        SELECT u.id_usuario AS id_coordinador, {_NOMBRE} AS nombre, u.cedula, u.extension_cedula,
               u.telefono, u.usuario, u.correo, u.activo,
               (SELECT COUNT(*) FROM actividad_coordinador ac JOIN actividad a ON a.id_actividad = ac.id_actividad
                 WHERE ac.id_coordinador = u.id_usuario AND ac.activo = 1
                   AND a.estado IN ('programada', 'en_curso')) AS actividades,
               (SELECT COUNT(*) FROM donacion d
                 WHERE d.id_coordinador_recojo = u.id_usuario AND d.estado = 'confirmada'
                   AND d.estado_recojo = 'asignado') AS recojos
        FROM usuario u
        WHERE {_ES_COORDINADOR}
          AND (%s IS NULL OR u.activo = %s)
          AND (%s = '' OR CONCAT({_NOMBRE}, ' ', u.usuario, ' ', u.correo, ' ', u.cedula) LIKE CONCAT('%%', %s, '%%'))
        ORDER BY u.apellido_paterno, u.nombres
    """, (activo, activo, texto, texto))


def contar_por_activo():
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute(f"SELECT u.activo, COUNT(*) FROM usuario u WHERE {_ES_COORDINADOR} GROUP BY u.activo")
        return {activo: cantidad for activo, cantidad in cursor.fetchall()}
    finally:
        conexion.close()


def obtener(id_coordinador):
    filas = listar()
    for fila in filas:
        if fila["id_coordinador"] == id_coordinador:
            return fila
    return None


def listar_activos():
    return _consultar(f"""
        SELECT u.id_usuario AS id_coordinador, {_NOMBRE} AS nombre
        FROM usuario u
        WHERE {_ES_COORDINADOR} AND u.activo = 1
        ORDER BY u.apellido_paterno, u.nombres
    """)


def crear(datos, documentos, id_admin, detalle):
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            INSERT INTO usuario (id_rol, usuario, contrasena, cedula, extension_cedula, nombres, apellido_paterno,
                                 apellido_materno, telefono, correo, id_admin_crea)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (datos["id_rol"], datos["usuario"], datos["contrasena"], datos["cedula"], datos["extension"],
              datos["nombres"], datos["apellido_paterno"], datos["apellido_materno"], datos["telefono"],
              datos["correo"], id_admin))
        id_usuario = cursor.lastrowid
        if documentos:
            documento_modelo.insertar(cursor, id_usuario, documentos, True, id_admin)
        _bitacora(cursor, id_admin, "Crear coordinador", "usuario", id_usuario, detalle)
        conexion.commit()
        return id_usuario
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def cambiar_activo(id_coordinador, activo_esperado, activo_nuevo, id_admin, accion, detalle):
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute(f"""
            UPDATE usuario u SET u.activo = %s
            WHERE u.id_usuario = %s AND u.activo = %s AND {_ES_COORDINADOR}
        """, (activo_nuevo, id_coordinador, activo_esperado))
        if cursor.rowcount == 0:
            conexion.rollback()
            return False
        _bitacora(cursor, id_admin, accion, "usuario", id_coordinador, detalle,
                  [("cuenta activa", bool(activo_esperado), bool(activo_nuevo))])
        conexion.commit()
        return True
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def listar_de_actividad(id_actividad):
    return _consultar(f"""
        SELECT u.id_usuario AS id_coordinador, {_NOMBRE} AS nombre, u.activo
        FROM actividad_coordinador ac
        JOIN usuario u ON u.id_usuario = ac.id_coordinador
        WHERE ac.id_actividad = %s AND ac.activo = 1
        ORDER BY u.apellido_paterno, u.nombres
    """, (id_actividad,))


def asignar_a_actividad(id_actividad, id_coordinador, id_admin, detalle):
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT estado FROM actividad WHERE id_actividad = %s FOR UPDATE", (id_actividad,))
        fila = cursor.fetchone()
        if fila is None or fila[0] not in ("programada", "en_curso"):
            conexion.rollback()
            return "actividad"
        cursor.execute(f"""
            SELECT u.activo FROM usuario u WHERE u.id_usuario = %s AND {_ES_COORDINADOR}
        """, (id_coordinador,))
        fila = cursor.fetchone()
        if fila is None or fila[0] != 1:
            conexion.rollback()
            return "coordinador"
        cursor.execute("SELECT activo FROM actividad_coordinador WHERE id_actividad = %s AND id_coordinador = %s "
                       "FOR UPDATE", (id_actividad, id_coordinador))
        fila = cursor.fetchone()
        if fila is None:
            cursor.execute("""
                INSERT INTO actividad_coordinador (id_actividad, id_coordinador, id_admin_asigna) VALUES (%s, %s, %s)
            """, (id_actividad, id_coordinador, id_admin))
        elif fila[0] == 1:
            conexion.rollback()
            return "ya"
        else:
            cursor.execute("""
                UPDATE actividad_coordinador SET activo = 1, id_admin_asigna = %s, fecha_asignacion = NOW()
                WHERE id_actividad = %s AND id_coordinador = %s
            """, (id_admin, id_actividad, id_coordinador))
        _bitacora(cursor, id_admin, "Asignar coordinador", "actividad", id_actividad, detalle)
        conexion.commit()
        return "ok"
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def quitar_de_actividad(id_actividad, id_coordinador, id_admin, detalle):
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            UPDATE actividad_coordinador SET activo = 0
            WHERE id_actividad = %s AND id_coordinador = %s AND activo = 1
        """, (id_actividad, id_coordinador))
        if cursor.rowcount == 0:
            conexion.rollback()
            return "ya"
        _bitacora(cursor, id_admin, "Quitar coordinador", "actividad", id_actividad, detalle)
        conexion.commit()
        return "ok"
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def resumen(id_coordinador):
    return _consultar("""
        SELECT
          (SELECT COUNT(*) FROM actividad_coordinador ac JOIN actividad a ON a.id_actividad = ac.id_actividad
            WHERE ac.id_coordinador = %s AND ac.activo = 1 AND a.estado = 'en_curso') AS en_curso,
          (SELECT COUNT(*) FROM actividad_coordinador ac JOIN actividad a ON a.id_actividad = ac.id_actividad
            WHERE ac.id_coordinador = %s AND ac.activo = 1 AND a.estado = 'programada'
              AND a.fecha >= CURDATE()) AS programadas,
          (SELECT COUNT(*) FROM donacion d
            WHERE d.id_coordinador_recojo = %s AND d.estado = 'confirmada' AND d.estado_recojo = 'asignado') AS recojos
    """, (id_coordinador, id_coordinador, id_coordinador), uno=True)


def proximas_actividades(id_coordinador, cantidad):
    return _consultar("""
        SELECT a.nombre, a.fecha, a.hora_inicio, a.hora_fin, a.estado,
               (SELECT COUNT(*) FROM postulacion p WHERE p.id_actividad = a.id_actividad
                   AND p.estado = 'aceptada') AS aceptados
        FROM actividad_coordinador ac JOIN actividad a ON a.id_actividad = ac.id_actividad
        WHERE ac.id_coordinador = %s AND ac.activo = 1
          AND (a.estado = 'en_curso' OR (a.estado = 'programada' AND a.fecha >= CURDATE()))
        ORDER BY (a.estado = 'en_curso') DESC, a.fecha, a.hora_inicio
        LIMIT %s
    """, (id_coordinador, cantidad))
