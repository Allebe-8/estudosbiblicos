#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Relaciona personagens biblicos aos capitulos de apresentacao.

Uso:
    python relacionar_personagens_capitulos.py
    python relacionar_personagens_capitulos.py --personagem moises
    python relacionar_personagens_capitulos.py --limpar
    python relacionar_personagens_capitulos.py --somente-listar

O que faz:
  1. Cria as tabelas `personagem` e `personagemcapitulo`, se nao
     existirem (mesmo padrao das tabelas de `estudosbiblicos.sql`).
  2. Cadastra os 5 personagens: Abraao, Isaque, Jaco, Jose e Moises.
  3. Vincula cada personagem ao capitulo em que e apresentado
     (apenas o capitulo de apresentacao, nao os demais).
  4. Exibe um relatorio por personagem: livros em que aparece e o
     capitulo em que e apresentado, com um trecho do versiculo 1.

Capitulos de apresentacao (narrativa, no Pentateuco):
  Abraao -> Genesis 12 (chamado de Abrao)
  Isaque -> Genesis 21 (nascimento de Isaque)
  Jaco   -> Genesis 25 (nascimento de Jaco e Esau)
  Jose   -> Genesis 37 (Jose, seus sonhos e a venda)
  Moises -> Exodo 2 (nascimento de Moises)

O script e idempotente: pode ser executado varias vezes sem duplicar
registros nem vinculos. Use --limpar para apagar os vinculos atuais
antes de relacionar.

Conexao padrao = mesma de `database.py` (host, porta 3307, root, sem
senha, database EstudosBiblicos). Sobrescreva via argumentos ou env:
  DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME
