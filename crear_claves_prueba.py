# python crear_claves_prueba.py
# Solo cambia a los que tienen el texto PENDIENTE

from modelo.conexion import conectar
from utilidades import seguridad

CLAVE = "Clave123"

conexion = conectar()
try:
    cursor = conexion.cursor()
    cursor.execute("SELECT id_usuario FROM usuario WHERE contrasena = 'PENDIENTE'")
    ids = [fila[0] for fila in cursor.fetchall()]
    for id_usuario in ids:
        cursor.execute("UPDATE usuario SET contrasena = %s WHERE id_usuario = %s",
                       (seguridad.encriptar(CLAVE), id_usuario))
    conexion.commit()
    print(f"Listo: {len(ids)} usuarios de prueba ya pueden entrar con la contraseña {CLAVE}.")
finally:
    conexion.close()
