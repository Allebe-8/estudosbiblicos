import mysql.connector

class Database:
    def __init__(self):
        self.conn = mysql.connector.connect(
            host="localhost",
            port=3307,
            user="root",
            password="",
            database="EstudosBiblicos",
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