# -*- coding: utf-8 -*-
"""Acesso ao banco de dados (MariaDB/MySQL).

Centraliza a abertura/ fechamento de conexões para que os módulos de
rotas não precisem conhecer a classe Database. Todo o SQL continua nos
módulos de rotas, junto das regras do seu domínio.
"""

from database import Database


def consultar(sql, params=()):
    db = Database()
    try:
        return db.consultar(sql, params)
    finally:
        db.fechar()


def executar(sql, params=()):
    db = Database()
    try:
        db.executar(sql, params)
    finally:
        db.fechar()


def inserir(sql, params=()):
    """Executa um INSERT e devolve o ID gerado (mesma conexao)."""
    db = Database()
    try:
        cursor = db.conn.cursor()
        cursor.execute(sql, params)
        novo_id = cursor.lastrowid
        db.conn.commit()
        cursor.close()
        return novo_id
    finally:
        db.fechar()
