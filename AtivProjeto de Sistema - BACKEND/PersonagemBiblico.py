class PersonagemBiblico:
    def __init__(self, id: int, nome: str, descricao: str):
        self.id = id
        self.nome = nome
        self.descricao = descricao

    def __str__(self):
        return f"{self.nome} - {self.descricao}"
