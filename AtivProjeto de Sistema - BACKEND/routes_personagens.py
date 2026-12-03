# -*- coding: utf-8 -*-
"""Personagens bíblicos.

Rotas:
  GET /personagens
  GET /personagens/<id>
"""

from flask import Blueprint, jsonify

import mysql.connector

from db_utils import consultar
from utils import erro

personagens_bp = Blueprint("personagens", __name__)

SQL_PERSONAGEM = (
    "SELECT p.`ID`, p.`Nome`, p.`Descricao`, l.`Nome`, c.`Numero`"
    " FROM `personagem` p"
    " LEFT JOIN `personagemcapitulo` pc ON pc.`PersonagemID` = p.`ID`"
    " LEFT JOIN `capitulo` c ON c.`ID` = pc.`CapituloID`"
    " LEFT JOIN `livro` l ON l.`ID` = c.`LivroID`"
)


def montar_personagem(linha):
    i, nome, descricao, livro, capitulo = linha
    if livro and capitulo:
        apresentacao = {"livro": livro, "capitulo": capitulo,
                        "referencia": f"{livro} {capitulo}"}
    else:
        apresentacao = None
    return {"id": i, "nome": nome, "descricao": descricao,
            "apresentacao": apresentacao}


def tabela_personagem_ausente(err):
    return (f"Tabelas de personagens ainda não criadas. "
            f"Execute: python relacionar_personagens_capitulos.py ({err})")


@personagens_bp.route("/personagens")
def listar_personagens():
    try:
        linhas = consultar(SQL_PERSONAGEM + " ORDER BY p.`ID`")
    except mysql.connector.Error as err:
        if err.errno == 1146:
            return erro(tabela_personagem_ausente(err), 500)
        raise
    return jsonify([montar_personagem(l) for l in linhas])


@personagens_bp.route("/personagens/<int:personagem_id>")
def obter_personagem(personagem_id):
    try:
        linhas = consultar(SQL_PERSONAGEM + " WHERE p.`ID` = %s", (personagem_id,))
    except mysql.connector.Error as err:
        if err.errno == 1146:
            return erro(tabela_personagem_ausente(err), 500)
        raise
    if not linhas:
        return erro("Personagem não encontrado.", 404)
    return jsonify(montar_personagem(linhas[0]))
