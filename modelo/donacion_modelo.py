# Modelo de donaciones y donantes
# Lo usan el módulo Donaciones del administrador y la pantalla pública Quiero donar
# Solo SQL, las reglas están en los controladores
# Las acciones del administrador anotan la bitácora en la misma transacción
# Las donaciones públicas no la anotan porque no hay usuario

from modelo import detalle_modelo
from modelo.conexion import conectar

_DONANTE = ("COALESCE(d.razon_social, TRIM(CONCAT(d.nombres, ' ', d.apellido_paterno, ' ', "
            "COALESCE(d.apellido_materno, ''))))")


def _consultar(sql, parametros=(), uno=False):
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, parametros)
        return cursor.fetchone() if uno else cursor.fetchall()
    finally:
        conexion.close()


def _bitacora(cursor, id_usuario, accion, id_donacion, detalle, cambios=None):
    detalle_modelo.anotar(cursor, id_usuario, accion, "donacion", id_donacion, detalle[:255], cambios)


# consultas

def listar_metodos(solo_activos):
    """Métodos de pago, la pantalla pública solo usa los activos"""
    return _consultar("""
        SELECT id_metodo_pago, nombre, requiere_comprobante, activo FROM metodo_pago
        WHERE (%s = 0 OR activo = 1) ORDER BY id_metodo_pago
    """, (1 if solo_activos else 0,))


def buscar_donante(ci_nit):
    return _consultar(f"""
        SELECT d.id_donante, d.tipo_donante, d.ci_nit, d.telefono, d.correo, {_DONANTE} AS nombre
        FROM donante d WHERE d.ci_nit = %s
    """, (ci_nit,), uno=True)


def listar(estado=None, tipo=None, texto=""):
    return _consultar(f"""
        SELECT n.id_donacion, n.tipo, n.monto, n.moneda, n.descripcion_especie, n.fecha, n.estado,
               n.modalidad_entrega, n.estado_recojo, {_DONANTE} AS donante, d.ci_nit
        FROM donacion n JOIN donante d ON d.id_donante = n.id_donante
        WHERE (%s IS NULL OR n.estado = %s)
          AND (%s IS NULL OR n.tipo = %s)
          AND (%s = '' OR CONCAT({_DONANTE}, ' ', d.ci_nit) LIKE CONCAT('%%', %s, '%%'))
        ORDER BY n.fecha DESC, n.id_donacion DESC
    """, (estado, estado, tipo, tipo, texto, texto))


def contar_por_estado():
    """Cuenta las donaciones por estado"""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT estado, COUNT(*) FROM donacion GROUP BY estado")
        return {estado: cantidad for estado, cantidad in cursor.fetchall()}
    finally:
        conexion.close()


def obtener(id_donacion):
    return _consultar(f"""
        SELECT n.*, m.nombre AS metodo, {_DONANTE} AS donante, d.tipo_donante, d.ci_nit,
               d.telefono, d.correo, d.direccion, u.usuario AS admin_confirma,
               TRIM(CONCAT(co.nombres, ' ', co.apellido_paterno, ' ', COALESCE(co.apellido_materno, '')))
                   AS coordinador_recojo
        FROM donacion n
        JOIN donante d ON d.id_donante = n.id_donante
        LEFT JOIN metodo_pago m ON m.id_metodo_pago = n.id_metodo_pago
        LEFT JOIN usuario u ON u.id_usuario = n.id_admin_confirma
        LEFT JOIN usuario co ON co.id_usuario = n.id_coordinador_recojo
        WHERE n.id_donacion = %s
    """, (id_donacion,), uno=True)


# registrar

