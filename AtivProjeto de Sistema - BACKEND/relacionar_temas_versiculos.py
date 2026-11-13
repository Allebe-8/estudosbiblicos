#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Relaciona temas biblicos aos versiculos do banco `estudosbiblicos`.

Uso:
    python relacionar_temas_versiculos.py
    python relacionar_temas_versiculos.py --tema fe
    python relacionar_temas_versiculos.py --limpar
    python relacionar_temas_versiculos.py --somente-listar

O que faz:
  1. Garante que os 7 temas existam na tabela `tema`
     (fe, amor, gratidao, esperanca, perdao, obediencia, superacao).
  2. Localiza cada versiculo indicado na tabela `versiculo`
     (via `livro` + `capitulo`) e cria o vinculo na tabela
     `versiculotema` (N:N entre versiculo e tema).
  3. Exibe um resumo por tema: novos vinculos, ja existentes e
     referencias nao encontradas no banco.

Todas as referencias abaixo pertencem ao Pentateuco (Gênesis a
Deuteronômio), que e o conteudo atualmente populado no banco pelo
script `popular_pentateuco_arc1911.py`. Cada tema tem de 12 a 13
versiculos (dentro da faixa pedida de 10 a 15).

O script e idempotente: pode ser executado varias vezes sem duplicar
vinculos (usa INSERT IGNORE na PK composta de `versiculotema`).
Use --limpar para apagar os vinculos atuais antes de relacionar.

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

