# Modelo de la evaluación de admisión, solo SQL
# Evaluar es guardar la evaluación y pasar al voluntario de pendiente a aprobado o rechazado
# Todo en una sola transacción, más la bitácora

from modelo import detalle_modelo
from modelo.conexion import conectar


def obtener(id_voluntario):
    """La evaluación del voluntario con el administrador que la hizo, o None"""
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("""
            SELECT e.*, u.usuario AS admin
            FROM evaluacion_admision e JOIN usuario u ON u.id_usuario = e.id_admin
            WHERE e.id_voluntario = %s
        """, (id_voluntario,))
        return cursor.fetchone()
    finally:
        conexion.close()


def registrar(id_voluntario, e, id_admin, detalle):
    """e tiene los datos de la evaluación
    Devuelve False si el voluntario ya no estaba pendiente"""
    aprueba = e["decision_final"] == "aprobar"
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            UPDATE voluntario SET estado = %s, id_admin_aprueba = %s
            WHERE id_voluntario = %s AND estado = 'pendiente'
        """, ("aprobado" if aprueba else "rechazado", id_admin, id_voluntario))
        if cursor.rowcount == 0:
            conexion.rollback()
            return False
        cursor.execute("""
            UPDATE usuario u JOIN voluntario v ON v.id_usuario = u.id_usuario
            SET u.activo = %s WHERE v.id_voluntario = %s
        """, (1 if aprueba else 0, id_voluntario))
        cursor.execute("""
            INSERT INTO evaluacion_admision
              (id_voluntario, tiene_disponibilidad, antecedentes_verificados, nivel_educativo, situacion_laboral,
               resultado_automatico, decision_final, motivo_cambio, id_admin)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (id_voluntario, e["tiene_disponibilidad"], e["antecedentes_verificados"], e["nivel_educativo"],
              e["situacion_laboral"], e["resultado_automatico"], e["decision_final"], e["motivo_cambio"], id_admin))
        detalle_modelo.anotar(cursor, id_admin, "Aprobar voluntario" if aprueba else "Rechazar voluntario",
                              "voluntario", id_voluntario, detalle,
                              [("estado", "pendiente", "aprobado" if aprueba else "rechazado"),
                               ("resultado automático", None, e["resultado_automatico"]),
                               ("decisión final", None, e["decision_final"])])
        conexion.commit()
        return True
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
