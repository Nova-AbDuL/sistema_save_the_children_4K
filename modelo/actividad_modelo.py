# Modelo de actividades y postulaciones del voluntario
# Solo tiene SQL, las reglas están en el controlador

from modelo.conexion import conectar


def _consultar(sql, parametros, uno=False):
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, parametros)
        return cursor.fetchone() if uno else cursor.fetchall()
    finally:
        conexion.close()


def listar_abiertas(id_voluntario):
    #Actividades programadas o en curso, con los aceptados y el estado de la postulación del voluntario
    sql = """
        SELECT a.id_actividad, a.nombre, a.descripcion, a.fecha, a.hora_inicio, a.hora_fin,
               a.cupo, a.estado, a.imagen,
               c.nombre AS categoria, c.color,
               l.nombre AS lugar, l.macrodistrito,
               (SELECT COUNT(*) FROM postulacion p
                 WHERE p.id_actividad = a.id_actividad AND p.estado = 'aceptada') AS aceptados,
               (SELECT p2.estado FROM postulacion p2
                 WHERE p2.id_actividad = a.id_actividad AND p2.id_voluntario = %s) AS mi_estado
        FROM actividad a
        JOIN categoria_actividad c ON c.id_categoria = a.id_categoria
        JOIN lugar l ON l.id_lugar = a.id_lugar
        WHERE a.estado IN ('programada', 'en_curso')
        ORDER BY a.fecha, a.hora_inicio
    """
    return _consultar(sql, (id_voluntario,))


def buscar_actividad(id_actividad):
    """Estado, cupo y aceptados de una actividad para validar antes de postular"""
    sql = """
        SELECT a.id_actividad, a.nombre, a.estado, a.cupo,
               (SELECT COUNT(*) FROM postulacion p
                 WHERE p.id_actividad = a.id_actividad AND p.estado = 'aceptada') AS aceptados
        FROM actividad a
        WHERE a.id_actividad = %s
    """
    return _consultar(sql, (id_actividad,), uno=True)


def existe_postulacion(id_voluntario, id_actividad):
    """Una postulación cancelada no cuenta, puede volver a postularse"""
    sql = """
        SELECT 1 AS existe FROM postulacion
        WHERE id_voluntario = %s AND id_actividad = %s AND estado <> 'cancelada' LIMIT 1
    """
    return _consultar(sql, (id_voluntario, id_actividad), uno=True) is not None


def crear_postulacion(id_voluntario, id_actividad, motivo):
    #Guarda la postulación
    #El estado, el origen y la fecha los pone MySQL con los valores por defecto
    #Si ya había una cancelada se vuelve a abrir en vez de crear otra
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            UPDATE postulacion
            SET estado = 'pendiente', motivo = %s, observacion = NULL, origen = 'voluntario',
                id_admin_resuelve = NULL, fecha_resolucion = NULL, fecha_postulacion = NOW()
            WHERE id_voluntario = %s AND id_actividad = %s AND estado = 'cancelada'
        """, (motivo, id_voluntario, id_actividad))
        if cursor.rowcount == 0:
            cursor.execute("INSERT INTO postulacion (id_voluntario, id_actividad, motivo) VALUES (%s, %s, %s)",
                           (id_voluntario, id_actividad, motivo))
        conexion.commit()
    finally:
        conexion.close()


def listar_postulaciones(id_voluntario):
    #Todas las postulaciones del voluntario, de la más nueva a la más antigua
    sql = """
        SELECT p.id_postulacion, p.estado, p.origen, p.fecha_postulacion, p.fecha_resolucion,
               p.observacion, a.nombre, a.fecha, a.hora_inicio, a.hora_fin,
               a.estado AS estado_actividad, a.imagen, l.nombre AS lugar, c.color
        FROM postulacion p
        JOIN actividad a ON a.id_actividad = p.id_actividad
        JOIN lugar l ON l.id_lugar = a.id_lugar
        JOIN categoria_actividad c ON c.id_categoria = a.id_categoria
        WHERE p.id_voluntario = %s
        ORDER BY p.fecha_postulacion DESC, p.id_postulacion DESC
    """
    return _consultar(sql, (id_voluntario,))


def buscar_postulacion(id_postulacion):
    sql = "SELECT id_postulacion, id_voluntario, estado FROM postulacion WHERE id_postulacion = %s"
    return _consultar(sql, (id_postulacion,), uno=True)


def cancelar_postulacion(id_postulacion):
    #El voluntario cancela su postulación pendiente, pasa a cancelada
    sql = """
        UPDATE postulacion SET estado = 'cancelada', observacion = 'Retirada por el voluntario'
        WHERE id_postulacion = %s AND estado = 'pendiente'
    """
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute(sql, (id_postulacion,))
        conexion.commit()
    finally:
        conexion.close()
