# -*- coding: utf-8 -*-
"""Anotações do usuário.

Rotas:
  GET /anotacoes?usuario_id=1[&versiculo_id=N]
  POST /anotacoes
  GET /anotacoes/<id>
  PUT /anotacoes/<id>
  DELETE /anotacoes/<id>
"""

from flask import Blueprint, jsonify, request

import mysql.connector

from db_utils import consultar, executar, inserir
from utils import erro, formatar_data, referencia_versiculo

anotacoes_bp = Blueprint("anotacoes", __name__)


@anotacoes_bp.route("/anotacoes")
def listar_anotacoes():
    usuario_id = request.args.get("usuario_id", type=int)
    if not usuario_id:
        return erro("Parâmetro 'usuario_id' é obrigatório.")
    versiculo_id = request.args.get("versiculo_id", type=int)
    sql = (
        "SELECT a.`ID`, a.`Texto`, a.`CriadoEm`,"
        " l.`Nome`, c.`Numero`, v.`Numero`, v.`Texto`, v.`ID`"
        " FROM `anotacoes` a"
        " JOIN `versiculo` v ON v.`ID` = a.`VersiculoID`"
        " JOIN `capitulo` c ON c.`ID` = v.`CapituloID`"
        " JOIN `livro` l ON l.`ID` = c.`LivroID`"
        " WHERE a.`UsuarioID` = %s"
    )
    params = [usuario_id]
    if versiculo_id:
        sql += " AND a.`VersiculoID` = %s"
        params.append(versiculo_id)
    sql += " ORDER BY a.`CriadoEm` DESC"
    linhas = consultar(sql, tuple(params))
    return jsonify([
        {"id": i, "texto": t, "criado_em": formatar_data(d),
         "versiculo": referencia_versiculo((liv, cap, num, tex, vid))}
        for i, t, d, liv, cap, num, tex, vid in linhas
    ])


@anotacoes_bp.route("/anotacoes/<int:anotacao_id>")
def obter_anotacao(anotacao_id):
    linhas = consultar(
        "SELECT a.`ID`, a.`Texto`, a.`CriadoEm`,"
        " l.`Nome`, c.`Numero`, v.`Numero`, v.`Texto`, v.`ID`"
        " FROM `anotacoes` a"
        " JOIN `versiculo` v ON v.`ID` = a.`VersiculoID`"
        " JOIN `capitulo` c ON c.`ID` = v.`CapituloID`"
        " JOIN `livro` l ON l.`ID` = c.`LivroID`"
        " WHERE a.`ID` = %s",
        (anotacao_id,),
    )
    if not linhas:
        return erro("Anotação não encontrada.", 404)
    i, t, d, liv, cap, num, tex, vid = linhas[0]
    return jsonify({"id": i, "texto": t, "criado_em": formatar_data(d),
                    "versiculo": referencia_versiculo((liv, cap, num, tex, vid))})


@anotacoes_bp.route("/anotacoes", methods=["POST"])
def criar_anotacao():
    dados = request.get_json(silent=True) or {}
    usuario_id = dados.get("usuario_id")
    versiculo_id = dados.get("versiculo_id")
    texto = (dados.get("texto") or "").strip()
    if not usuario_id or not versiculo_id or not texto:
        return erro("Informe 'usuario_id', 'versiculo_id' e 'texto'.")
    try:
        novo_id = inserir(
            "INSERT INTO `anotacoes` (`Texto`, `UsuarioID`, `VersiculoID`)"
            " VALUES (%s, %s, %s)",
            (texto, usuario_id, versiculo_id),
        )
    except mysql.connector.Error as err:
        if err.errno == 1452:
            return erro("Usuário ou versículo inválido.", 400)
        raise
    return jsonify({"id": novo_id, "mensagem": "Anotação criada."}), 201


@anotacoes_bp.route("/anotacoes/<int:anotacao_id>", methods=["PUT"])
def atualizar_anotacao(anotacao_id):
    existe = consultar(
        "SELECT `ID` FROM `anotacoes` WHERE `ID` = %s", (anotacao_id,)
    )
    if not existe:
        return erro("Anotação não encontrada.", 404)
    dados = request.get_json(silent=True) or {}
    texto = (dados.get("texto") or "").strip()
    if not texto:
        return erro("Informe o 'texto' da anotação.")
    executar(
        "UPDATE `anotacoes` SET `Texto` = %s WHERE `ID` = %s",
        (texto, anotacao_id),
    )
    return jsonify({"mensagem": "Anotação atualizada."})


@anotacoes_bp.route("/anotacoes/<int:anotacao_id>", methods=["DELETE"])
def remover_anotacao(anotacao_id):
    existe = consultar(
        "SELECT `ID` FROM `anotacoes` WHERE `ID` = %s", (anotacao_id,)
    )
    if not existe:
        return erro("Anotação não encontrada.", 404)
    executar("DELETE FROM `anotacoes` WHERE `ID` = %s", (anotacao_id,))
    return jsonify({"mensagem": "Anotação removida."})
