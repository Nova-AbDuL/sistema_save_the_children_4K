# Modelo de la bitácora, solo lectura
# Las otras pantallas escriben en ella y aquí solo se consulta

from modelo.conexion import conectar

LIMITE = 500  # máximo de filas que se traen


def _consultar(sql, parametros=()):
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, parametros)
        return cursor.fetchall()
    finally:
        conexion.close()


def listar_usuarios():
    """Usuarios que tienen movimientos en la bitácora"""
    return _consultar("""
        SELECT DISTINCT u.id_usuario, u.usuario FROM bitacora b
        JOIN usuario u ON u.id_usuario = b.id_usuario ORDER BY u.usuario
    """)


def listar_acciones():
    return _consultar("SELECT DISTINCT accion FROM bitacora ORDER BY accion")


def listar(id_usuario=None, accion=None, desde="", hasta="", texto=""):
    """Movimientos más recientes primero
    desde y hasta son fechas o vacío, texto busca en el detalle"""
    return _consultar("""
        SELECT b.id_bitacora, b.fecha, b.accion, b.tabla_afectada, b.id_registro, b.detalle, u.usuario
        FROM bitacora b JOIN usuario u ON u.id_usuario = b.id_usuario
        WHERE (%s IS NULL OR b.id_usuario = %s)
          AND (%s IS NULL OR b.accion = %s)
          AND (%s IS NULL OR DATE(b.fecha) >= %s)
          AND (%s IS NULL OR DATE(b.fecha) <= %s)
          AND (%s = '' OR b.detalle LIKE CONCAT('%%', %s, '%%'))
        ORDER BY b.fecha DESC, b.id_bitacora DESC
        LIMIT %s
    """, (id_usuario, id_usuario, accion, accion, desde or None, desde or None, hasta or None, hasta or None, texto, texto, LIMITE))
