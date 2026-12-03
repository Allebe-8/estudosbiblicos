# -*- coding: utf-8 -*-
"""Histórico de acessos do usuário.

Rotas:
  GET /historico?usuario_id=1
  POST /historico

Também é dono da criação da tabela `historicoacesso`
(função criar_tabela_historico, usada na inicialização).
"""

from flask import Blueprint, jsonify, request

import mysql.connector

from db_utils import consultar, executar, inserir
from utils import erro, formatar_data, inteirar, referencia_versiculo

historico_bp = Blueprint("historico", __name__)


def criar_tabela_historico():
    executar(
        "CREATE TABLE IF NOT EXISTS `historicoacesso` ("
        " `ID` int(11) NOT NULL AUTO_INCREMENT,"
        " `DataAcesso` datetime NOT NULL DEFAULT current_timestamp(),"
        " `UsuarioID` int(11) NOT NULL,"
        " `VersiculoID` int(11) NOT NULL,"
        " PRIMARY KEY (`ID`),"
        " KEY `FK_Historico_Versiculo` (`VersiculoID`),"
        " CONSTRAINT `FK_Historico_Usuario`"
        " FOREIGN KEY (`UsuarioID`) REFERENCES `usuario` (`ID`),"
        " CONSTRAINT `FK_Historico_Versiculo`"
        " FOREIGN KEY (`VersiculoID`) REFERENCES `versiculo` (`ID`)"
        ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"
        " COLLATE=utf8mb4_unicode_ci"
    )


@historico_bp.route("/historico")
def listar_historico():
    usuario_id = request.args.get("usuario_id", type=int)
    if not usuario_id:
        return erro("Parâmetro 'usuario_id' é obrigatório.")
    limite = inteirar(request.args.get("limite"), 20)
    linhas = consultar(
        "SELECT h.`ID`, h.`DataAcesso`,"
        " l.`Nome`, c.`Numero`, v.`Numero`, v.`Texto`, v.`ID`"
        " FROM `historicoacesso` h"
        " JOIN `versiculo` v ON v.`ID` = h.`VersiculoID`"
        " JOIN `capitulo` c ON c.`ID` = v.`CapituloID`"
        " JOIN `livro` l ON l.`ID` = c.`LivroID`"
        " WHERE h.`UsuarioID` = %s"
        " ORDER BY h.`DataAcesso` DESC LIMIT %s",
        (usuario_id, limite),
    )
    return jsonify([
        {"id": i, "data_acesso": formatar_data(d),
         "versiculo": referencia_versiculo((liv, cap, num, tex, vid))}
        for i, d, liv, cap, num, tex, vid in linhas
    ])


@historico_bp.route("/historico", methods=["POST"])
def registrar_acesso():
    dados = request.get_json(silent=True) or {}
    usuario_id = dados.get("usuario_id")
    versiculo_id = dados.get("versiculo_id")
    if not usuario_id or not versiculo_id:
        return erro("Informe 'usuario_id' e 'versiculo_id'.")
    try:
        novo_id = inserir(
            "INSERT INTO `historicoacesso` (`UsuarioID`, `VersiculoID`)"
            " VALUES (%s, %s)",
            (usuario_id, versiculo_id),
        )
    except mysql.connector.Error as err:
        if err.errno == 1452:
            return erro("Usuário ou versículo inválido.", 400)
        raise
    return jsonify({"id": novo_id, "mensagem": "Acesso registrado."}), 201
