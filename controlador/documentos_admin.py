# Reglas para que un administrador vea y verifique los documentos de una persona
# Las usan AdminVoluntariosControlador y AdminCoordinadoresControlador

from mysql.connector import Error as ErrorMySQL

import config
from modelo import documento_modelo
from utilidades import documentos, sesion
from utilidades.respuesta import Respuesta


def _error_bd(error):
    return Respuesta(False, "Error", "No se pudo conectar a la base de datos.\n\nDetalle: " + str(error),
                     tipo="error")


def _es_admin():
    usuario = sesion.obtener()
    return usuario is not None and usuario["id_rol"] == config.ROL_ADMINISTRADOR


def carpeta(fila):
    #Subcarpeta privada de la persona
    return documentos.nombre_carpeta(fila["cedula"], fila["apellido_paterno"], fila["nombres"])


def nombre_completo(fila):
    return " ".join([fila["nombres"], fila["apellido_paterno"], fila["apellido_materno"] or ""]).strip()


def lista(id_usuario):
    #Documentos de la persona listos para la pantalla
    return [{"id_usuario": id_usuario, "tipo": d["tipo"], "texto": documentos.NOMBRES_TIPO[d["tipo"]],
             "estado": d["estado"]} for d in documento_modelo.listar(id_usuario)]


def faltan_verificar(id_usuario):
    #Textos de los documentos obligatorios que todavía no están verificados
    verificados = {d["tipo"] for d in documento_modelo.listar(id_usuario) if d["estado"] == "verificado"}
    return [texto for tipo, texto, obligatorio in documentos.TIPOS if obligatorio and tipo not in verificados]


def abrir(id_usuario, tipo):
    #Devuelve la ruta del archivo para abrirlo
    #Antes anota en la bitácora quién lo abrió, si no se puede anotar no se abre
    if not _es_admin():
        return Respuesta(False, "Sin permiso", "Solo un administrador puede ver los documentos.")
    admin = sesion.obtener()
    try:
        doc = documento_modelo.obtener(id_usuario, tipo)
        if doc is None:
            return Respuesta(False, "No encontrado", "Ese documento no existe.")
        ruta = documentos.ruta_archivo(carpeta(doc), doc["nombre_archivo"])
        if ruta is None:
            return Respuesta(False, "Archivo no encontrado",
                             "El archivo no está en la carpeta de documentos.\n"
                             "Revisa que exista: " + documentos.ruta_carpeta(carpeta(doc)))
        documento_modelo.anotar_bitacora(
            admin["id_usuario"], "Abrir documento", id_usuario,
            f"{admin['usuario']} abrió {documentos.NOMBRES_TIPO[tipo]} de {nombre_completo(doc)}"[:255])
    except ErrorMySQL as error:
        return _error_bd(error)
    return Respuesta(True, datos={"ruta": ruta})


def verificar(id_usuario, tipo):
    if not _es_admin():
        return Respuesta(False, "Sin permiso", "Solo un administrador puede hacer esto.")
    admin = sesion.obtener()
    try:
        doc = documento_modelo.obtener(id_usuario, tipo)
        if doc is None:
            return Respuesta(False, "No encontrado", "Ese documento no existe.")
        detalle = (f"{admin['usuario']} verificó {documentos.NOMBRES_TIPO[tipo]} "
                   f"de {nombre_completo(doc)}")[:255]
        hecho = documento_modelo.verificar(id_usuario, tipo, admin["id_usuario"], detalle)
    except ErrorMySQL as error:
        return _error_bd(error)
    if not hecho:
        return Respuesta(False, "Ya verificado", "Ese documento ya estaba verificado.")
    return Respuesta(True, "Listo", "Documento verificado.", tipo="info")
