# Modelo de la tabla documento_usuario, solo SQL
# Una fila por persona
# Cada documento son dos columnas, tipo_archivo y tipo_verificado
# El archivo no está en la base de datos, queda en la carpeta privada
# Nada se borra

from modelo import detalle_modelo
from modelo.conexion import conectar

# Los nombres de columna salen de esta lista fija
# por eso es seguro armarlos dentro del SQL
TIPOS = ("ci", "antecedentes", "acuerdo_conducta", "solicitud", "cv")


def _columnas(tipo):
    if tipo not in TIPOS:
        raise ValueError("Tipo de documento desconocido: " + str(tipo))
    return tipo + "_archivo", tipo + "_verificado"


def insertar(cursor, id_usuario, documentos, verificado, id_admin=None):
    """Guarda los documentos de una persona en la transacción que ya está abierta
    verificado es True si ya nacen verificados"""
    columnas = ["id_usuario"]
    valores = [id_usuario]
    for tipo, nombre_archivo in documentos:
        archivo, ok = _columnas(tipo)
        columnas += [archivo, ok]
        valores += [nombre_archivo, 1 if verificado else 0]
    if verificado:
        columnas += ["id_admin_verifica", "fecha_verificacion"]
        valores += [id_admin]
    marcas = ["%s"] * len(valores)
    if verificado:
        marcas.append("NOW()")
    cursor.execute(f"INSERT INTO documento_usuario ({', '.join(columnas)}) VALUES ({', '.join(marcas)})", valores)


def _fila(id_usuario):
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("""
            SELECT d.*, u.cedula, u.nombres, u.apellido_paterno, u.apellido_materno
            FROM usuario u LEFT JOIN documento_usuario d ON d.id_usuario = u.id_usuario
            WHERE u.id_usuario = %s
        """, (id_usuario,))
        return cursor.fetchone()
    finally:
        conexion.close()


def listar(id_usuario):
    """Documentos que presentó la persona en orden fijo"""
    fila = _fila(id_usuario)
    if fila is None:
        return []
    lista = []
    for tipo in TIPOS:
        if fila.get(tipo + "_archivo"):
            lista.append({"tipo": tipo, "nombre_archivo": fila[tipo + "_archivo"],
                          "estado": "verificado" if fila[tipo + "_verificado"] else "pendiente"})
    return lista


def obtener(id_usuario, tipo):
    """Un documento con los datos de su dueño, o None"""
    _columnas(tipo)
    fila = _fila(id_usuario)
    if fila is None or not fila.get(tipo + "_archivo"):
        return None
    return {"id_usuario": id_usuario, "tipo": tipo, "nombre_archivo": fila[tipo + "_archivo"],
            "estado": "verificado" if fila[tipo + "_verificado"] else "pendiente",
            "cedula": fila["cedula"], "nombres": fila["nombres"],
            "apellido_paterno": fila["apellido_paterno"], "apellido_materno": fila["apellido_materno"]}


def anotar_bitacora(id_admin, accion, id_usuario, detalle):
    """Anota en la bitácora que un administrador abrió un documento"""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            INSERT INTO bitacora (id_usuario, accion, tabla_afectada, id_registro, detalle)
            VALUES (%s, %s, 'documento_usuario', %s, %s)
        """, (id_admin, accion, id_usuario, detalle))
        conexion.commit()
    finally:
        conexion.close()


def verificar(id_usuario, tipo, id_admin, detalle):
    """Marca el documento como verificado y lo anota en la bitácora
    Devuelve False si ya estaba verificado o no existe"""
    archivo, ok = _columnas(tipo)
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute(f"""
            UPDATE documento_usuario
            SET {ok} = 1, id_admin_verifica = %s, fecha_verificacion = NOW()
            WHERE id_usuario = %s AND {archivo} IS NOT NULL AND {ok} = 0
        """, (id_admin, id_usuario))
        if cursor.rowcount == 0:
            conexion.rollback()
            return False
        detalle_modelo.anotar(cursor, id_admin, "Verificar documento", "documento_usuario", id_usuario, detalle,
                              [(ok.replace("_", " "), False, True)])
        conexion.commit()
        return True
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
