import os

import mysql.connector

class Database:
    def __init__(self):
        self.conn = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3307")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "EstudosBiblicos"),
            autocommit=True
        )

    def executar(self, sql, params=()):
        cursor = self.conn.cursor()
        cursor.execute(sql, params)
        self.conn.commit()
        cursor.close()

    def consultar(self, sql, params=()):
        cursor = self.conn.cursor()
        cursor.execute(sql, params)
        dados = cursor.fetchall()
        cursor.close()
        return dados

    def fechar(self):
        self.conn.close()