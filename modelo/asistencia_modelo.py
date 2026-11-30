# Modelo de asistencia y faltas, solo SQL, las reglas están en el controlador
# La asistencia solo se marca en actividades en_curso
# Cada guardado anota la bitácora

from modelo import falta_modelo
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


# actividades

def listar_actividades(estado, id_coordinador=None):
    """Actividades en_curso o finalizadas con los aceptados y cuántos ya están marcados
    Si se pasa id_coordinador solo trae las de ese coordinador"""
    sql = """
        SELECT a.id_actividad, a.nombre, a.fecha, a.hora_inicio, a.hora_fin, a.estado,
               (SELECT COUNT(*) FROM postulacion p
                 WHERE p.id_actividad = a.id_actividad AND p.estado = 'aceptada') AS aceptados,
               (SELECT COUNT(*) FROM postulacion p JOIN asistencia s ON s.id_postulacion = p.id_postulacion
                 WHERE p.id_actividad = a.id_actividad AND p.estado = 'aceptada') AS marcados
        FROM actividad a
        WHERE a.estado = %s
          AND (%s IS NULL OR EXISTS (SELECT 1 FROM actividad_coordinador ac
                                      WHERE ac.id_actividad = a.id_actividad AND ac.id_coordinador = %s
                                        AND ac.activo = 1))
        ORDER BY a.fecha DESC, a.hora_inicio DESC
    """
    return _consultar(sql, (estado, id_coordinador, id_coordinador))


