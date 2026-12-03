# -*- coding: utf-8 -*-
"""Favoritos do usuário.

Rotas:
  GET /favoritos?usuario_id=1
  POST /favoritos
  DELETE /favoritos/<id>
"""

from flask import Blueprint, jsonify, request

import mysql.connector

from db_utils import consultar, executar, inserir
from utils import erro, formatar_data, referencia_versiculo

favoritos_bp = Blueprint("favoritos", __name__)


@favoritos_bp.route("/favoritos")
def listar_favoritos():
    usuario_id = request.args.get("usuario_id", type=int)
    if not usuario_id:
        return erro("Parâmetro 'usuario_id' é obrigatório.")
    linhas = consultar(
        "SELECT f.`ID`, f.`CriadoEm`,"
        " l.`Nome`, c.`Numero`, v.`Numero`, v.`Texto`, v.`ID`"
        " FROM `favoritos` f"
        " JOIN `versiculo` v ON v.`ID` = f.`VersiculoID`"
        " JOIN `capitulo` c ON c.`ID` = v.`CapituloID`"
        " JOIN `livro` l ON l.`ID` = c.`LivroID`"
        " WHERE f.`UsuarioID` = %s"
        " ORDER BY f.`CriadoEm` DESC",
        (usuario_id,),
    )
    return jsonify([
        {"id": i, "criado_em": formatar_data(d),
         "versiculo": referencia_versiculo((liv, cap, num, tex, vid))}
        for i, d, liv, cap, num, tex, vid in linhas
    ])


@favoritos_bp.route("/favoritos", methods=["POST"])
def adicionar_favorito():
    dados = request.get_json(silent=True) or {}
    usuario_id = dados.get("usuario_id")
    versiculo_id = dados.get("versiculo_id")
    if not usuario_id or not versiculo_id:
        return erro("Informe 'usuario_id' e 'versiculo_id'.")
    try:
        novo_id = inserir(
            "INSERT INTO `favoritos` (`UsuarioID`, `VersiculoID`)"
            " VALUES (%s, %s)",
            (usuario_id, versiculo_id),
        )
    except mysql.connector.Error as err:
        if err.errno == 1062:
            return erro("Este versículo já está nos favoritos.", 409)
        if err.errno == 1452:
            return erro("Usuário ou versículo inválido.", 400)
        raise
    return jsonify({"id": novo_id, "mensagem": "Favorito adicionado."}), 201


@favoritos_bp.route("/favoritos/<int:favorito_id>", methods=["DELETE"])
def remover_favorito(favorito_id):
    existe = consultar(
        "SELECT `ID` FROM `favoritos` WHERE `ID` = %s", (favorito_id,)
    )
    if not existe:
        return erro("Favorito não encontrado.", 404)
    executar("DELETE FROM `favoritos` WHERE `ID` = %s", (favorito_id,))
    return jsonify({"mensagem": "Favorito removido."})
