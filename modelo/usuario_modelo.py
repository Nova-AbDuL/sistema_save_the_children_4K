# Modelo de la tabla usuario
from modelo.conexion import conectar


def buscar_usuario(nombre_usuario):
    sql = """
        SELECT u.id_usuario, u.id_rol, u.usuario, u.contrasena, u.correo, u.activo,
               u.nombres, u.apellido_paterno, v.id_voluntario
        FROM usuario u
        LEFT JOIN voluntario v ON v.id_usuario = u.id_usuario
        WHERE u.usuario = %s
    """
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, (nombre_usuario,))
        return cursor.fetchone()
    finally:
        conexion.close()


def actualizar_ultimo_acceso(id_usuario):
    sql = """
        UPDATE usuario
        SET ultimo_acceso = NOW(), fecha_actualizacion = fecha_actualizacion
        WHERE id_usuario = %s
    """
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute(sql, (id_usuario,))
        conexion.commit()
    finally:
        conexion.close()


def anotar_bitacora(id_usuario, accion, detalle):
    sql = """
        INSERT INTO bitacora (id_usuario, accion, tabla_afectada, id_registro, detalle)
        VALUES (%s, %s, 'usuario', %s, %s)
    """
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute(sql, (id_usuario, accion, id_usuario, detalle))
        conexion.commit()
    finally:
        conexion.close()


def buscar_por_correo(correo):
    sql = "SELECT id_usuario, usuario, activo FROM usuario WHERE correo = %s"
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, (correo,))
        return cursor.fetchone()
    finally:
        conexion.close()


def cambiar_contrasena(id_usuario, contrasena_cifrada):
    sql = "UPDATE usuario SET contrasena = %s WHERE id_usuario = %s"
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute(sql, (contrasena_cifrada, id_usuario))
        conexion.commit()
    finally:
        conexion.close()


def existe_usuario(nombre_usuario):
    return _existe("SELECT 1 FROM usuario WHERE usuario = %s LIMIT 1", nombre_usuario)


def existe_cedula(cedula):
    return _existe("SELECT 1 FROM usuario WHERE cedula = %s LIMIT 1", cedula)


def existe_correo(correo):
    return _existe("SELECT 1 FROM usuario WHERE correo = %s LIMIT 1", correo)


def _existe(sql, valor):
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute(sql, (valor,))
        return cursor.fetchone() is not None
    finally:
        conexion.close()


def obtener_cuenta(id_usuario):
    sql = """
        SELECT u.usuario, u.correo, u.ultimo_acceso, u.fecha_creacion, r.nombre AS rol
        FROM usuario u
        JOIN rol r ON r.id_rol = u.id_rol
        WHERE u.id_usuario = %s
    """
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, (id_usuario,))
        return cursor.fetchone()
    finally:
        conexion.close()
