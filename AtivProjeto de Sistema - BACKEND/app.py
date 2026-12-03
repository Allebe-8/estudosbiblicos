# -*- coding: utf-8 -*-
"""Montagem da aplicação Flask (factory + CORS + blueprints).

Toda rota vive no seu módulo routes_*; aqui apenas se cria o app,
libera o CORS para o FRONT END estático e registra os blueprints.
"""

from flask import Flask

from routes_anotacoes import anotacoes_bp
from routes_biblia import biblia_bp
from routes_favoritos import favoritos_bp
from routes_historico import criar_tabela_historico, historico_bp
from routes_inicio import inicio_bp
from routes_personagens import personagens_bp
from routes_pesquisa import pesquisa_bp
from routes_temas import temas_bp
from routes_usuarios import garantir_admin, usuarios_bp


def create_app():
    app = Flask(__name__)

    # ------------------------------------------------------------------
    # CORS simples (sem dependencia extra): libera o FRONT END estatico
    # (file:// ou http://localhost:...) para chamar esta API via fetch.
    # ------------------------------------------------------------------
    @app.after_request
    def _liberar_cors(resposta):
        resposta.headers["Access-Control-Allow-Origin"] = "*"
        resposta.headers["Access-Control-Allow-Headers"] = "Content-Type"
        resposta.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        return resposta

    @app.route("/<path:_qualquer>", methods=["OPTIONS"])
    @app.route("/", methods=["OPTIONS"])
    def _preflight(_qualquer=None):
        return ("", 204)

    app.register_blueprint(inicio_bp)
    app.register_blueprint(biblia_bp)
    app.register_blueprint(pesquisa_bp)
    app.register_blueprint(temas_bp)
    app.register_blueprint(personagens_bp)
    app.register_blueprint(favoritos_bp)
    app.register_blueprint(anotacoes_bp)
    app.register_blueprint(historico_bp)
    app.register_blueprint(usuarios_bp)

    return app


def bootstrap_db():
    """Prepara o banco na inicialização (tabelas + admin)."""
    criar_tabela_historico()
    garantir_admin()
