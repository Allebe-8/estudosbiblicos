from datetime import datetime
from Livro import Livro
from Tema import Tema
from Capitulo import Capitulo
from Versiculo import Versiculo
from Favoritos import Favoritos
from Anotacoes import Anotacoes
from Usuario import Usuario
from PersonagemBiblico import PersonagemBiblico
from HistoricoAcesso import HistoricoAcesso
from database import Database

def main():
    genesis = Livro(1, "Gênesis", "Antigo Testamento", 1)
    exodo = Livro(2, "Êxodo", "Antigo Testamento", 2)
    levitico = Livro(3, "Levítico", "Antigo Testamento", 3)
    numeros = Livro(4, "Números", "Antigo Testamento", 4)
    deuteronomio = Livro(5, "Deuteronômio", "Antigo Testamento", 5)

    genesis_1 = Capitulo(1, 1, genesis)

    tema1 = Tema(1, "Amor")

    genesis_1_1 = Versiculo(
        1,
        1,
        "No princípio criou Deus os céus e a terra.",
        genesis_1,
        tema1
    )

    print(genesis_1_1)

    personagens = [
        PersonagemBiblico(1, "Abraão", "Pai da fé; chamado por Deus em Gênesis 12."),
        PersonagemBiblico(2, "Isaque", "Filho de Abraão e Sara; pai de Jacó e Esaú."),
        PersonagemBiblico(3, "Jacó", "Pai das doze tribos; teve o nome mudado para Israel."),
        PersonagemBiblico(4, "José", "Vendido pelos irmãos; tornou-se governador do Egito."),
        PersonagemBiblico(5, "Moisés", "Libertador do povo de Israel no Êxodo."),
    ]

    for personagem in personagens:
        print(personagem)

    favorito1 = Favoritos(1, datetime.now(), genesis_1_1)
    anotacao1 = Anotacoes(1, "Leitura inicial de Gênesis 1.", datetime.now(), genesis_1_1)
    print(favorito1)
    print(anotacao1)
    usuario1 = Usuario(1, "João", "hash_teste_123", [favorito1], [anotacao1])
    acesso1 = HistoricoAcesso(1, datetime.now(), usuario1, genesis_1_1)
    usuario1.registrar_acesso(acesso1)
    print(acesso1)
    print(usuario1)
    print(f"Favoritos de {usuario1.nome}: {[str(f) for f in usuario1.listar_favoritos()]}")
    print(f"Anotações de {usuario1.nome}: {[str(a) for a in usuario1.listar_anotacoes()]}")
    print(f"Histórico de {usuario1.nome}: {[str(h) for h in usuario1.listar_historico()]}")

    admin = Usuario.criar_admin()
    print(admin)

    db = Database()
    try:
        versao = db.consultar("SELECT VERSION()")
        print("MariaDB:", versao[0][0])

        print("Usuários cadastrados:")
        usuarios = db.consultar("SELECT * FROM Usuario")
        for usuario in usuarios:
            print(usuario)

        admin_db = db.consultar(
            "SELECT `ID` FROM `usuario` WHERE `Nome` = %s",
            (Usuario.ADMIN_NOME,),
        )
        if not admin_db:
            db.executar(
                "INSERT INTO Usuario (Nome, SenhaHash) VALUES (%s, %s)",
                (Usuario.ADMIN_NOME, Usuario.ADMIN_SENHA),
            )
            print("Usuário administrador inserido com sucesso.")
        else:
            print("Usuário administrador já cadastrado.")

        print("Usuários após verificação:")
        usuarios = db.consultar("SELECT * FROM Usuario")
        for usuario in usuarios:
            print(usuario)

    finally:
        db.fechar()

if __name__ == "__main__":
    main()
