# Conexión a MySQL

import mysql.connector

import config


def conectar():
    """Abre una conexión a MySQL, hay que cerrarla con conexion.close()"""
    return mysql.connector.connect(
        host=config.DB_HOST,
        port=config.DB_PUERTO,
        user=config.DB_USUARIO,
        password=config.DB_CLAVE,
        database=config.DB_NOMBRE,
        charset="utf8mb4",
    )
