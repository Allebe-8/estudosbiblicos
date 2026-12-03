# -*- coding: utf-8 -*-
"""Rota inicial da API (GET /): descreve nome, versão e rotas."""

from flask import Blueprint, jsonify

inicio_bp = Blueprint("inicio", __name__)


@inicio_bp.route("/")
def inicio():
    return jsonify({
        "nome": "API Estudos Biblicos",
        "versao": "1.0",
        "rotas": {
            "livros": ["GET /livros", "GET /livros/<id>",
                       "GET /livros/<id>/capitulos",
                       "GET /capitulos/<id>/versiculos",
                       "GET /versiculos/<id>"],
            "pesquisa": ["GET /pesquisa/versiculos?q=texto[&livro=N][&capitulo=N]"],
            "temas": ["GET /temas", "GET /temas/<id>/versiculos"],
            "personagens": ["GET /personagens", "GET /personagens/<id>"],
            "favoritos": ["GET /favoritos?usuario_id=1",
                          "POST /favoritos",
                          "DELETE /favoritos/<id>"],
            "anotacoes": ["GET /anotacoes?usuario_id=1",
                          "POST /anotacoes",
                          "GET /anotacoes/<id>",
                          "PUT /anotacoes/<id>",
                          "DELETE /anotacoes/<id>"],
            "historico": ["GET /historico?usuario_id=1",
                          "POST /historico"],
            "usuarios": ["GET /usuarios",
                         "POST /usuarios",
                         "GET /usuarios/<id>",
                         "POST /login"],
        },
    })
