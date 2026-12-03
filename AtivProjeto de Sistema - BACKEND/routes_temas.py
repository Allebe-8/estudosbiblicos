# -*- coding: utf-8 -*-
"""Temas bíblicos e seus versículos vinculados.

Rotas:
  GET /temas
  GET /temas/<id>/versiculos
"""

from flask import Blueprint, jsonify

import mysql.connector

from db_utils import consultar
from utils import erro, referencia_versiculo

temas_bp = Blueprint("temas", __name__)


def tabela_tema_ausente(err):
    return (f"Tabelas de temas ainda não criadas. "
            f"Importe estudosbiblicos.sql e execute: "
            f"python relacionar_temas_versiculos.py ({err})")


@temas_bp.route("/temas")
def listar_temas():
    try:
        linhas = consultar(
            "SELECT t.`ID`, t.`Nome`, COUNT(vt.`VersiculoID`)"
            " FROM `tema` t"
            " LEFT JOIN `versiculotema` vt ON vt.`TemaID` = t.`ID`"
            " GROUP BY t.`ID`, t.`Nome` ORDER BY t.`Nome`"
        )
    except mysql.connector.Error as err:
        if err.errno == 1146:
            return erro(tabela_tema_ausente(err), 500)
        raise
    return jsonify([
        {"id": i, "nome": n, "total_versiculos": total}
        for i, n, total in linhas
    ])


@temas_bp.route("/temas/<int:tema_id>/versiculos")
def listar_versiculos_tema(tema_id):
    try:
        tema = consultar("SELECT `ID`, `Nome` FROM `tema` WHERE `ID` = %s", (tema_id,))
    except mysql.connector.Error as err:
        if err.errno == 1146:
            return erro(tabela_tema_ausente(err), 500)
        raise
    if not tema:
        return erro("Tema não encontrado.", 404)
    try:
        linhas = consultar(
            "SELECT l.`Nome`, c.`Numero`, v.`Numero`, v.`Texto`, v.`ID`"
            " FROM `versiculotema` vt"
            " JOIN `versiculo` v ON v.`ID` = vt.`VersiculoID`"
            " JOIN `capitulo` c ON c.`ID` = v.`CapituloID`"
            " JOIN `livro` l ON l.`ID` = c.`LivroID`"
            " WHERE vt.`TemaID` = %s"
            " ORDER BY l.`Ordem`, c.`Numero`, v.`Numero`",
            (tema_id,),
        )
    except mysql.connector.Error as err:
        if err.errno == 1146:
            return erro(tabela_tema_ausente(err), 500)
        raise
    return jsonify({
        "id": tema[0][0],
        "nome": tema[0][1],
        "total": len(linhas),
        "versiculos": [referencia_versiculo(l) for l in linhas],
    })
