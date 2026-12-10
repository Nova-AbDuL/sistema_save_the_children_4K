# MODELO de reportes: solo consultas SQL que suman y agrupan. No cambia datos (salvo anotar
# en la bitácora cuando se exporta un reporte). desde y hasta son AAAA-MM-DD o "" (sin límite).

from modelo.conexion import conectar

# Una sesión necesita al menos esta cantidad de asistencias marcadas para entrar al reporte de retención
# (con 2 o 3 personas el porcentaje no dice nada).
MIN_MARCADOS_SESION = 5


def _consultar(sql, parametros=()):
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, parametros)
        return cursor.fetchall()
    finally:
        conexion.close()


def horas_por_voluntario(desde, hasta):
    """Por cada voluntario con asistencia marcada en actividades del período:
    presencias con salida, horas (salida - entrada) y ausencias."""
    return _consultar("""
        SELECT CONCAT(u.nombres, ' ', u.apellido_paterno, ' ', COALESCE(u.apellido_materno, '')) AS nombre,
               u.cedula,
               COALESCE(SUM(a.estado = 'presente' AND a.hora_salida IS NOT NULL), 0) AS actividades,
               COALESCE(ROUND(SUM(CASE WHEN a.estado = 'presente' AND a.hora_salida IS NOT NULL
                                       THEN TIME_TO_SEC(TIMEDIFF(a.hora_salida, a.hora_entrada)) END) / 3600, 1), 0) AS horas,
               COALESCE(SUM(a.estado = 'ausente'), 0) AS faltas
        FROM voluntario v
        JOIN usuario u ON u.id_usuario = v.id_usuario
        JOIN postulacion p ON p.id_voluntario = v.id_voluntario AND p.estado = 'aceptada'
        JOIN actividad ac ON ac.id_actividad = p.id_actividad
        JOIN asistencia a ON a.id_postulacion = p.id_postulacion
        WHERE (%s IS NULL OR ac.fecha >= %s) AND (%s IS NULL OR ac.fecha <= %s)
        GROUP BY v.id_voluntario, u.nombres, u.apellido_paterno, u.apellido_materno, u.cedula
        ORDER BY horas DESC, nombre
    """, (desde or None, desde or None, hasta or None, hasta or None))


def participacion_por_actividad(desde, hasta):
    return _consultar("""
        SELECT ac.nombre, ac.fecha, ac.estado, ac.cupo,
               COUNT(p.id_postulacion) AS aceptados,
               COALESCE(SUM(a.estado = 'presente'), 0) AS presentes,
               COALESCE(SUM(a.estado = 'ausente'), 0) AS ausentes,
               COALESCE(SUM(a.estado = 'justificada'), 0) AS justificadas,
               COALESCE(ROUND(SUM(CASE WHEN a.estado = 'presente' AND a.hora_salida IS NOT NULL
                                       THEN TIME_TO_SEC(TIMEDIFF(a.hora_salida, a.hora_entrada)) END) / 3600, 1), 0) AS horas
        FROM actividad ac
        LEFT JOIN postulacion p ON p.id_actividad = ac.id_actividad AND p.estado = 'aceptada'
        LEFT JOIN asistencia a ON a.id_postulacion = p.id_postulacion
        WHERE (%s IS NULL OR ac.fecha >= %s) AND (%s IS NULL OR ac.fecha <= %s)
        GROUP BY ac.id_actividad, ac.nombre, ac.fecha, ac.estado, ac.cupo
        ORDER BY ac.fecha DESC, ac.nombre
    """, (desde or None, desde or None, hasta or None, hasta or None))


def donaciones_dinero(desde, hasta):
    """Solo las confirmadas, por mes y moneda."""
    return _consultar("""
        SELECT CONCAT(YEAR(fecha), '-', LPAD(MONTH(fecha), 2, '0')) AS mes, moneda, COUNT(*) AS cantidad, SUM(monto) AS total
        FROM donacion
        WHERE tipo = 'dinero' AND estado = 'confirmada'
          AND (%s IS NULL OR fecha >= %s) AND (%s IS NULL OR fecha <= %s)
        GROUP BY mes, moneda
        ORDER BY mes DESC, moneda
    """, (desde or None, desde or None, hasta or None, hasta or None))


def donaciones_especie(desde, hasta):
    """Solo las confirmadas, por tipo (ropa, alimentos, insumos, otro)."""
    return _consultar("""
        SELECT tipo, COUNT(*) AS cantidad,
               COALESCE(SUM(modalidad_entrega = 'recojo_domicilio'), 0) AS con_recojo,
               COALESCE(SUM(estado_recojo = 'recogido'), 0) AS recogidos,
               COALESCE(SUM(estado_recojo IN ('solicitado', 'asignado')), 0) AS por_recoger
        FROM donacion
        WHERE tipo <> 'dinero' AND estado = 'confirmada'
          AND (%s IS NULL OR fecha >= %s) AND (%s IS NULL OR fecha <= %s)
        GROUP BY tipo
        ORDER BY cantidad DESC
    """, (desde or None, desde or None, hasta or None, hasta or None))


def voluntarios_por_estado(desde, hasta):
    """Cuántos voluntarios hay en cada estado. El período filtra por la fecha de registro."""
    return _consultar("""
        SELECT estado, COUNT(*) AS cantidad
        FROM voluntario
        WHERE (%s IS NULL OR DATE(fecha_registro) >= %s) AND (%s IS NULL OR DATE(fecha_registro) <= %s)
        GROUP BY estado
    """, (desde or None, desde or None, hasta or None, hasta or None))


def asistencia_por_sesion(desde, hasta):
    """Una fila por actividad FINALIZADA con al menos MIN_MARCADOS_SESION asistencias marcadas, de la más
    antigua a la más reciente: cuántos tienen asistencia marcada y cuántos estuvieron presentes."""
    return _consultar("""
        SELECT ac.nombre, ac.fecha,
               COUNT(a.id_asistencia) AS marcados,
               COALESCE(SUM(a.estado = 'presente'), 0) AS presentes
        FROM actividad ac
        JOIN postulacion p ON p.id_actividad = ac.id_actividad AND p.estado = 'aceptada'
        JOIN asistencia a ON a.id_postulacion = p.id_postulacion
        WHERE ac.estado = 'finalizada'
          AND (%s IS NULL OR ac.fecha >= %s) AND (%s IS NULL OR ac.fecha <= %s)
        GROUP BY ac.id_actividad, ac.nombre, ac.fecha
        HAVING COUNT(a.id_asistencia) >= %s
        ORDER BY ac.fecha, ac.id_actividad
    """, (desde or None, desde or None, hasta or None, hasta or None, MIN_MARCADOS_SESION))


def anotar_bitacora(id_usuario, accion, detalle):
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            INSERT INTO bitacora (id_usuario, accion, tabla_afectada, id_registro, detalle)
            VALUES (%s, %s, 'reporte', NULL, %s)
        """, (id_usuario, accion, detalle[:255]))
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
