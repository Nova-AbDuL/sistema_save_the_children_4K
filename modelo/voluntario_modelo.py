# MODELO de la tabla voluntario.

from modelo import documento_modelo, falta_modelo
from modelo import detalle_modelo
from modelo.conexion import conectar


def registrar(d, documentos):
    """Crea la cuenta (usuario), el perfil (voluntario) y sus documentos (documento_usuario)
    en UNA transacción: o se guarda todo, o no se guarda nada.
    d es un diccionario con todos los datos ya validados.
    documentos: lista de (tipo, nombre_del_archivo)."""
    sql_usuario = """
        INSERT INTO usuario
            (id_rol, usuario, contrasena, cedula, extension_cedula, nombres, apellido_paterno,
             apellido_materno, telefono, correo)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    sql_voluntario = """
        INSERT INTO voluntario
            (id_usuario, estado, fecha_nacimiento, genero, direccion, ocupacion,
             contacto_emergencia, telefono_emergencia)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute(sql_usuario, (
            d["id_rol"], d["usuario"], d["contrasena"], d["cedula"], d["extension"], d["nombres"],
            d["apellido_paterno"], d["apellido_materno"], d["telefono"], d["correo"],
        ))
        id_usuario = cursor.lastrowid
        cursor.execute(sql_voluntario, (
            id_usuario, d["estado"], d["fecha_nacimiento"], d["genero"], d["direccion"],
            d["ocupacion"], d["contacto_emergencia"], d["telefono_emergencia"],
        ))
        documento_modelo.insertar(cursor, id_usuario, documentos, False)
        conexion.commit()
    except Exception:
        conexion.rollback()   # deshace el INSERT de usuario si el de voluntario falló
        raise
    finally:
        conexion.close()


def crear_por_admin(d, documentos, id_admin, aprobar, detalle):
    """El administrador crea la cuenta de un voluntario (usuario + voluntario + documentos verificados),
    en UNA transacción. Se inserta "pendiente" y, si aprobar=True, se pasa a "aprobado" en la misma
    transacción (así el trigger de aprobación pone la fecha y queda quién lo aprobó). Anota la bitácora.
    d: las mismas claves que registrar(). Devuelve el id_usuario."""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            INSERT INTO usuario
                (id_rol, usuario, contrasena, cedula, extension_cedula, nombres, apellido_paterno,
                 apellido_materno, telefono, correo, id_admin_crea)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (d["id_rol"], d["usuario"], d["contrasena"], d["cedula"], d["extension"], d["nombres"],
              d["apellido_paterno"], d["apellido_materno"], d["telefono"], d["correo"], id_admin))
        id_usuario = cursor.lastrowid
        cursor.execute("""
            INSERT INTO voluntario
                (id_usuario, estado, fecha_nacimiento, genero, direccion, ocupacion,
                 contacto_emergencia, telefono_emergencia)
            VALUES (%s, 'pendiente', %s, %s, %s, %s, %s, %s)
        """, (id_usuario, d["fecha_nacimiento"], d["genero"], d["direccion"], d["ocupacion"],
              d["contacto_emergencia"], d["telefono_emergencia"]))
        id_voluntario = cursor.lastrowid
        if aprobar:
            cursor.execute("""
                UPDATE voluntario SET estado = 'aprobado', id_admin_aprueba = %s
                WHERE id_voluntario = %s
            """, (id_admin, id_voluntario))
        if documentos:
            documento_modelo.insertar(cursor, id_usuario, documentos, True, id_admin)
        detalle_modelo.anotar(cursor, id_admin, "Crear voluntario", "voluntario", id_voluntario,
                              detalle[:255],
                              [("estado", None, "aprobado" if aprobar else "pendiente")])
        conexion.commit()
        return id_usuario
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def obtener_perfil(id_voluntario):
    """Todos los datos del voluntario y de su cuenta (para Mi perfil y para saber su estado)."""
    sql = """
        SELECT v.id_voluntario, v.id_usuario, v.estado, u.nombres, u.apellido_paterno, u.apellido_materno,
               u.cedula, u.extension_cedula, v.fecha_nacimiento, v.genero, u.telefono,
               v.direccion, v.ocupacion, v.contacto_emergencia, v.telefono_emergencia,
               v.fecha_registro, v.fecha_aprobacion, u.usuario, u.correo
        FROM voluntario v
        JOIN usuario u ON u.id_usuario = v.id_usuario
        WHERE v.id_voluntario = %s
    """
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, (id_voluntario,))
        return cursor.fetchone()
    finally:
        conexion.close()


def obtener_resumen_horas(id_voluntario):
    """Actividades realizadas y total de horas, leídos de la vista vista_horas_voluntario."""
    sql = """
        SELECT actividades_realizadas, total_horas
        FROM vista_horas_voluntario
        WHERE id_voluntario = %s
    """
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, (id_voluntario,))
        return cursor.fetchone()
    finally:
        conexion.close()