# Tema -> lista de (Livro, Capitulo, Versiculo).
# Nomes dos livros identicos aos gravados em `livro.Nome`.
TEMAS_VERSICULOS = {
    "Fé": [
        ("Gênesis", 15, 6),     # Creu Abraao no Senhor
        ("Gênesis", 17, 1),     # Anda em minha presenca
        ("Gênesis", 22, 8),     # Deus provera para si o cordeiro
        ("Gênesis", 28, 15),    # Eis que estou contigo
        ("Gênesis", 50, 20),    # Deus o intentou em bem
        ("Êxodo", 14, 13),      # Vede a salvacao do Senhor
        ("Êxodo", 14, 14),      # O Senhor pelejara por vos
        ("Êxodo", 33, 14),      # A minha presenca ira contigo
        ("Números", 23, 19),    # Deus nao e homem para que minta
        ("Deuteronômio", 1, 30),  # O Senhor pelejara por vos
        ("Deuteronômio", 31, 6),  # Esforcai-vos, nao temais
        ("Deuteronômio", 31, 8),  # O Senhor nao te deixara
    ],
    "Amor": [
        ("Gênesis", 24, 67),    # Isaque amou a Rebeca
        ("Gênesis", 29, 20),    # Jaco serviu sete anos por Raquel
        ("Êxodo", 20, 6),       # Misericordia aos que me amam
        ("Êxodo", 34, 6),       # Senhor misericordioso e piedoso
        ("Levítico", 19, 18),   # Amaras o teu proximo como a ti mesmo
        ("Deuteronômio", 6, 5),   # Amaras o Senhor de todo o coracao
        ("Deuteronômio", 7, 8),   # Porque o Senhor vos amava
        ("Deuteronômio", 7, 9),   # Deus fiel aos que o amam
        ("Deuteronômio", 10, 12), # Que ames ao Senhor teu Deus
        ("Deuteronômio", 11, 1),  # Amaras, pois, ao Senhor
        ("Deuteronômio", 30, 6),  # Para amares o Senhor, para que vivas
        ("Deuteronômio", 30, 16), # Amando ao Senhor teu Deus
    ],
    "Gratidão": [
        ("Gênesis", 28, 22),    # Voto e dizimo de Jaco
        ("Gênesis", 32, 10),    # Menor sou que todas as beneficencias
        ("Êxodo", 15, 1),       # Cantarei ao Senhor (cantico de Moises)
        ("Êxodo", 15, 2),       # O Senhor e a minha forca e o meu cantico
        ("Êxodo", 23, 16),      # Festa dos frutos das tuas searas
        ("Levítico", 7, 12),    # Sacrificio de acao de gracas
        ("Números", 6, 24),     # O Senhor te abencoe e te guarde
        ("Números", 6, 25),     # O Senhor faca resplandecer o seu rosto
        ("Números", 6, 26),     # O Senhor sobre ti levante o seu rosto
        ("Deuteronômio", 8, 10),  # Comeras, te fartaras e louvaras
        ("Deuteronômio", 16, 17), # Cada um oferecera conforme a bencao
        ("Deuteronômio", 26, 10), # Oferta das primicias
    ],
    "Esperança": [
        ("Gênesis", 3, 15),     # A semente ferira a cabeca da serpente
        ("Gênesis", 12, 3),     # Em ti serao benditas as familias da terra
        ("Gênesis", 26, 24),    # Nao temas, porque eu sou contigo
        ("Gênesis", 46, 4),     # Certamente te farei tornar a subir
        ("Gênesis", 49, 18),    # A tua salvacao espero, o Senhor
        ("Êxodo", 6, 6),        # Eu vos tirarei e vos livrarei
        ("Êxodo", 6, 7),        # Eu vos tomarei por meu povo
        ("Êxodo", 19, 5),       # Sereis a minha propriedade peculiar
        ("Números", 24, 17),    # Uma estrela procedera de Jaco
        ("Deuteronômio", 4, 31),  # Nao te desamparara
        ("Deuteronômio", 33, 27), # O Deus eterno te seja habitacao
        ("Deuteronômio", 33, 29), # Bem-aventurado tu, o Israel
    ],
    "Perdão": [
        ("Gênesis", 33, 4),     # Esau abracou e beijou a Jaco
        ("Gênesis", 50, 17),    # Perdoa a transgressao de teus irmaos
        ("Gênesis", 50, 21),    # Jose sustenta os irmaos que o venderam
        ("Êxodo", 32, 32),      # Moises intercede: perdoa o seu pecado
        ("Êxodo", 34, 7),       # Que perdoa a iniquidade
        ("Êxodo", 34, 9),       # Perdoa a nossa iniquidade
        ("Levítico", 16, 30),   # Expiacao para purificar-vos
        ("Levítico", 19, 22),   # Propriciacao, e lhe sera perdoado
        ("Números", 14, 19),    # Perdoa a iniquidade deste povo
        ("Números", 14, 20),    # Conforme a tua palavra, lhe perdoei
        ("Números", 15, 28),    # Expiacao, e ser-lhe-a perdoado
        ("Deuteronômio", 21, 8),  # Se propicio ao teu povo
    ],
    "Obediência": [
        ("Gênesis", 6, 22),     # Noe fez conforme Deus lhe mandou
        ("Gênesis", 12, 4),     # Abrao partiu como o Senhor lhe dissera
        ("Gênesis", 22, 18),    # Porquanto obedeceste a minha voz
        ("Gênesis", 26, 5),     # Abraao obedeceu a minha voz
        ("Êxodo", 23, 22),      # Se diligentemente ouvires a minha voz
        ("Êxodo", 24, 7),       # Tudo o que o Senhor falou faremos
        ("Levítico", 26, 3),    # Se andardes nos meus estatutos
        ("Deuteronômio", 5, 33),  # Andareis em todo o caminho que vos manda
        ("Deuteronômio", 6, 3),   # Ouve, pois, o Israel, e atenta em os guardar
        ("Deuteronômio", 11, 27), # Bencao quando cumprirdes os mandamentos
        ("Deuteronômio", 28, 1),  # Se atentamente ouvires a voz do Senhor
        ("Deuteronômio", 28, 2),  # Todas estas bencaos virao sobre ti
    ],
    "Superação": [
        ("Gênesis", 32, 28),    # Lutaste com Deus e prevaleceste
        ("Gênesis", 39, 2),     # O Senhor estava com Jose
        ("Gênesis", 39, 21),    # O Senhor estava com Jose no carcere
        ("Gênesis", 41, 52),    # Deus me fez crescer na terra da aflicao
        ("Êxodo", 14, 13),      # Nao temais; estai quietos (travessia)
        ("Êxodo", 17, 11),      # Quando Moises levantava a mao, prevalecia
        ("Números", 13, 30),    # Subamos animosamente (Calebe)
        ("Números", 14, 9),     # O Senhor e conosco, nao os temais
        ("Deuteronômio", 1, 29),  # Nao vos espanteis, nem os temais
        ("Deuteronômio", 3, 22),  # O Senhor peleja por vos
        ("Deuteronômio", 20, 1),  # Quando saires a peleja, nao os temeras
        ("Deuteronômio", 20, 4),  # O Senhor vai convosco a pelejar
        ("Deuteronômio", 31, 7),  # Esforca-te e tem bom animo (a Josue)
    ],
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


def garantir_temas(conn, temas):
    """Cria os temas que faltam e devolve {nome: id}."""
    cur = conn.cursor()
    try:
        ids = {}
        for nome in temas:
            cur.execute("SELECT `ID` FROM `tema` WHERE `Nome` = %s", (nome,))
            row = cur.fetchone()
            if row:
                ids[nome] = row[0]
            else:
                cur.execute("INSERT INTO `tema` (`Nome`) VALUES (%s)", (nome,))
                ids[nome] = cur.lastrowid
                print(f"Tema criado: {nome} (ID {ids[nome]})")
        conn.commit()
        return ids
    finally:
        cur.close()


def buscar_versiculo_id(cur, livro, capitulo, versiculo):
    cur.execute(
        "SELECT v.`ID`"
        " FROM `versiculo` v"
        " JOIN `capitulo` c ON c.`ID` = v.`CapituloID`"
        " JOIN `livro` l ON l.`ID` = c.`LivroID`"
        " WHERE l.`Nome` = %s AND c.`Numero` = %s AND v.`Numero` = %s",
        (livro, capitulo, versiculo),
    )
    row = cur.fetchone()
    return row[0] if row else None


def relacionar(conn, temas_ids):
    """Cria os vinculos em `versiculotema`. Devolve o resumo por tema."""
    resumo = {}
    cur = conn.cursor()
    try:
        for tema, referencias in TEMAS_VERSICULOS.items():
            if tema not in temas_ids:
                continue
            novos, existentes, faltando = 0, 0, []
            for livro, capitulo, versiculo in referencias:
                vers_id = buscar_versiculo_id(cur, livro, capitulo, versiculo)
                if vers_id is None:
                    faltando.append(f"{livro} {capitulo}:{versiculo}")
                    continue
                cur.execute(
                    "INSERT IGNORE INTO `versiculotema`"
                    " (`VersiculoID`, `TemaID`) VALUES (%s, %s)",
                    (vers_id, temas_ids[tema]),
                )
                if cur.rowcount:
                    novos += 1
                else:
                    existentes += 1
            conn.commit()
            resumo[tema] = (novos, existentes, faltando)
    finally:
        cur.close()
    return resumo


def listar(conn):
    """Mostra quantos versiculos cada tema tem vinculados."""
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT t.`Nome`, COUNT(vt.`VersiculoID`)"
            " FROM `tema` t"
            " LEFT JOIN `versiculotema` vt ON vt.`TemaID` = t.`ID`"
            " GROUP BY t.`ID`, t.`Nome`"
            " ORDER BY t.`Nome`"
        )
        linhas = cur.fetchall()
    finally:
        cur.close()
    print("\nVersiculos por tema no banco:")
    for nome, total in linhas:
        print(f"  {nome}: {total} versiculo(s)")
    return linhas


