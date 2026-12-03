from Livro import Livro

class Capitulo:
    def __init__(self, id: int, numero: int, livro: Livro):
        self.id = id
        self.numero = numero
        self.livro = livro

    def __str__(self):
        return f"{self.livro} - {self.numero}"