def listar_horas(id_voluntario):
    """Actividades a las que el voluntario asistió y ya tienen hora de salida.
    Las horas de cada una son hora_salida - hora_entrada (se calculan aquí, no se guardan)."""
    sql = """
        SELECT a.nombre, a.fecha, s.hora_entrada, s.hora_salida, l.nombre AS lugar,
               ROUND(TIME_TO_SEC(TIMEDIFF(s.hora_salida, s.hora_entrada)) / 3600, 1) AS horas
        FROM asistencia s
        JOIN postulacion p ON p.id_postulacion = s.id_postulacion
        JOIN actividad a ON a.id_actividad = p.id_actividad
        JOIN lugar l ON l.id_lugar = a.id_lugar
        WHERE p.id_voluntario = %s AND s.estado = 'presente' AND s.hora_salida IS NOT NULL
        ORDER BY a.fecha DESC
    """
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, (id_voluntario,))
        return cursor.fetchall()
    finally:
        conexion.close()


# ---------------------------------------------------------------- lo que usa el administrador

def listar_para_admin(estado=None, texto=""):
    """Lista de voluntarios. estado=None trae todos. texto busca en nombre, apellidos y cédula."""
    sql = """
        SELECT v.id_voluntario, v.estado, u.nombres, u.apellido_paterno, u.apellido_materno,
               u.cedula, u.extension_cedula, u.telefono, v.fecha_registro
        FROM voluntario v
        JOIN usuario u ON u.id_usuario = v.id_usuario
        WHERE (%s IS NULL OR v.estado = %s)
          AND (%s = '' OR CONCAT(u.nombres, ' ', u.apellido_paterno, ' ', COALESCE(u.apellido_materno, ''), ' ', u.cedula)
                          LIKE CONCAT('%%', %s, '%%'))
        ORDER BY v.fecha_registro DESC, v.id_voluntario DESC
    """
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, (estado, estado, texto, texto))
        return cursor.fetchall()
    finally:
        conexion.close()


def contar_por_estado():
    """{'pendiente': 2, 'aprobado': 5, ...}"""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT estado, COUNT(*) FROM voluntario GROUP BY estado")
        return {estado: cantidad for estado, cantidad in cursor.fetchall()}
    finally:
        conexion.close()


def contar_postulaciones_vigentes(id_voluntario):
    """Postulaciones pendientes o aceptadas de actividades programadas (las que una baja cancela)."""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM postulacion p JOIN actividad a ON a.id_actividad = p.id_actividad
            WHERE p.id_voluntario = %s AND p.estado IN ('pendiente', 'aceptada') AND a.estado = 'programada'
        """, (id_voluntario,))
        return cursor.fetchone()[0]
    finally:
        conexion.close()


def cambiar_estado(id_voluntario, estado_esperado, estado_nuevo, cuenta_activa, id_admin_decide,
                   id_usuario_admin, accion, detalle):
    """Cambia el estado del voluntario, activa o desactiva su cuenta y anota en la bitácora.
    Si el nuevo estado es "inactivo" (baja), sus postulaciones pendientes y aceptadas de actividades
    todavía "programadas" pasan a 'cancelada' y así sus cupos quedan libres.
    Todo en UNA transacción. Devuelve False si el voluntario ya no estaba en estado_esperado
    (por ejemplo, otro administrador lo cambió antes)."""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        # COALESCE: si id_admin_decide es None, se deja el administrador que ya estaba
        cursor.execute("""
            UPDATE voluntario
            SET estado = %s, id_admin_aprueba = COALESCE(%s, id_admin_aprueba)
            WHERE id_voluntario = %s AND estado = %s
        """, (estado_nuevo, id_admin_decide, id_voluntario, estado_esperado))
        if cursor.rowcount == 0:
            conexion.rollback()
            return False
        cursor.execute("""
            UPDATE usuario u
            JOIN voluntario v ON v.id_usuario = u.id_usuario
            SET u.activo = %s
            WHERE v.id_voluntario = %s
        """, (cuenta_activa, id_voluntario))
        if estado_nuevo == "inactivo":
            cursor.execute("""
                UPDATE postulacion p JOIN actividad a ON a.id_actividad = p.id_actividad
                SET p.estado = 'cancelada', p.observacion = 'El voluntario fue dado de baja'
                WHERE p.id_voluntario = %s AND p.estado IN ('pendiente', 'aceptada') AND a.estado = 'programada'
            """, (id_voluntario,))
        detalle_modelo.anotar(cursor, id_usuario_admin, accion, "voluntario", id_voluntario, detalle,
                              [("estado", estado_esperado, estado_nuevo)])
        conexion.commit()
        return True
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def reactivar(id_voluntario, id_admin, motivo, detalle):
    """Reactiva a un voluntario dado de baja: vuelve a "aprobado", su cuenta se activa y sus faltas vigentes
    quedan 'anuladas' (no se borran). Guarda la reactivación con su motivo. Todo en UNA transacción.
    Devuelve la cantidad de faltas anuladas, o None si el voluntario ya no estaba "inactivo"."""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("UPDATE voluntario SET estado = 'aprobado' WHERE id_voluntario = %s AND estado = 'inactivo'",
                       (id_voluntario,))
        if cursor.rowcount == 0:
            conexion.rollback()
            return None
        cursor.execute("""
            UPDATE usuario u JOIN voluntario v ON v.id_usuario = u.id_usuario
            SET u.activo = 1 WHERE v.id_voluntario = %s
        """, (id_voluntario,))
        anuladas = falta_modelo.anular_faltas(cursor, id_voluntario, id_admin, motivo, True)
        detalle_modelo.anotar(cursor, id_admin, "Reactivar voluntario", "voluntario", id_voluntario, detalle,
                              [("estado", "inactivo", "aprobado"), ("faltas vigentes", anuladas, 0)])
        conexion.commit()
        return anuladas
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
