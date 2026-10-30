from datetime import datetime

class Livro:
    def __init__(self, id: int, nome: str, testamento: str, ordem: int):
        self.id = id
        self.nome = nome
        self.testamento = testamento
        self.ordem = ordem

    def __str__(self):
        return f"{self.nome} - {self.testamento} (Ordem: {self.ordem})"


class Tema:
    def __init__(self, id: int, nome: str):
        self.id = id
        self.nome = nome
       

    def __str__(self):
        return f"{self.nome}"


class Capitulo:
    def __init__(self, id: int, numero: int, Livro: Livro):
        self.id = id
        self.numero = numero
        self.Livro = Livro

    def __str__(self):
        return f"{self.Livro} - {self.numero}"
    

class Versiculo:
    def __init__(self, id: int, numero: int, texto: str, Capitulo: Capitulo, Tema: list[Tema]):
        self.id = id
        self.numero = numero
        self.texto = texto
        self.Capitulo = Capitulo
        self.Tema = Tema

    def __str__(self):
        return f"{self.Capitulo} - Versículo {self.numero}: {self.texto}"


#Seguir a mesma estrutura para outras classes, observndo de quem ela esta dependende

class Favoritos:
    def __init__(self, id: int, CriadoEm: datetime, Versiculo: Versiculo):
        self.id = id
        self.CriadoEm = CriadoEm
        self.Versiculo = Versiculo

    def __str__(self):
        return f"{self.Versiculo} - {self.CriadoEm}"
    

class Anotacoes:
    def __init__(self, id: int, texto: str, CriadoEm: datetime, Versiculo: Versiculo):
        self.id = id
        self.texto = texto
        self.CriadoEm = CriadoEm
        self.Versiculo = Versiculo

    def __str__(self):
        return f"{self.Versiculo} - {self.CriadoEm}"
    

class Usuario:
    def __init__(self, id: int, nome: str, senha: str, Favoritos: list[Favoritos], Anotacoes: list[Anotacoes]):
        self.id = id
        self.nome = nome
        self.senha = senha
        self.Favoritos = Favoritos
        self.Anotacoes = Anotacoes
    


