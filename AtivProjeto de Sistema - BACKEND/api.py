# -*- coding: utf-8 -*-
"""API REST do projeto Estudos Biblicos (Flask + MariaDB/MySQL).

Ponto de entrada (compatível com `python api.py`). A aplicação é
montada em app.py e as rotas vivem nos módulos routes_* por domínio:

  Inicio ................... routes_inicio      GET /
  Livros/Capitulos/Versiculos  routes_biblia    /livros, /livros/<id>,
                               /livros/<id>/capitulos,
                               /capitulos/<id>/versiculos, /versiculos/<id>
  Pesquisa por versiculos .. routes_pesquisa    GET /pesquisa/versiculos?q=texto
  Temas biblicos ........... routes_temas       GET /temas, /temas/<id>/versiculos
  Personagens biblicos ..... routes_personagens GET /personagens, /personagens/<id>
  Favoritos ................ routes_favoritos   GET/POST /favoritos,
                             DELETE /favoritos/<id>
  Anotacoes ................ routes_anotacoes   GET/POST /anotacoes,
                             GET/PUT/DELETE /anotacoes/<id>
  Historico de acessos ..... routes_historico   GET/POST /historico
  Usuarios ................. routes_usuarios    GET/POST /usuarios,
                             GET /usuarios/<id>, POST /login

Utilidades compartilhadas: db_utils (banco) e utils (respostas).

Uso:
    pip install flask mysql-connector-python
    python api.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mysql.connector

from app import bootstrap_db, create_app

app = create_app()


if __name__ == "__main__":
    try:
        bootstrap_db()
    except mysql.connector.Error as err:
        print("Não foi possível conectar ao MariaDB/MySQL.")
        print(f"Detalhe: {err}")
        print("Confira: MariaDB ligado, porta 3307, database EstudosBiblicos")
        print("(ou ajuste via variáveis DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME).")
        sys.exit(1)
    app.run(host="127.0.0.1", port=5000, debug=True)
