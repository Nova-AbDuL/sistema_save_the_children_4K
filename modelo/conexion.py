# Conexión a MySQL
import mysql.connector

import config


def conectar():
    return mysql.connector.connect(
        host=config.DB_HOST,
        port=config.DB_PUERTO,
        user=config.DB_USUARIO,
        password=config.DB_CLAVE,
        database=config.DB_NOMBRE,
        charset="utf8mb4",
    )
