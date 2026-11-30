# Modelo de postulaciones para el administrador
# Listar, aceptar, rechazar y designar
# Solo tiene SQL, las reglas están en el controlador
# Cada cambio anota la bitácora en la misma transacción
# El cupo se revisa dentro de la transacción con FOR UPDATE
# para que dos administradores no llenen la misma actividad a la vez

from modelo import detalle_modelo
from modelo.conexion import conectar

_NOMBRE = "CONCAT(u.nombres, ' ', u.apellido_paterno, ' ', COALESCE(u.apellido_materno, ''))"


def _consultar(sql, parametros=(), uno=False):
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, parametros)
        return cursor.fetchone() if uno else cursor.fetchall()
    finally:
        conexion.close()


def _bitacora(cursor, id_usuario, accion, id_postulacion, detalle, cambios=None):
    detalle_modelo.anotar(cursor, id_usuario, accion, "postulacion", id_postulacion, detalle, cambios)


# consultas

def listar(estado=None, id_actividad=None, texto=""):
    """Postulaciones con el nombre del voluntario y de la actividad
    Si estado e id_actividad son None trae todas, texto busca en voluntario y actividad"""
    sql = f"""
        SELECT p.id_postulacion, p.estado, p.origen, p.fecha_postulacion,
               {_NOMBRE} AS voluntario, a.nombre AS actividad, a.fecha
        FROM postulacion p
        JOIN voluntario v ON v.id_voluntario = p.id_voluntario
        JOIN usuario u ON u.id_usuario = v.id_usuario
        JOIN actividad a ON a.id_actividad = p.id_actividad
        WHERE (%s IS NULL OR p.estado = %s)
          AND (%s IS NULL OR p.id_actividad = %s)
          AND (%s = '' OR CONCAT({_NOMBRE}, ' ', a.nombre) LIKE CONCAT('%%', %s, '%%'))
        ORDER BY p.fecha_postulacion DESC, p.id_postulacion DESC
    """
    return _consultar(sql, (estado, estado, id_actividad, id_actividad, texto, texto))


