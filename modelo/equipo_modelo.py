# Modelo del equipo de voluntarios de las actividades de un coordinador, solo SQL
# Para añadir un voluntario se usa admin_postulacion_modelo.designar

from modelo.conexion import conectar

_NOMBRE = "CONCAT(u.nombres, ' ', u.apellido_paterno, ' ', COALESCE(u.apellido_materno, ''))"


def _consultar(sql, parametros, uno=False):
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, parametros)
        return cursor.fetchone() if uno else cursor.fetchall()
    finally:
        conexion.close()


def actividades_programadas(id_coordinador):
    """Actividades programadas del coordinador con su cupo y aceptados"""
    return _consultar("""
        SELECT a.id_actividad, a.nombre, a.fecha, a.hora_inicio, a.hora_fin, a.cupo,
               (SELECT COUNT(*) FROM postulacion p
                 WHERE p.id_actividad = a.id_actividad AND p.estado = 'aceptada') AS aceptados
        FROM actividad a
        JOIN actividad_coordinador ac ON ac.id_actividad = a.id_actividad
        WHERE ac.id_coordinador = %s AND ac.activo = 1 AND a.estado = 'programada'
        ORDER BY a.fecha, a.hora_inicio
    """, (id_coordinador,))


def obtener_actividad(id_actividad):
    return _consultar("""
        SELECT a.id_actividad, a.nombre, a.fecha, a.hora_inicio, a.hora_fin, a.cupo, a.estado,
               (SELECT COUNT(*) FROM postulacion p
                 WHERE p.id_actividad = a.id_actividad AND p.estado = 'aceptada') AS aceptados
        FROM actividad a WHERE a.id_actividad = %s
    """, (id_actividad,), uno=True)


def listar_aceptados(id_actividad):
    """Voluntarios aceptados en la actividad y cómo entraron"""
    return _consultar(f"""
        SELECT v.id_voluntario, {_NOMBRE} AS nombre, u.cedula, p.origen
        FROM postulacion p
        JOIN voluntario v ON v.id_voluntario = p.id_voluntario
        JOIN usuario u ON u.id_usuario = v.id_usuario
        WHERE p.id_actividad = %s AND p.estado = 'aceptada'
        ORDER BY u.apellido_paterno, u.nombres
    """, (id_actividad,))
