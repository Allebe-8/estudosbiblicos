# -*- coding: utf-8 -*-
"""Pesquisa textual por versículos.

Rota:
  GET /pesquisa/versiculos?q=texto&limite=20[&livro=Nome][&capitulo=N]

Os filtros de livro/capítulo são opcionais e aplicados no SQL, antes
do limite — o frontend os envia a partir dos seus filtros.
"""

from flask import Blueprint, jsonify, request

from db_utils import consultar
from utils import erro, inteirar, referencia_versiculo

pesquisa_bp = Blueprint("pesquisa", __name__)


@pesquisa_bp.route("/pesquisa/versiculos")
def pesquisar_versiculos():
    termo = (request.args.get("q") or "").strip()
    if not termo:
        return erro("Parâmetro 'q' é obrigatório. Ex.: /pesquisa/versiculos?q=amor")
    limite = inteirar(request.args.get("limite"), 20)
    livro = (request.args.get("livro") or "").strip()
    try:
        capitulo = int(request.args.get("capitulo")) if request.args.get("capitulo") else None
    except (TypeError, ValueError):
        capitulo = None
    sql = (
        "SELECT l.`Nome`, c.`Numero`, v.`Numero`, v.`Texto`, v.`ID`"
        " FROM `versiculo` v"
        " JOIN `capitulo` c ON c.`ID` = v.`CapituloID`"
        " JOIN `livro` l ON l.`ID` = c.`LivroID`"
        " WHERE v.`Texto` LIKE %s"
    )
    params = [f"%{termo}%"]
    if livro:
        sql += " AND l.`Nome` = %s"
        params.append(livro)
    if capitulo:
        sql += " AND c.`Numero` = %s"
        params.append(capitulo)
    sql += (
        " ORDER BY l.`Ordem`, c.`Numero`, v.`Numero`"
        " LIMIT %s"
    )
    params.append(limite)
    linhas = consultar(sql, tuple(params))
    return jsonify({
        "termo": termo,
        "total": len(linhas),
        "resultados": [referencia_versiculo(l) for l in linhas],
    })
