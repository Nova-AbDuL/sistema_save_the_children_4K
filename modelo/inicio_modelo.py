# Modelo de la pantalla de Inicio del administrador, solo consultas de conteo y listas cortas

from modelo.conexion import conectar


def _consultar(sql, parametros=(), uno=False):
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, parametros)
        return cursor.fetchone() if uno else cursor.fetchall()
    finally:
        conexion.close()


def contar():
    """Todos los números de las tarjetas en una sola consulta"""
    return _consultar("""
        SELECT
          (SELECT COUNT(*) FROM voluntario WHERE estado = 'pendiente') AS voluntarios_pendientes,
          (SELECT COUNT(*) FROM voluntario WHERE estado = 'aprobado') AS voluntarios_aprobados,
          (SELECT COUNT(*) FROM postulacion WHERE estado = 'pendiente') AS postulaciones_pendientes,
          (SELECT COUNT(*) FROM donacion WHERE estado = 'pendiente') AS donaciones_pendientes,
          (SELECT COUNT(*) FROM actividad WHERE estado IN ('programada', 'en_curso')) AS actividades_activas,
          (SELECT COALESCE(ROUND(SUM(TIME_TO_SEC(TIMEDIFF(a.hora_salida, a.hora_entrada))) / 3600, 1), 0)
             FROM asistencia a
             JOIN postulacion p ON p.id_postulacion = a.id_postulacion
             JOIN actividad ac ON ac.id_actividad = p.id_actividad
            WHERE a.estado = 'presente' AND a.hora_salida IS NOT NULL
              AND YEAR(ac.fecha) = YEAR(CURDATE()) AND MONTH(ac.fecha) = MONTH(CURDATE())) AS horas_mes
    """, uno=True)


def donado_este_mes():
    """Dinero confirmado del mes actual por moneda"""
    return _consultar("""
        SELECT moneda, SUM(monto) AS total FROM donacion
        WHERE tipo = 'dinero' AND estado = 'confirmada'
          AND YEAR(fecha) = YEAR(CURDATE()) AND MONTH(fecha) = MONTH(CURDATE())
        GROUP BY moneda ORDER BY moneda
    """)


def proximas_actividades(cantidad):
    """Actividades en curso y próximas programadas con sus cupos ocupados"""
    return _consultar("""
        SELECT ac.nombre, ac.fecha, ac.hora_inicio, ac.estado, ac.cupo,
               (SELECT COUNT(*) FROM postulacion p
                 WHERE p.id_actividad = ac.id_actividad AND p.estado = 'aceptada') AS aceptados
        FROM actividad ac
        WHERE ac.estado = 'en_curso' OR (ac.estado = 'programada' AND ac.fecha >= CURDATE())
        ORDER BY (ac.estado = 'en_curso') DESC, ac.fecha, ac.hora_inicio
        LIMIT %s
    """, (cantidad,))


def ultimos_movimientos(cantidad):
    return _consultar("""
        SELECT b.fecha, b.accion, b.detalle, u.usuario
        FROM bitacora b JOIN usuario u ON u.id_usuario = b.id_usuario
        ORDER BY b.fecha DESC, b.id_bitacora DESC LIMIT %s
    """, (cantidad,))