"""

import argparse
import os
import sys
import unicodedata

try:
    import mysql.connector
except ImportError:  # pragma: no cover
    print("Falta o pacote mysql-connector-python.")
    print("Instale com: pip install mysql-connector-python")
    sys.exit(1)

# Personagem -> descricao, livros em que aparece e (Livro, Capitulo)
# de apresentacao. Nomes dos livros identicos aos de `livro.Nome`.
PERSONAGENS = {
    "Abraão": {
        "descricao": "Pai da fé; chamado por Deus em Gênesis 12.",
        "livros": ["Gênesis"],
        "apresentacao": ("Gênesis", 12),  # Chamado de Abrão
    },
    "Isaque": {
        "descricao": "Filho de Abraão e Sara; pai de Jacó e Esaú.",
        "livros": ["Gênesis"],
        "apresentacao": ("Gênesis", 21),  # Nascimento de Isaque
    },
    "Jacó": {
        "descricao": "Pai das doze tribos; teve o nome mudado para Israel.",
        "livros": ["Gênesis"],
        "apresentacao": ("Gênesis", 25),  # Nascimento de Jacó e Esaú
    },
    "José": {
        "descricao": "Vendido pelos irmãos; tornou-se governador do Egito.",
        "livros": ["Gênesis"],
        "apresentacao": ("Gênesis", 37),  # José, seus sonhos e a venda
    },
    "Moisés": {
        "descricao": "Libertador do povo de Israel no Êxodo.",
        "livros": ["Êxodo", "Levítico", "Números", "Deuteronômio"],
        "apresentacao": ("Êxodo", 2),  # Nascimento de Moisés
    },
}


def normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ASCII", "ignore").decode()
    return sem_acento.lower().strip()


def conectar(args):
    return mysql.connector.connect(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        database=args.database,
        charset="utf8mb4",
        autocommit=False,
    )


def criar_tabelas(conn) -> None:
    cur = conn.cursor()
    try:
        cur.execute(
            "CREATE TABLE IF NOT EXISTS `personagem` ("
            " `ID` int(11) NOT NULL AUTO_INCREMENT,"
            " `Nome` varchar(100) NOT NULL,"
            " `Descricao` varchar(255) NOT NULL DEFAULT '',"
            " PRIMARY KEY (`ID`),"
            " UNIQUE KEY `Nome` (`Nome`)"
            ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"
            " COLLATE=utf8mb4_unicode_ci"
        )
        cur.execute(
            "CREATE TABLE IF NOT EXISTS `personagemcapitulo` ("
            " `PersonagemID` int(11) NOT NULL,"
            " `CapituloID` int(11) NOT NULL,"
            " PRIMARY KEY (`PersonagemID`,`CapituloID`),"
            " KEY `FK_PersonagemCapitulo_Capitulo` (`CapituloID`),"
            " CONSTRAINT `FK_PersonagemCapitulo_Personagem`"
            " FOREIGN KEY (`PersonagemID`) REFERENCES `personagem` (`ID`),"
            " CONSTRAINT `FK_PersonagemCapitulo_Capitulo`"
            " FOREIGN KEY (`CapituloID`) REFERENCES `capitulo` (`ID`)"
            ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"
            " COLLATE=utf8mb4_unicode_ci"
        )
        conn.commit()
    finally:
        cur.close()


def garantir_personagens(conn, personagens):
    """Cadastra os personagens que faltam e devolve {nome: id}."""
    cur = conn.cursor()
    try:
        ids = {}
        for nome, dados in personagens.items():
            cur.execute("SELECT `ID` FROM `personagem` WHERE `Nome` = %s", (nome,))
            row = cur.fetchone()
            if row:
                ids[nome] = row[0]
            else:
                cur.execute(
                    "INSERT INTO `personagem` (`Nome`, `Descricao`)"
                    " VALUES (%s, %s)",
                    (nome, dados["descricao"]),
                )
                ids[nome] = cur.lastrowid
                print(f"Personagem cadastrado: {nome} (ID {ids[nome]})")
        conn.commit()
        return ids
    finally:
        cur.close()


def buscar_capitulo_id(cur, livro, capitulo):
    cur.execute(
        "SELECT c.`ID`"
        " FROM `capitulo` c"
        " JOIN `livro` l ON l.`ID` = c.`LivroID`"
        " WHERE l.`Nome` = %s AND c.`Numero` = %s",
        (livro, capitulo),
    )
    row = cur.fetchone()
    return row[0] if row else None


def relacionar(conn, personagens_ids):
    """Vincula cada personagem ao capitulo de apresentacao."""
    resumo = {}
    cur = conn.cursor()
    try:
        for nome, dados in PERSONAGENS.items():
            if nome not in personagens_ids:
                continue
            livro, capitulo = dados["apresentacao"]
            cap_id = buscar_capitulo_id(cur, livro, capitulo)
            if cap_id is None:
                resumo[nome] = ("nao-encontrado", f"{livro} {capitulo}")
                continue
            cur.execute(
                "INSERT IGNORE INTO `personagemcapitulo`"
                " (`PersonagemID`, `CapituloID`) VALUES (%s, %s)",
                (personagens_ids[nome], cap_id),
            )
            resumo[nome] = ("novo" if cur.rowcount else "existente",
                            f"{livro} {capitulo}")
            conn.commit()
    finally:
        cur.close()
    return resumo


def relatorio(conn, personagens):
    """Mostra livros em que aparece e capitulo de apresentacao."""
    print("\nPersonagens x capitulos de apresentacao:")
    cur = conn.cursor()
    try:
        for nome, dados in personagens.items():
            livros = ", ".join(dados["livros"])
            cur.execute(
                "SELECT l.`Nome`, c.`Numero`, LEFT(v.`Texto`, 90)"
                " FROM `personagemcapitulo` pc"
                " JOIN `personagem` p ON p.`ID` = pc.`PersonagemID`"
                " JOIN `capitulo` c ON c.`ID` = pc.`CapituloID`"
                " JOIN `livro` l ON l.`ID` = c.`LivroID`"
                " LEFT JOIN `versiculo` v"
                " ON v.`CapituloID` = c.`ID` AND v.`Numero` = 1"
                " WHERE p.`Nome` = %s",
                (nome,),
            )
            row = cur.fetchone()
            print(f"\n  {nome}")
            print(f"    Aparece em: {livros}")
            if row:
                trecho = f" - \"{row[2]}...\"" if row[2] else ""
                print(f"    Apresentado em: {row[0]} {row[1]}{trecho}")
            else:
                print("    Apresentado em: (ainda nao relacionado)")
    finally:
        cur.close()


def parse_args():
    p = argparse.ArgumentParser(
        description="Relaciona personagens aos capitulos de apresentacao.")
    p.add_argument("--host", default=os.getenv("DB_HOST", "localhost"))
    p.add_argument("--port", type=int, default=int(os.getenv("DB_PORT", "3307")))
    p.add_argument("--user", default=os.getenv("DB_USER", "root"))
    p.add_argument("--password", default=os.getenv("DB_PASSWORD", ""))
    p.add_argument("--database", default=os.getenv("DB_NAME", "EstudosBiblicos"))
    p.add_argument("--personagem", default=None,
                   help="Relaciona apenas um personagem (ex.: --personagem moises).")
    p.add_argument("--limpar", action="store_true",
                   help="Apaga os vinculos atuais de personagemcapitulo antes de relacionar.")
    p.add_argument("--somente-listar", action="store_true",
                   help="Apenas mostra o relatorio atual, sem alterar nada.")
    return p.parse_args()


def filtrar_personagens(nome_opcao):
    if not nome_opcao:
        return dict(PERSONAGENS)
    alvo = normalizar(nome_opcao)
    for nome in PERSONAGENS:
        if normalizar(nome) == alvo:
            return {nome: PERSONAGENS[nome]}
    disponiveis = ", ".join(PERSONAGENS)
    raise SystemExit(f"Personagem '{nome_opcao}' nao reconhecido. "
                     f"Disponiveis: {disponiveis}")


def main() -> None:
    args = parse_args()
    selecionados = filtrar_personagens(args.personagem)
    conn = conectar(args)
    try:
        criar_tabelas(conn)
        if args.somente_listar:
            relatorio(conn, selecionados)
            return
        if args.limpar:
            cur = conn.cursor()
            try:
                cur.execute("DELETE FROM `personagemcapitulo`")
                conn.commit()
                print("Vinculos anteriores de `personagemcapitulo` apagados.")
            finally:
                cur.close()
        personagens_ids = garantir_personagens(conn, selecionados)
        resumo = relacionar(conn, personagens_ids)
        print("\nResumo do relacionamento:")
        for nome, (status, ref) in resumo.items():
            detalhe = {"novo": "vinculo criado",
                       "existente": "ja vinculado",
                       "nao-encontrado": "capitulo NAO encontrado no banco"}
            print(f"  {nome} -> {ref}: {detalhe[status]}")
        relatorio(conn, selecionados)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
