#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Popula o Pentateuco (ARC 1911) no banco `estudosbiblicos` (MariaDB/MySQL).

Uso:
    python popular_pentateuco_arc1911.py
    python popular_pentateuco_arc1911.py --manter-usuarios
    python popular_pentateuco_arc1911.py --offline

O que faz:
  1. Apaga os dados de estudo (versiculotema, anotacoes, favoritos,
     versiculo, capitulo, livro) e, por padrao, DESCARTA todos os
     registros da tabela `usuario` (os 3 "Joao" de teste).
  2. Baixa o texto Almeida Revista e Corrigida (pt_arc) de fonte publica
     e filtra apenas o Pentateuco: Genesis, Exodo, Levitico, Numeros,
     Deuteronomio (5 livros, 187 capitulos, ~5852 versiculos).
  3. Insere livros, capitulos e versiculos respeitando as FKs do
     `estudosbiblicos.sql`.
  4. Salva o JSON baixado em `pt_arc_cache.json` ao lado deste script,
     permitindo reexecucao offline.

Fonte do texto (ARC, dominio publico):
  https://github.com/thiagobodruk/bible (json/pt_arc.json)

Conexao padrao = mesma de `database.py` (host, porta 3307, root, sem
senha, database EstudosBiblicos). Sobrescreva via argumentos ou env:
  DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME
