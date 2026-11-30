# Modelo del historial de faltas y reactivaciones, solo SQL
# Las faltas no se borran, cambian de estado
# Las funciones que reciben un cursor se usan dentro de la transacción de otro modelo

from modelo.conexion import conectar


def sincronizar(cursor, id_asistencia, estado):
    """Mantiene el historial de faltas al guardar una asistencia
    Se llama solo cuando el estado de la asistencia es nuevo o cambió"""
    if estado == "ausente":
        cursor.execute("SELECT id_falta, estado FROM falta_voluntario WHERE id_asistencia = %s FOR UPDATE",
                       (id_asistencia,))
        falta = cursor.fetchone()
        if falta is None:
            cursor.execute("""
                INSERT INTO falta_voluntario (id_asistencia, id_voluntario)
                SELECT s.id_asistencia, p.id_voluntario
                FROM asistencia s JOIN postulacion p ON p.id_postulacion = s.id_postulacion
                WHERE s.id_asistencia = %s
            """, (id_asistencia,))
        elif falta[1] in ("justificada", "corregida"):
            cursor.execute("UPDATE falta_voluntario SET estado = 'vigente' WHERE id_falta = %s", (falta[0],))
    elif estado == "justificada":
        cursor.execute("""
            UPDATE falta_voluntario SET estado = 'justificada'
            WHERE id_asistencia = %s AND estado IN ('vigente', 'corregida')
        """, (id_asistencia,))
    else:
        # presente, la falta se marcó por error y se corrigió
        cursor.execute("""
            UPDATE falta_voluntario SET estado = 'corregida'
            WHERE id_asistencia = %s AND estado IN ('vigente', 'justificada')
        """, (id_asistencia,))


def anular_faltas(cursor, id_voluntario, id_admin, motivo, estaba_inactivo):
    """Registra una reactivación y anula las faltas vigentes del voluntario
    No borra nada, devuelve cuántas faltas se anularon"""
    cursor.execute("SELECT COUNT(*) FROM falta_voluntario WHERE id_voluntario = %s AND estado = 'vigente' FOR UPDATE",
                   (id_voluntario,))
    cantidad = cursor.fetchone()[0]
    cursor.execute("""
        INSERT INTO reactivacion_voluntario (id_voluntario, id_admin, motivo, estaba_inactivo, faltas_anuladas)
        VALUES (%s, %s, %s, %s, %s)
    """, (id_voluntario, id_admin, motivo, 1 if estaba_inactivo else 0, cantidad))
    id_reactivacion = cursor.lastrowid
    cursor.execute("""
        UPDATE falta_voluntario SET estado = 'anulada', id_reactivacion = %s
        WHERE id_voluntario = %s AND estado = 'vigente'
    """, (id_reactivacion, id_voluntario))
    return cantidad


def _consultar(sql, parametros):
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, parametros)
        return cursor.fetchall()
    finally:
        conexion.close()


def listar_faltas(id_voluntario):
    """Historial de faltas del voluntario, de la más reciente a la más antigua"""
    return _consultar("""
        SELECT f.id_falta, f.estado, f.tenia_disponibilidad, a.nombre AS actividad, a.fecha
        FROM falta_voluntario f
        JOIN asistencia s ON s.id_asistencia = f.id_asistencia
        JOIN postulacion p ON p.id_postulacion = s.id_postulacion
        JOIN actividad a ON a.id_actividad = p.id_actividad
        WHERE f.id_voluntario = %s
        ORDER BY a.fecha DESC, f.id_falta DESC
    """, (id_voluntario,))


def listar_reactivaciones(id_voluntario):
    """Reactivaciones del voluntario"""
    return _consultar("""
        SELECT r.id_reactivacion, r.fecha, r.motivo, r.estaba_inactivo, r.faltas_anuladas, u.usuario AS admin
        FROM reactivacion_voluntario r JOIN usuario u ON u.id_usuario = r.id_admin
        WHERE r.id_voluntario = %s
        ORDER BY r.fecha DESC, r.id_reactivacion DESC
    """, (id_voluntario,))
