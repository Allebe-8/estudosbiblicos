# -*- coding: utf-8 -*-
"""API REST do projeto Estudos Biblicos (Flask + MariaDB/MySQL).

Areas atendidas:
  Inicio ................... GET /
  Livros/Capitulos/Versiculos  /livros, /livros/<id>, /livros/<id>/capitulos,
                               /capitulos/<id>/versiculos, /versiculos/<id>
  Pesquisa por versiculos .. GET /pesquisa/versiculos?q=texto
  Temas biblicos ........... GET /temas, /temas/<id>/versiculos
  Personagens biblicos ..... GET /personagens, /personagens/<id>
  Favoritos ................ GET/POST /favoritos, DELETE /favoritos/<id>
  Anotacoes ................ GET/POST /anotacoes,
                             GET/PUT/DELETE /anotacoes/<id>
  Historico de acessos ..... GET/POST /historico

Uso:
    pip install flask mysql-connector-python
    python api.py
"""

from flask import Flask, jsonify, request

import mysql.connector

from database import Database

app = Flask(__name__)

# ---------------------------------------------------------------------------
# CORS simples (sem dependencia extra): libera o FRONT END estatico
# (file:// ou http://localhost:...) para chamar esta API via fetch.
# ---------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------

def consultar(sql, params=()):
    db = Database()
    try:
        return db.consultar(sql, params)
    finally:
        db.fechar()


def executar(sql, params=()):
    db = Database()
    try:
        db.executar(sql, params)
    finally:
        db.fechar()


def inserir(sql, params=()):
    """Executa um INSERT e devolve o ID gerado (mesma conexao)."""
    db = Database()
    try:
        cursor = db.conn.cursor()
        cursor.execute(sql, params)
        novo_id = cursor.lastrowid
        db.conn.commit()
        cursor.close()
        return novo_id
    finally:
        db.fechar()


def erro(mensagem, status=400):
    return jsonify({"erro": mensagem}), status


def formatar_data(valor):
    return valor.strftime("%Y-%m-%d %H:%M:%S") if valor is not None else None


def inteirar(valor, padrao, maximo=100):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return padrao
    return max(1, min(numero, maximo))


def referencia_versiculo(linha):
    """Monta o dicionario padrao de um versiculo com sua referencia."""
    livro, capitulo, numero, texto, versiculo_id = linha
    return {
        "versiculo_id": versiculo_id,
        "livro": livro,
        "capitulo": capitulo,
        "numero": numero,
        "referencia": f"{livro} {capitulo}:{numero}",
        "texto": texto,
    }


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


# --------------------------------------------------------------------------
# Inicio
# --------------------------------------------------------------------------

@app.route("/")
def inicio():
    return jsonify({
        "nome": "API Estudos Biblicos",
        "versao": "1.0",
        "rotas": {
            "livros": ["GET /livros", "GET /livros/<id>",
                       "GET /livros/<id>/capitulos",
                       "GET /capitulos/<id>/versiculos",
                       "GET /versiculos/<id>"],
            "pesquisa": ["GET /pesquisa/versiculos?q=texto"],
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
        },
    })


# --------------------------------------------------------------------------
# Livros, Capitulos e Versiculos
# --------------------------------------------------------------------------

@app.route("/livros")
def listar_livros():
    linhas = consultar(
        "SELECT `ID`, `Nome`, `Testamento`, `Ordem`"
        " FROM `livro` ORDER BY `Ordem`"
    )
    return jsonify([
        {"id": i, "nome": n, "testamento": t, "ordem": o}
        for i, n, t, o in linhas
    ])


@app.route("/livros/<int:livro_id>")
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


@app.route("/livros/<int:livro_id>/capitulos")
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


@app.route("/capitulos/<int:capitulo_id>/versiculos")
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


@app.route("/versiculos/<int:versiculo_id>")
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


# --------------------------------------------------------------------------
# Pesquisa por versiculos
# --------------------------------------------------------------------------

