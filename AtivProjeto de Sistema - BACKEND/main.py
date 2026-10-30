from Livro import Livro
from Tema import Tema
from Capitulo import Capitulo
from Versiculo import Versiculo
from Favoritos import Favoritos
from Anotacoes import Anotacoes
from Usuario import Usuario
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
        genesis,
        [tema1]
    )

    print(genesis_1_1)

    db = Database()
    try:
        versao = db.consultar("SELECT VERSION()")
        print("MariaDB:", versao[0][0])

        print("Usuários cadastrados:")
        usuarios = db.consultar("SELECT * FROM Usuario")
        for usuario in usuarios:
            print(usuario)

        db.executar(
            "INSERT INTO Usuario (Nome, SenhaHash) VALUES (%s, %s)",
            ("João", "hash_teste_123")
        )
        print("Usuário inserido com sucesso.")

        print("Usuários após insert:")
        usuarios = db.consultar("SELECT * FROM Usuario")
        for usuario in usuarios:
            print(usuario)

    finally:
        db.fechar()

if __name__ == "__main__":
    main()


  