"""

import argparse
import json
import os
import sys
import unicodedata
import urllib.request

try:
    import mysql.connector
except ImportError:  # pragma: no cover
    print("Falta o pacote mysql-connector-python.")
    print("Instale com: pip install mysql-connector-python")
    sys.exit(1)

FONTE_PADRAO = (
    "https://raw.githubusercontent.com/thiagobodruk/bible/master/json/pt_arc.json"
)
TESTAMENTO = "Antigo Testamento"
ADMIN_NOME = "allebe"
ADMIN_SENHA = "123456"

# nome normalizado -> (Nome oficial, Ordem)
PENTATEUCO = {
    "genesis": ("Gênesis", 1),
    "exodo": ("Êxodo", 2),
    "levitico": ("Levítico", 3),
    "numeros": ("Números", 4),
    "deuteronomio": ("Deuteronômio", 5),
}

CAPITULOS_ESPERADOS = {
    "Gênesis": 50,
    "Êxodo": 40,
    "Levítico": 27,
    "Números": 36,
    "Deuteronômio": 34,
}

# Amostra offline de emergencia: Genesis 1 (ARC) completo, 31 versiculos.
# Usada apenas com --offline e sem cache local.
AMOSTRA_GENESIS_1 = [
    "No princípio, criou Deus os céus e a terra.",
    "E a terra era sem forma e vazia; e havia trevas sobre a face do abismo; e o Espírito de Deus se movia sobre a face das águas.",
    "E disse Deus: Haja luz. E houve luz.",
    "E viu Deus que era boa a luz; e fez Deus separação entre a luz e as trevas.",
    "E Deus chamou à luz Dia; e às trevas chamou Noite. E foi a tarde e a manhã: o dia primeiro.",
    "E disse Deus: Haja uma expansão no meio das águas, e haja separação entre águas e águas.",
    "E fez Deus a expansão e fez separação entre as águas que estavam debaixo da expansão e as águas que estavam sobre a expansão. E assim foi.",
    "E chamou Deus à expansão Céus; e foi a tarde e a manhã: o dia segundo.",
    "E disse Deus: Ajuntem-se as águas debaixo dos céus num lugar; e apareça a porção seca. E assim foi.",
    "E chamou Deus à porção seca Terra; e ao ajuntamento das águas chamou Mares. E viu Deus que era bom.",
    "E disse Deus: Produza a terra erva verde, erva que dê semente, árvore frutífera que dê fruto segundo a sua espécie, cuja semente esteja nela sobre a terra. E assim foi.",
    "E a terra produziu erva, erva dando semente conforme a sua espécie e árvore frutífera, cuja semente está nela conforme a sua espécie. E viu Deus que era bom.",
    "E foi a tarde e a manhã: o dia terceiro.",
    "E disse Deus: Haja luminares na expansão dos céus, para haver separação entre o dia e a noite; e sejam eles para sinais e para tempos determinados e para dias e anos.",
    "E sejam para luminares na expansão dos céus, para alumiar a terra. E assim foi.",
    "E fez Deus os dois grandes luminares: o luminar maior para governar o dia, e o luminar menor para governar a noite; e fez as estrelas.",
    "E Deus os pôs na expansão dos céus para alumiar a terra,",
    "e para governar o dia e a noite, e para fazer separação entre a luz e as trevas. E viu Deus que era bom.",
    "E foi a tarde e a manhã: o dia quarto.",
    "E disse Deus: Produzam as águas abundantemente répteis de alma vivente; e voem as aves sobre a face da expansão dos céus.",
    "E Deus criou as grandes baleias, e todo réptil de alma vivente que as águas abundantemente produziram conforme as suas espécies, e toda ave de asas conforme a sua espécie. E viu Deus que era bom.",
    "E Deus os abençoou, dizendo: Frutificai, e multiplicai-vos, e enchei as águas nos mares; e as aves se multipliquem na terra.",
    "E foi a tarde e a manhã: o dia quinto.",
    "E disse Deus: Produza a terra alma vivente conforme a sua espécie; gado, e répteis, e bestas-feras da terra conforme a sua espécie. E assim foi.",
    "E fez Deus as bestas-feras da terra conforme a sua espécie, e o gado conforme a sua espécie, e todo o réptil da terra conforme a sua espécie. E viu Deus que era bom.",
    "E disse Deus: Façamos o homem à nossa imagem, conforme a nossa semelhança; e domine sobre os peixes do mar, e sobre as aves dos céus, e sobre o gado, e sobre toda a terra, e sobre todo réptil que se move sobre a terra.",
    "E criou Deus o homem à sua imagem; à imagem de Deus o criou; macho e fêmea os criou.",
    "E Deus os abençoou e Deus lhes disse: Frutificai, e multiplicai-vos, e enchei a terra, e sujeitai-a; e dominai sobre os peixes do mar, e sobre as aves dos céus, e sobre todo o animal que se move sobre a terra.",
    "E disse Deus: Eis que vos tenho dado toda erva que dá semente e que está sobre a face de toda a terra e toda árvore em que há fruto de árvore que dá semente; ser-vos-ão para mantimento.",
    "E a todo animal da terra, e a toda ave dos céus, e a todo réptil da terra, em que há alma vivente, toda a erva verde lhes será para mantimento. E assim foi.",
    "E viu Deus tudo quanto tinha feito, e eis que era muito bom; e foi a tarde e a manhã: o dia sexto.",
]


def normalizar(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ASCII", "ignore").decode()
    return sem_acento.lower().strip()


def conectar(args) -> "mysql.connector.MySQLConnection":
    return mysql.connector.connect(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        database=args.database,
        charset="utf8mb4",
        autocommit=False,
    )


def limpar_banco(conn, manter_usuarios: bool) -> None:
    """Apaga dados de estudo; por padrao descarta tambem `usuario`."""
    cur = conn.cursor()
    try:
        cur.execute("SET FOREIGN_KEY_CHECKS=0")
        cur.execute("DELETE FROM `versiculotema`")
        for tabela in ("anotacoes", "favoritos",
                       "versiculo", "capitulo", "livro"):
            cur.execute(f"DELETE FROM `{tabela}`")
            cur.execute(f"ALTER TABLE `{tabela}` AUTO_INCREMENT = 1")
        if not manter_usuarios:
            cur.execute("DELETE FROM `usuario`")
            cur.execute("ALTER TABLE `usuario` AUTO_INCREMENT = 1")
            print("Tabela `usuario`: registros de teste descartados.")
        else:
            print("Tabela `usuario`: mantida (--manter-usuarios).")
        cur.execute("SET FOREIGN_KEY_CHECKS=1")
        conn.commit()
    finally:
        cur.close()


def garantir_admin(conn) -> None:
    """Garante o usuario administrador (mesmo contrato da classe Usuario)."""
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT `ID` FROM `usuario` WHERE `Nome` = %s",
            (ADMIN_NOME,),
        )
        if not cur.fetchone():
            cur.execute(
                "INSERT INTO `usuario` (`Nome`, `SenhaHash`) VALUES (%s, %s)",
                (ADMIN_NOME, ADMIN_SENHA),
            )
            conn.commit()
            print(f"Usuario administrador '{ADMIN_NOME}' criado.")
        else:
            print(f"Usuario administrador '{ADMIN_NOME}' ja cadastrado.")
    finally:
        cur.close()


def baixar_dados(url: str, cache_path: str, offline: bool):
    if offline:
        if os.path.exists(cache_path):
            print(f"Modo offline: lendo cache {cache_path}")
            with open(cache_path, encoding="utf-8") as f:
                return json.load(f), "cache"
        print("Modo offline sem cache: usando amostra embutida (Genesis 1).")
        return None, "amostra"
    print(f"Baixando ARC de {url} ...")
    req = urllib.request.Request(url, headers={"User-Agent": "estudosbiblicos-seed/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        if os.path.exists(cache_path):
            print(f"Download falhou ({exc}); usando cache {cache_path}")
            with open(cache_path, encoding="utf-8") as f:
                return json.load(f), "cache"
        print(f"Download falhou ({exc}); usando amostra embutida.")
        return None, "amostra"
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False)
    print(f"Cache salvo em {cache_path}")
    return dados, "download"


def filtrar_pentateuco(dados_json):
    achados = {}
    for livro in dados_json:
        nome = livro.get("name", "")
        chave = normalizar(nome)
        if chave in PENTATEUCO:
            oficial, ordem = PENTATEUCO[chave]
            achados[oficial] = (ordem, livro.get("chapters", []))
    faltando = [of for of, _ in sorted(PENTATEUCO.values(), key=lambda x: x[1])
                if of not in achados]
    if faltando:
        disponiveis = sorted({normalizar(l.get("name", "")) for l in dados_json})
        raise SystemExit(
            "Pentateuco incompleto na fonte. Faltando: "
            + ", ".join(faltando)
            + f". Nomes na fonte: {disponiveis[:10]}..."
        )
    return [(of, o, achados[of][1]) for of, (o, _) in
            sorted(((of, v) for of, v in achados.items()), key=lambda x: x[1][0])]


def inserir_pentateuco(conn, livros_filtrados) -> tuple:
    cur = conn.cursor()
    total_caps = 0
    total_vers = 0
    try:
        for nome, ordem, capitulos in livros_filtrados:
            cur.execute(
                "INSERT INTO `livro` (`Nome`, `Testamento`, `Ordem`)"
                " VALUES (%s, %s, %s)",
                (nome, TESTAMENTO, ordem),
            )
            livro_id = cur.lastrowid
            esperado = CAPITULOS_ESPERADOS.get(nome)
            if esperado and len(capitulos) != esperado:
                print(f"Aviso: {nome} com {len(capitulos)} caps "
                      f"(esperado {esperado}).")
            for num_cap, versiculos in enumerate(capitulos, start=1):
                cur.execute(
                    "INSERT INTO `capitulo` (`Numero`, `LivroID`)"
                    " VALUES (%s, %s)",
                    (num_cap, livro_id),
                )
                cap_id = cur.lastrowid
                total_caps += 1
                linhas = [(i, texto.strip(), cap_id)
                         for i, texto in enumerate(versiculos, start=1)
                         if texto and texto.strip()]
                if linhas:
                    cur.executemany(
                        "INSERT INTO `versiculo` (`Numero`, `Texto`, `CapituloID`)"
                        " VALUES (%s, %s, %s)",
                        linhas,
                    )
                total_vers += len(linhas)
            conn.commit()
            print(f"  {nome}: {len(capitulos)} capitulos gravados.")
        return total_caps, total_vers
    finally:
        cur.close()


def inserir_amostra(conn) -> tuple:
    """Fallback offline: 5 livros + 187 capitulos + Genesis 1."""
    cur = conn.cursor()
    try:
        for chave in ("genesis", "exodo", "levitico", "numeros", "deuteronomio"):
            nome, ordem = PENTATEUCO[chave]
            cur.execute(
                "INSERT INTO `livro` (`Nome`, `Testamento`, `Ordem`)"
                " VALUES (%s, %s, %s)",
                (nome, TESTAMENTO, ordem),
            )
            livro_id = cur.lastrowid
            for num_cap in range(1, CAPITULOS_ESPERADOS[nome] + 1):
                cur.execute(
                    "INSERT INTO `capitulo` (`Numero`, `LivroID`)"
                    " VALUES (%s, %s)",
                    (num_cap, livro_id),
                )
                if nome == "Gênesis" and num_cap == 1:
                    cap_id = cur.lastrowid
                    cur.executemany(
                        "INSERT INTO `versiculo`"
                        " (`Numero`, `Texto`, `CapituloID`)"
                        " VALUES (%s, %s, %s)",
                        [(i, t, cap_id)
                         for i, t in enumerate(AMOSTRA_GENESIS_1, start=1)],
                    )
        conn.commit()
        return sum(CAPITULOS_ESPERADOS.values()), len(AMOSTRA_GENESIS_1)
    finally:
        cur.close()


def verificar(conn) -> None:
    cur = conn.cursor()
    try:
        cur.execute("SELECT COUNT(*) FROM `livro`")
        n_livros = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM `capitulo`")
        n_caps = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM `versiculo`")
        n_vers = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM `usuario`")
        n_usu = cur.fetchone()[0]
        print(f"Verificacao: {n_livros} livros, {n_caps} capitulos, "
              f"{n_vers} versiculos, {n_usu} usuarios.")
        cur.execute(
            "SELECT l.`Nome`, c.`Numero`, v.`Numero`,"
            " LEFT(v.`Texto`, 60)"
            " FROM `versiculo` v"
            " JOIN `capitulo` c ON c.`ID` = v.`CapituloID`"
            " JOIN `livro` l ON l.`ID` = c.`LivroID`"
            " WHERE l.`Ordem` = 1 AND c.`Numero` = 1 AND v.`Numero` = 1"
        )
        row = cur.fetchone()
        if row:
            print(f"Conferencia Gn 1:1 -> {row[0]} {row[1]}:{row[2]} "
                  f"\"{row[3]}...\"")
    finally:
        cur.close()


def parse_args():
    base = os.path.dirname(os.path.abspath(__file__))
    p = argparse.ArgumentParser(
        description="Popula o Pentateuco (ARC 1911) no MariaDB/MySQL.")
    p.add_argument("--host", default=os.getenv("DB_HOST", "localhost"))
    p.add_argument("--port", type=int, default=int(os.getenv("DB_PORT", "3307")))
    p.add_argument("--user", default=os.getenv("DB_USER", "root"))
    p.add_argument("--password", default=os.getenv("DB_PASSWORD", ""))
    p.add_argument("--database", default=os.getenv("DB_NAME", "EstudosBiblicos"))
    p.add_argument("--url", default=FONTE_PADRAO, help="URL do pt_arc.json")
    p.add_argument("--cache", default=os.path.join(base, "pt_arc_cache.json"))
    p.add_argument("--offline", action="store_true",
                   help="Nao baixa; usa cache ou amostra embutida.")
    p.add_argument("--manter-usuarios", action="store_true",
                   help="Nao apaga a tabela `usuario`.")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    conn = conectar(args)
    try:
        limpar_banco(conn, args.manter_usuarios)
        garantir_admin(conn)
        dados, origem = baixar_dados(args.url, args.cache, args.offline)
        if dados is None:
            total_caps, total_vers = inserir_amostra(conn)
            print("Amostra gravada (estrutura + Gn 1). Rode sem --offline "
                  "para o Pentateuco completo.")
        else:
            livros = filtrar_pentateuco(dados)
            print(f"Fonte ({origem}): Pentateuco localizado "
                  f"({len(livros)} livros). Inserindo...")
            total_caps, total_vers = inserir_pentateuco(conn, livros)
        print(f"Concluido: {total_caps} capitulos, "
              f"{total_vers} versiculos gravados.")
        verificar(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