def parse_args():
    p = argparse.ArgumentParser(
        description="Relaciona temas biblicos aos versiculos (tabela versiculotema).")
    p.add_argument("--host", default=os.getenv("DB_HOST", "localhost"))
    p.add_argument("--port", type=int, default=int(os.getenv("DB_PORT", "3307")))
    p.add_argument("--user", default=os.getenv("DB_USER", "root"))
    p.add_argument("--password", default=os.getenv("DB_PASSWORD", ""))
    p.add_argument("--database", default=os.getenv("DB_NAME", "EstudosBiblicos"))
    p.add_argument("--tema", default=None,
                   help="Relaciona apenas um tema (ex.: --tema fe).")
    p.add_argument("--limpar", action="store_true",
                   help="Apaga os vinculos atuais de versiculotema antes de relacionar.")
    p.add_argument("--somente-listar", action="store_true",
                   help="Apenas mostra a contagem atual por tema, sem alterar nada.")
    return p.parse_args()


def filtrar_temas(nome_opcao):
    if not nome_opcao:
        return dict(TEMAS_VERSICULOS)
    alvo = normalizar(nome_opcao)
    for nome in TEMAS_VERSICULOS:
        if normalizar(nome) == alvo:
            return {nome: TEMAS_VERSICULOS[nome]}
    disponiveis = ", ".join(TEMAS_VERSICULOS)
    raise SystemExit(f"Tema '{nome_opcao}' nao reconhecido. Disponiveis: {disponiveis}")


def main() -> None:
    args = parse_args()
    selecionados = filtrar_temas(args.tema)
    conn = conectar(args)
    try:
        if args.somente_listar:
            listar(conn)
            return
        if args.limpar:
            cur = conn.cursor()
            try:
                cur.execute("DELETE FROM `versiculotema`")
                conn.commit()
                print("Vinculos anteriores de `versiculotema` apagados.")
            finally:
                cur.close()
        temas_ids = garantir_temas(conn, selecionados)
        resumo = relacionar(conn, temas_ids)
        print("\nResumo do relacionamento:")
        total_novos = 0
        for tema, (novos, existentes, faltando) in resumo.items():
            total_novos += novos
            print(f"  {tema}: {novos} novo(s), {existentes} ja existente(s), "
                  f"{len(faltando)} nao encontrado(s)")
            for ref in faltando:
                print(f"    ! Nao encontrado no banco: {ref}")
        print(f"\nConcluido: {total_novos} novo(s) vinculo(s) criado(s).")
        listar(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
