# -*- coding: utf-8 -*-
"""Navegação bíblica: livros, capítulos e versículos.

Rotas:
  GET /livros
  GET /livros/<id>
  GET /livros/<id>/capitulos
  GET /capitulos/<id>/versiculos
  GET /versiculos/<id>
"""

from flask import Blueprint, jsonify

from db_utils import consultar
from utils import erro, referencia_versiculo

biblia_bp = Blueprint("biblia", __name__)


@biblia_bp.route("/livros")
def listar_livros():
    linhas = consultar(
        "SELECT `ID`, `Nome`, `Testamento`, `Ordem`"
        " FROM `livro` ORDER BY `Ordem`"
    )
    return jsonify([
        {"id": i, "nome": n, "testamento": t, "ordem": o}
        for i, n, t, o in linhas
    ])


@biblia_bp.route("/livros/<int:livro_id>")
def obter_livro(livro_id):
    linhas = consultar(
        "SELECT `ID`, `Nome`, `Testamento`, `Ordem`"
        " FROM `livro` WHERE `ID` = %s",
        (livro_id,),
    )
    if not linhas:
        return erro("Livro não encontrado.", 404)
    i, n, t, o = linhas[0]
    return jsonify({"id": i, "nome": n, "testamento": t, "ordem": o})


@biblia_bp.route("/livros/<int:livro_id>/capitulos")
def listar_capitulos(livro_id):
    existe = consultar("SELECT `ID` FROM `livro` WHERE `ID` = %s", (livro_id,))
    if not existe:
        return erro("Livro não encontrado.", 404)
    linhas = consultar(
        "SELECT `ID`, `Numero` FROM `capitulo`"
        " WHERE `LivroID` = %s ORDER BY `Numero`",
        (livro_id,),
    )
    return jsonify([{"id": i, "numero": n} for i, n in linhas])


@biblia_bp.route("/capitulos/<int:capitulo_id>/versiculos")
def listar_versiculos(capitulo_id):
    existe = consultar(
        "SELECT `ID` FROM `capitulo` WHERE `ID` = %s", (capitulo_id,)
    )
    if not existe:
        return erro("Capítulo não encontrado.", 404)
    linhas = consultar(
        "SELECT `ID`, `Numero`, `Texto` FROM `versiculo`"
        " WHERE `CapituloID` = %s ORDER BY `Numero`",
        (capitulo_id,),
    )
    return jsonify([
        {"id": i, "numero": n, "texto": t} for i, n, t in linhas
    ])


@biblia_bp.route("/versiculos/<int:versiculo_id>")
def obter_versiculo(versiculo_id):
    linhas = consultar(
        "SELECT l.`Nome`, c.`Numero`, v.`Numero`, v.`Texto`, v.`ID`"
        " FROM `versiculo` v"
        " JOIN `capitulo` c ON c.`ID` = v.`CapituloID`"
        " JOIN `livro` l ON l.`ID` = c.`LivroID`"
        " WHERE v.`ID` = %s",
        (versiculo_id,),
    )
    if not linhas:
        return erro("Versículo não encontrado.", 404)
    return jsonify(referencia_versiculo(linhas[0]))
