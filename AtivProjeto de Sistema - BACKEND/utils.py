# -*- coding: utf-8 -*-
"""Utilidades compartilhadas das rotas da API.

Formatação de respostas, parâmetros e versículos. Não acessa o banco
nem conhece nenhum domínio específico.
"""

from flask import jsonify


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
