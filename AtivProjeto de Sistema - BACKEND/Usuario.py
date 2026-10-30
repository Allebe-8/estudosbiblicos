import Favoritos
import Anotacoes

class Usuario:
    def __init__(self, id: int, nome: str, senha: str, favoritos: Favoritos, anotacoes: Anotacoes):
        self.id = id
        self.nome = nome
        self.senha = senha
        self.favoritos = favoritos
        self.anotacoes = anotacoes