def contar_por_estado(id_coordinador=None):
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            SELECT a.estado, COUNT(*) FROM actividad a
            WHERE a.estado IN ('en_curso', 'finalizada')
              AND (%s IS NULL OR EXISTS (SELECT 1 FROM actividad_coordinador ac
                                          WHERE ac.id_actividad = a.id_actividad AND ac.id_coordinador = %s
                                            AND ac.activo = 1))
            GROUP BY a.estado
        """, (id_coordinador, id_coordinador))
        return {estado: cantidad for estado, cantidad in cursor.fetchall()}
    finally:
        conexion.close()


def es_coordinador_de(id_actividad, id_coordinador):
    """Revisa si el coordinador tiene asignada la actividad"""
    return _consultar("""
        SELECT 1 AS si FROM actividad_coordinador
        WHERE id_actividad = %s AND id_coordinador = %s AND activo = 1
    """, (id_actividad, id_coordinador), uno=True) is not None


def obtener_actividad(id_actividad):
    return _consultar("""
        SELECT id_actividad, nombre, fecha, hora_inicio, hora_fin, estado
        FROM actividad WHERE id_actividad = %s
    """, (id_actividad,), uno=True)


def listar_hoja(id_actividad):
    """Un renglón por cada voluntario aceptado con su asistencia
    y sus faltas sin justificar"""
    sql = f"""
        SELECT p.id_postulacion, v.id_voluntario, {_NOMBRE} AS nombre,
               s.estado, s.hora_entrada, s.hora_salida, s.observacion,
               (SELECT COUNT(*) FROM falta_voluntario f
                 WHERE f.id_voluntario = v.id_voluntario AND f.estado = 'vigente') AS faltas
        FROM postulacion p
        JOIN voluntario v ON v.id_voluntario = p.id_voluntario
        JOIN usuario u ON u.id_usuario = v.id_usuario
        LEFT JOIN asistencia s ON s.id_postulacion = p.id_postulacion
        WHERE p.id_actividad = %s AND p.estado = 'aceptada'
        ORDER BY u.apellido_paterno, u.nombres
    """
    return _consultar(sql, (id_actividad,))


def guardar_hoja(id_actividad, filas, id_usuario, detalle):
    """Guarda las asistencias marcadas en una sola transacción, más la bitácora
    filas es una lista de diccionarios
    Devuelve False si la actividad ya no está en_curso
    Si la asistencia es nueva o cambia de estado se actualiza el historial de faltas"""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT estado FROM actividad WHERE id_actividad = %s FOR UPDATE", (id_actividad,))
        fila_actividad = cursor.fetchone()
        if fila_actividad is None or fila_actividad[0] != "en_curso":
            conexion.rollback()
            return False
        cambios = []
        for f in filas:
            cursor.execute("SELECT id_asistencia, estado FROM asistencia WHERE id_postulacion = %s FOR UPDATE",
                           (f["id_postulacion"],))
            antes = cursor.fetchone()
            if antes is None or antes[1] != f["estado"]:
                cursor.execute("""
                    SELECT CONCAT(u.nombres, ' ', u.apellido_paterno)
                    FROM postulacion p JOIN voluntario v ON v.id_voluntario = p.id_voluntario
                    JOIN usuario u ON u.id_usuario = v.id_usuario
                    WHERE p.id_postulacion = %s
                """, (f["id_postulacion"],))
                nombre = (cursor.fetchone() or ("voluntario",))[0]
                cambios.append((f"Asistencia de {nombre}", None if antes is None else antes[1], f["estado"]))
            if antes is None:
                cursor.execute("""
                    INSERT INTO asistencia (id_postulacion, estado, hora_entrada, hora_salida, observacion)
                    VALUES (%s, %s, %s, %s, %s)
                """, (f["id_postulacion"], f["estado"], f["hora_entrada"], f["hora_salida"], f["observacion"]))
                falta_modelo.sincronizar(cursor, cursor.lastrowid, f["estado"])
            else:
                cursor.execute("""
                    UPDATE asistencia
                    SET estado = %s, hora_entrada = %s, hora_salida = %s, observacion = %s
                    WHERE id_postulacion = %s
                """, (f["estado"], f["hora_entrada"], f["hora_salida"], f["observacion"], f["id_postulacion"]))
                if antes[1] != f["estado"]:
                    falta_modelo.sincronizar(cursor, antes[0], f["estado"])
        detalle_modelo.anotar(cursor, id_usuario, "Guardar asistencia", "asistencia", id_actividad, detalle, cambios)
        conexion.commit()
        return True
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


# faltas

def listar_con_faltas(limite):
    """Voluntarios aprobados que llegaron al límite de faltas
    Usa la vista vista_faltas_vigentes"""
    sql = """
        SELECT id_voluntario, nombre_completo AS nombre, cedula, faltas_vigentes AS faltas
        FROM vista_faltas_vigentes
        WHERE faltas_vigentes >= %s
        ORDER BY faltas_vigentes DESC, nombre_completo
    """
    return _consultar(sql, (limite,))


def contar_faltas(id_voluntario):
    """Faltas vigentes del voluntario"""
    return _consultar("""
        SELECT COUNT(*) AS faltas FROM falta_voluntario
        WHERE id_voluntario = %s AND estado = 'vigente'
    """, (id_voluntario,), uno=True)["faltas"]


def obtener_voluntario(id_voluntario):
    return _consultar(f"SELECT v.id_voluntario, v.estado, {_NOMBRE} AS nombre FROM voluntario v "
                      "JOIN usuario u ON u.id_usuario = v.id_usuario WHERE v.id_voluntario = %s", (id_voluntario,), uno=True)


def reiniciar_faltas(id_voluntario, id_admin, motivo, detalle):
    """Reactiva a un voluntario que sigue aprobado
    Sus faltas vigentes pasan a anuladas, no se borran, y se guarda el motivo
    Devuelve False si ya no está aprobado"""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT estado FROM voluntario WHERE id_voluntario = %s FOR UPDATE", (id_voluntario,))
        fila = cursor.fetchone()
        if fila is None or fila[0] != "aprobado":
            conexion.rollback()
            return False
        anuladas = falta_modelo.anular_faltas(cursor, id_voluntario, id_admin, motivo, False)
        detalle_modelo.anotar(cursor, id_admin, "Reactivar voluntario (faltas)", "voluntario", id_voluntario, detalle,
                              [("faltas vigentes", anuladas, 0)])
        conexion.commit()
        return True
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


# finalizar actividad

def contar_sin_marcar(id_actividad):
    """Aceptados de la actividad que todavía no tienen asistencia"""
    return _consultar("""
        SELECT COUNT(*) AS cantidad
        FROM postulacion p LEFT JOIN asistencia s ON s.id_postulacion = p.id_postulacion
        WHERE p.id_actividad = %s AND p.estado = 'aceptada' AND s.id_asistencia IS NULL
    """, (id_actividad,), uno=True)["cantidad"]