def contar_por_estado(id_actividad=None):
    """Cuenta las postulaciones por estado"""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            SELECT estado, COUNT(*) FROM postulacion
            WHERE (%s IS NULL OR id_actividad = %s) GROUP BY estado
        """, (id_actividad, id_actividad))
        return {estado: cantidad for estado, cantidad in cursor.fetchall()}
    finally:
        conexion.close()


def obtener(id_postulacion):
    sql = f"""
        SELECT p.id_postulacion, p.estado, p.origen, p.motivo, p.observacion,
               p.fecha_postulacion, p.fecha_resolucion,
               {_NOMBRE} AS voluntario, v.estado AS estado_voluntario, u.telefono,
               a.id_actividad, a.nombre AS actividad, a.estado AS estado_actividad,
               a.fecha, a.hora_inicio, a.hora_fin, a.cupo,
               (SELECT COUNT(*) FROM postulacion q
                 WHERE q.id_actividad = a.id_actividad AND q.estado = 'aceptada') AS aceptadas
        FROM postulacion p
        JOIN voluntario v ON v.id_voluntario = p.id_voluntario
        JOIN usuario u ON u.id_usuario = v.id_usuario
        JOIN actividad a ON a.id_actividad = p.id_actividad
        WHERE p.id_postulacion = %s
    """
    return _consultar(sql, (id_postulacion,), uno=True)


def listar_actividades_filtro():
    """Actividades que tienen o pueden tener postulaciones, menos las canceladas"""
    return _consultar("""
        SELECT id_actividad, nombre, fecha FROM actividad
        WHERE estado <> 'cancelada' ORDER BY fecha DESC, id_actividad DESC
    """)


def listar_actividades_programadas():
    """Actividades a las que todavía se puede designar a alguien"""
    return _consultar("""
        SELECT a.id_actividad, a.nombre, a.fecha, a.cupo,
               (SELECT COUNT(*) FROM postulacion p
                 WHERE p.id_actividad = a.id_actividad AND p.estado = 'aceptada') AS aceptadas
        FROM actividad a WHERE a.estado = 'programada' ORDER BY a.fecha, a.hora_inicio
    """)


def listar_voluntarios_designables(id_actividad):
    """Voluntarios aprobados que todavía no tienen postulación en esa actividad"""
    sql = f"""
        SELECT v.id_voluntario, {_NOMBRE} AS nombre, u.cedula
        FROM voluntario v
        JOIN usuario u ON u.id_usuario = v.id_usuario
        WHERE v.estado = 'aprobado'
          AND NOT EXISTS (SELECT 1 FROM postulacion p
                          WHERE p.id_voluntario = v.id_voluntario AND p.id_actividad = %s
                            AND p.estado <> 'cancelada')
        ORDER BY u.apellido_paterno, u.nombres
    """
    return _consultar(sql, (id_actividad,))


# cambios

def resolver(id_postulacion, nuevo_estado, observacion, id_usuario, accion, detalle):
    """Acepta o rechaza una postulación pendiente
    Devuelve ok, ya (ya no estaba pendiente), actividad (ya no está programada)
    o cupo (no quedan cupos), los dos últimos solo al aceptar"""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            SELECT p.estado, a.id_actividad, a.estado, a.cupo
            FROM postulacion p JOIN actividad a ON a.id_actividad = p.id_actividad
            WHERE p.id_postulacion = %s FOR UPDATE
        """, (id_postulacion,))
        fila = cursor.fetchone()
        if fila is None or fila[0] != "pendiente":
            conexion.rollback()
            return "ya"
        _, id_actividad, estado_actividad, cupo = fila
        if nuevo_estado == "aceptada":
            if estado_actividad != "programada":
                conexion.rollback()
                return "actividad"
            cursor.execute("SELECT COUNT(*) FROM postulacion WHERE id_actividad = %s AND estado = 'aceptada'",
                           (id_actividad,))
            if cursor.fetchone()[0] >= cupo:
                conexion.rollback()
                return "cupo"
        # El disparador trg_postulacion_resolucion pone fecha_resolucion
        cursor.execute("""
            UPDATE postulacion
            SET estado = %s, id_admin_resuelve = %s, observacion = %s
            WHERE id_postulacion = %s
        """, (nuevo_estado, id_usuario, observacion, id_postulacion))
        _bitacora(cursor, id_usuario, accion, id_postulacion, detalle, [("estado", "pendiente", nuevo_estado)])
        conexion.commit()
        return "ok"
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def designar(id_voluntario, id_actividad, id_usuario, nombre_admin, origen="administrador"):
    """Un administrador o coordinador pone a un voluntario en una actividad
    La postulación queda aceptada y se respeta el cupo
    Devuelve ok, actividad, voluntario o cupo
    Si ya tenía postulación MySQL da IntegrityError
    nombre_admin se usa para el detalle de la bitácora"""
    quien = "coordinador" if origen == "coordinador" else "administrador"
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT estado, cupo, nombre FROM actividad WHERE id_actividad = %s FOR UPDATE", (id_actividad,))
        fila = cursor.fetchone()
        if fila is None or fila[0] != "programada":
            conexion.rollback()
            return "actividad"
        cursor.execute(f"SELECT v.estado, {_NOMBRE} FROM voluntario v JOIN usuario u ON u.id_usuario = v.id_usuario WHERE v.id_voluntario = %s", (id_voluntario,))
        voluntario = cursor.fetchone()
        if voluntario is None or voluntario[0] != "aprobado":
            conexion.rollback()
            return "voluntario"
        cursor.execute("SELECT COUNT(*) FROM postulacion WHERE id_actividad = %s AND estado = 'aceptada'",
                       (id_actividad,))
        if cursor.fetchone()[0] >= fila[1]:
            conexion.rollback()
            return "cupo"
        # Entra ya aceptada, el disparador solo actúa en cambios de estado
        # por eso aquí se pone fecha_resolucion
        # Si tenía una cancelada se vuelve a abrir ya aceptada
        cursor.execute("""
            SELECT id_postulacion FROM postulacion
            WHERE id_voluntario = %s AND id_actividad = %s AND estado = 'cancelada' FOR UPDATE
        """, (id_voluntario, id_actividad))
        cancelada = cursor.fetchone()
        if cancelada is not None:
            id_postulacion = cancelada[0]
            cursor.execute("""
                UPDATE postulacion
                SET estado = 'aceptada', id_admin_resuelve = %s, fecha_postulacion = NOW(), fecha_resolucion = NOW(),
                    observacion = %s, origen = %s, motivo = NULL
                WHERE id_postulacion = %s
            """, (id_usuario, f"Designado por el {quien}", origen, id_postulacion))
        else:
            cursor.execute("""
                INSERT INTO postulacion (id_voluntario, id_actividad, estado, id_admin_resuelve,
                                         fecha_resolucion, observacion, origen)
                VALUES (%s, %s, 'aceptada', %s, NOW(), %s, %s)
            """, (id_voluntario, id_actividad, id_usuario, f"Designado por el {quien}", origen))
            id_postulacion = cursor.lastrowid
        detalle = f"{nombre_admin} designó a {voluntario[1].strip()} en {fila[2]}"
        _bitacora(cursor, id_usuario, "Designar voluntario" if origen == "administrador" else "Añadir voluntario",
                   id_postulacion, detalle[:255])
        conexion.commit()
        return "ok"
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
