class Livro:
    def __init__(self, id: int, nome: str, testamento: str, ordem: int):
        self.id = id
        self.nome = nome
        self.testamento = testamento
        self.ordem = ordem

    def __str__(self):
        return f"{self.nome} - {self.testamento} (Ordem: {self.ordem})"