@app.route("/pesquisa/versiculos")
def pesquisar_versiculos():
    termo = (request.args.get("q") or "").strip()
    if not termo:
        return erro("Parâmetro 'q' é obrigatório. Ex.: /pesquisa/versiculos?q=amor")
    limite = inteirar(request.args.get("limite"), 20)
    linhas = consultar(
        "SELECT l.`Nome`, c.`Numero`, v.`Numero`, v.`Texto`, v.`ID`"
        " FROM `versiculo` v"
        " JOIN `capitulo` c ON c.`ID` = v.`CapituloID`"
        " JOIN `livro` l ON l.`ID` = c.`LivroID`"
        " WHERE v.`Texto` LIKE %s"
        " ORDER BY l.`Ordem`, c.`Numero`, v.`Numero`"
        " LIMIT %s",
        (f"%{termo}%", limite),
    )
    return jsonify({
        "termo": termo,
        "total": len(linhas),
        "resultados": [referencia_versiculo(l) for l in linhas],
    })


# --------------------------------------------------------------------------
# Temas biblicos
# --------------------------------------------------------------------------

@app.route("/temas")
def listar_temas():
    linhas = consultar(
        "SELECT t.`ID`, t.`Nome`, COUNT(vt.`VersiculoID`)"
        " FROM `tema` t"
        " LEFT JOIN `versiculotema` vt ON vt.`TemaID` = t.`ID`"
        " GROUP BY t.`ID`, t.`Nome` ORDER BY t.`Nome`"
    )
    return jsonify([
        {"id": i, "nome": n, "total_versiculos": total}
        for i, n, total in linhas
    ])


@app.route("/temas/<int:tema_id>/versiculos")
def listar_versiculos_tema(tema_id):
    tema = consultar("SELECT `ID`, `Nome` FROM `tema` WHERE `ID` = %s", (tema_id,))
    if not tema:
        return erro("Tema não encontrado.", 404)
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
    return jsonify({
        "id": tema[0][0],
        "nome": tema[0][1],
        "total": len(linhas),
        "versiculos": [referencia_versiculo(l) for l in linhas],
    })


# --------------------------------------------------------------------------
# Personagens biblicos
# --------------------------------------------------------------------------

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


@app.route("/personagens")
def listar_personagens():
    try:
        linhas = consultar(SQL_PERSONAGEM + " ORDER BY p.`ID`")
    except mysql.connector.Error as err:
        if err.errno == 1146:
            return erro(tabela_personagem_ausente(err), 500)
        raise
    return jsonify([montar_personagem(l) for l in linhas])


@app.route("/personagens/<int:personagem_id>")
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


# --------------------------------------------------------------------------
# Favoritos
# --------------------------------------------------------------------------

@app.route("/favoritos")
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


@app.route("/favoritos", methods=["POST"])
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


@app.route("/favoritos/<int:favorito_id>", methods=["DELETE"])
def remover_favorito(favorito_id):
    existe = consultar(
        "SELECT `ID` FROM `favoritos` WHERE `ID` = %s", (favorito_id,)
    )
    if not existe:
        return erro("Favorito não encontrado.", 404)
    executar("DELETE FROM `favoritos` WHERE `ID` = %s", (favorito_id,))
    return jsonify({"mensagem": "Favorito removido."})


# --------------------------------------------------------------------------
# Anotacoes
# --------------------------------------------------------------------------

@app.route("/anotacoes")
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


@app.route("/anotacoes/<int:anotacao_id>")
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


@app.route("/anotacoes", methods=["POST"])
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


@app.route("/anotacoes/<int:anotacao_id>", methods=["PUT"])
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


@app.route("/anotacoes/<int:anotacao_id>", methods=["DELETE"])
def remover_anotacao(anotacao_id):
    existe = consultar(
        "SELECT `ID` FROM `anotacoes` WHERE `ID` = %s", (anotacao_id,)
    )
    if not existe:
        return erro("Anotação não encontrada.", 404)
    executar("DELETE FROM `anotacoes` WHERE `ID` = %s", (anotacao_id,))
    return jsonify({"mensagem": "Anotação removida."})


# --------------------------------------------------------------------------
# Historico de acessos
# --------------------------------------------------------------------------

@app.route("/historico")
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


@app.route("/historico", methods=["POST"])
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


if __name__ == "__main__":
    criar_tabela_historico()
    app.run(host="127.0.0.1", port=5000, debug=True)
