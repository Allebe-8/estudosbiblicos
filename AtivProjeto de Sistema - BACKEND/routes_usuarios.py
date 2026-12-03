# -*- coding: utf-8 -*-
"""Usuários e login.

Rotas:
  GET /usuarios
  POST /usuarios
  GET /usuarios/<id>
  POST /login

Também é dono da garantia do usuário administrador
(função garantir_admin, usada na inicialização).
"""

from flask import Blueprint, jsonify, request

from db_utils import consultar, executar, inserir
from Usuario import Usuario
from utils import erro

usuarios_bp = Blueprint("usuarios", __name__)


def validar_nome_usuario(nome):
    """Normaliza o nome ou devolve a mensagem de erro (None se valido)."""
    if not isinstance(nome, str) or not nome.strip():
        return None, "Informe o 'nome' do usuário."
    nome = nome.strip()
    if len(nome) > Usuario.TAMANHO_MAX_NOME:
        return None, (
            f"Nome deve ter até {Usuario.TAMANHO_MAX_NOME} caracteres."
        )
    return nome, None


def montar_usuario(linha):
    i, nome = linha
    return {"id": i, "nome": nome, "e_admin": nome == Usuario.ADMIN_NOME}


def garantir_admin():
    """Garante o usuario administrador (allebe) cadastrado no banco."""
    existe = consultar(
        "SELECT `ID` FROM `usuario` WHERE `Nome` = %s",
        (Usuario.ADMIN_NOME,),
    )
    if not existe:
        executar(
            "INSERT INTO `usuario` (`Nome`, `SenhaHash`) VALUES (%s, %s)",
            (Usuario.ADMIN_NOME, Usuario.ADMIN_SENHA),
        )


@usuarios_bp.route("/usuarios")
def listar_usuarios():
    linhas = consultar("SELECT `ID`, `Nome` FROM `usuario` ORDER BY `ID`")
    return jsonify([montar_usuario(l) for l in linhas])


@usuarios_bp.route("/usuarios", methods=["POST"])
def criar_usuario():
    dados = request.get_json(silent=True) or {}
    nome, mensagem = validar_nome_usuario(dados.get("nome"))
    if mensagem:
        return erro(mensagem)
    senha = dados.get("senha") or ""
    if not senha:
        return erro("Informe a 'senha' do usuário.")
    try:
        # Valida pelas mesmas regras da classe Usuario.
        Usuario(0, nome, senha)
    except ValueError as exc:
        return erro(str(exc))
    novo_id = inserir(
        "INSERT INTO `usuario` (`Nome`, `SenhaHash`) VALUES (%s, %s)",
        (nome, senha),
    )
    return jsonify({"id": novo_id, "nome": nome,
                    "e_admin": nome == Usuario.ADMIN_NOME,
                    "mensagem": "Usuário criado."}), 201


@usuarios_bp.route("/usuarios/<int:usuario_id>")
def obter_usuario(usuario_id):
    linhas = consultar(
        "SELECT `ID`, `Nome` FROM `usuario` WHERE `ID` = %s",
        (usuario_id,),
    )
    if not linhas:
        return erro("Usuário não encontrado.", 404)
    perfil = montar_usuario(linhas[0])
    perfil["totais"] = {}
    for tabela, chave in (("favoritos", "favoritos"),
                          ("anotacoes", "anotacoes"),
                          ("historicoacesso", "acessos")):
        total = consultar(
            f"SELECT COUNT(*) FROM `{tabela}` WHERE `UsuarioID` = %s",
            (usuario_id,),
        )
        perfil["totais"][chave] = total[0][0] if total else 0
    return jsonify(perfil)


@usuarios_bp.route("/login", methods=["POST"])
def login():
    dados = request.get_json(silent=True) or {}
    nome = (dados.get("nome") or "").strip()
    senha = dados.get("senha") or ""
    if not nome or not senha:
        return erro("Informe 'nome' e 'senha'.")
    linhas = consultar(
        "SELECT `ID`, `Nome`, `SenhaHash` FROM `usuario` WHERE `Nome` = %s",
        (nome,),
    )
    if not linhas:
        return erro("Usuário ou senha inválidos.", 401)
    i, nome_banco, senha_banco = linhas[0]
    try:
        usuario = Usuario(i, nome_banco, senha_banco)
    except ValueError:
        return erro("Usuário ou senha inválidos.", 401)
    if not usuario.verificar_senha(senha):
        return erro("Usuário ou senha inválidos.", 401)
    return jsonify(montar_usuario((i, nome_banco)))
