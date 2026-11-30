# Modelo de la tabla usuario, solo consultas SQL
# Todas usan %s para los datos, nunca se pega el texto del usuario en el SQL

from modelo.conexion import conectar


def buscar_usuario(nombre_usuario):
    """Busca un usuario por su nombre, devuelve un diccionario o None
    Si es voluntario también trae su id_voluntario"""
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
    """Guarda la fecha y hora del último ingreso
    Se pone fecha_actualizacion = fecha_actualizacion para que MySQL no la cambie"""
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
    """Anota un inicio de sesión o un intento fallido en la bitácora"""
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
    """Busca una cuenta por su correo, devuelve un diccionario o None"""
    sql = "SELECT id_usuario, usuario, activo FROM usuario WHERE correo = %s"
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, (correo,))
        return cursor.fetchone()
    finally:
        conexion.close()


def cambiar_contrasena(id_usuario, contrasena_cifrada):
    """Guarda la nueva contraseña ya cifrada con bcrypt"""
    sql = "UPDATE usuario SET contrasena = %s WHERE id_usuario = %s"
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute(sql, (contrasena_cifrada, id_usuario))
        conexion.commit()
    finally:
        conexion.close()


def existe_usuario(nombre_usuario):
    """True si ya hay una cuenta con ese usuario"""
    return _existe("SELECT 1 FROM usuario WHERE usuario = %s LIMIT 1", nombre_usuario)


def existe_cedula(cedula):
    """True si ya hay una persona con esa cédula"""
    return _existe("SELECT 1 FROM usuario WHERE cedula = %s LIMIT 1", cedula)


def existe_correo(correo):
    """True si ya hay una cuenta con ese correo"""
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
    """Datos de la cuenta y su rol para la ventana de perfil del administrador"""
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