def registrar(donante, donacion, id_usuario=None, detalle="", maximo_pendientes=None):
    """Guarda la donación y el donante si todavía no existe, en una sola transacción
    donante y donacion son diccionarios con las columnas de cada tabla
    Si id_usuario es el administrador entra confirmada y se anota la bitácora
    Si es None viene de la pantalla pública y entra pendiente
    maximo_pendientes es el tope de pendientes por donante
    Devuelve ok con el id o limite
    Si dos personas crean el mismo donante MySQL da IntegrityError"""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT id_donante FROM donante WHERE ci_nit = %s FOR UPDATE", (donante["ci_nit"],))
        fila = cursor.fetchone()
        if fila is not None:
            id_donante = fila[0]  # el donante ya existe, se usa tal cual y no se cambian sus datos
        else:
            cursor.execute("""
                INSERT INTO donante (tipo_donante, razon_social, nombres, apellido_paterno, apellido_materno,
                                     ci_nit, correo, telefono, direccion)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (donante["tipo_donante"], donante["razon_social"], donante["nombres"],
                  donante["apellido_paterno"], donante["apellido_materno"], donante["ci_nit"],
                  donante["correo"], donante["telefono"], donante["direccion"]))
            id_donante = cursor.lastrowid

        if maximo_pendientes is not None:
            cursor.execute("SELECT COUNT(*) FROM donacion WHERE id_donante = %s AND estado = 'pendiente'",
                           (id_donante,))
            if cursor.fetchone()[0] >= maximo_pendientes:
                conexion.rollback()
                return "limite", None

        cursor.execute("""
            INSERT INTO donacion (id_donante, id_metodo_pago, tipo, monto, moneda, descripcion_especie,
                                  modalidad_entrega, direccion_recojo, macrodistrito_recojo, referencia_recojo,
                                  latitud_recojo, longitud_recojo, fecha_recojo, estado_recojo,
                                  nro_comprobante, fecha, observacion, estado, id_admin_confirma,
                                  fecha_confirmacion)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    IF(%s IS NULL, NULL, NOW()))
        """, (id_donante, donacion["id_metodo_pago"], donacion["tipo"], donacion["monto"],
                        donacion["moneda"], donacion["descripcion_especie"], donacion["modalidad_entrega"],
                        donacion["direccion_recojo"], donacion["macrodistrito_recojo"], donacion["referencia_recojo"],
                        donacion["latitud_recojo"], donacion["longitud_recojo"],
                        donacion["fecha_recojo"], donacion["estado_recojo"],
                        donacion["nro_comprobante"], donacion["fecha"], donacion["observacion"],
                        "confirmada" if id_usuario else "pendiente", id_usuario, id_usuario))
        id_donacion = cursor.lastrowid
        if id_usuario:
            _bitacora(cursor, id_usuario, "Registrar donación", id_donacion, detalle)
        conexion.commit()
        return "ok", id_donacion
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


# confirmar, rechazar, recojo

def resolver(id_donacion, nuevo_estado, id_usuario, accion, detalle):
    """Confirma o rechaza una donación pendiente
    Devuelve ok o ya si ya no estaba pendiente"""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT estado FROM donacion WHERE id_donacion = %s FOR UPDATE", (id_donacion,))
        fila = cursor.fetchone()
        if fila is None or fila[0] != "pendiente":
            conexion.rollback()
            return "ya"
        cursor.execute("""
            UPDATE donacion SET estado = %s, id_admin_confirma = %s, fecha_confirmacion = NOW()
            WHERE id_donacion = %s
        """, (nuevo_estado, id_usuario, id_donacion))
        _bitacora(cursor, id_usuario, accion, id_donacion, detalle, [("estado", "pendiente", nuevo_estado)])
        conexion.commit()
        return "ok"
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def marcar_recojo(id_donacion, nuevo_estado, id_usuario, accion, detalle, id_coordinador=None):
    """Pone el recojo en recogido o cancelado
    Devuelve ok o ya si el recojo ya no está abierto
    Un recojo está abierto si es solicitado o asignado
    Si lo hace un coordinador el recojo debe estar asignado a él"""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT estado, estado_recojo, id_coordinador_recojo FROM donacion "
                       "WHERE id_donacion = %s FOR UPDATE", (id_donacion,))
        fila = cursor.fetchone()
        if fila is None or fila[0] != "confirmada" or fila[1] not in ("solicitado", "asignado"):
            conexion.rollback()
            return "ya"
        if id_coordinador is not None and (fila[2] != id_coordinador or fila[1] != "asignado"):
            conexion.rollback()
            return "ya"
        cursor.execute("UPDATE donacion SET estado_recojo = %s WHERE id_donacion = %s", (nuevo_estado, id_donacion))
        _bitacora(cursor, id_usuario, accion, id_donacion, detalle, [("estado del recojo", fila[1], nuevo_estado)])
        conexion.commit()
        return "ok"
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


# coordinadores y recojos

def asignar_coordinador_recojo(id_donacion, id_coordinador, id_admin, detalle):
    """Asigna o cambia el coordinador de un recojo abierto
    Si id_coordinador es None se quita y vuelve a solicitado
    Devuelve ok, ya o coordinador"""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            SELECT n.estado, n.estado_recojo, o.usuario FROM donacion n
            LEFT JOIN usuario o ON o.id_usuario = n.id_coordinador_recojo
            WHERE n.id_donacion = %s FOR UPDATE
        """, (id_donacion,))
        fila = cursor.fetchone()
        if fila is None or fila[0] != "confirmada" or fila[1] not in ("solicitado", "asignado"):
            conexion.rollback()
            return "ya"
        anterior = fila  # (estado, estado_recojo, coordinador anterior)
        if id_coordinador is not None:
            cursor.execute("""
                SELECT u.activo FROM usuario u
                WHERE u.id_usuario = %s AND u.id_rol = (SELECT id_rol FROM rol WHERE panel = 'coordinador')
            """, (id_coordinador,))
            fila = cursor.fetchone()
            if fila is None or fila[0] != 1:
                conexion.rollback()
                return "coordinador"
        cursor.execute("UPDATE donacion SET id_coordinador_recojo = %s, estado_recojo = %s WHERE id_donacion = %s",
                       (id_coordinador, "solicitado" if id_coordinador is None else "asignado", id_donacion))
        nuevo = None
        if id_coordinador is not None:
            cursor.execute("SELECT usuario FROM usuario WHERE id_usuario = %s", (id_coordinador,))
            nuevo = (cursor.fetchone() or (None,))[0]
        _bitacora(cursor, id_admin, "Asignar coordinador a recojo", id_donacion, detalle,
                  [("coordinador del recojo", anterior[2], nuevo),
                   ("estado del recojo", anterior[1], "solicitado" if id_coordinador is None else "asignado")])
        conexion.commit()
        return "ok"
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def listar_recojos(id_coordinador, estado_recojo):
    """Recojos a domicilio de donaciones confirmadas asignados a un coordinador"""
    return _consultar(f"""
        SELECT n.id_donacion, n.descripcion_especie, n.direccion_recojo, n.fecha_recojo, n.estado_recojo,
               {_DONANTE} AS donante, d.telefono
        FROM donacion n JOIN donante d ON d.id_donante = n.id_donante
        WHERE n.id_coordinador_recojo = %s AND n.estado = 'confirmada'
          AND n.modalidad_entrega = 'recojo_domicilio' AND n.estado_recojo = %s
        ORDER BY n.fecha_recojo, n.id_donacion
    """, (id_coordinador, estado_recojo))


def contar_recojos(id_coordinador):
    """Cuenta los recojos de un coordinador por estado"""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            SELECT estado_recojo, COUNT(*) FROM donacion
            WHERE id_coordinador_recojo = %s AND estado = 'confirmada' AND modalidad_entrega = 'recojo_domicilio'
            GROUP BY estado_recojo
        """, (id_coordinador,))
        return {e: c for e, c in cursor.fetchall()}
    finally:
        conexion.close()
