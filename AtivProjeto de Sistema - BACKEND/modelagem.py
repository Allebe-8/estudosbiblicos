from __future__ import annotations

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
    TAMANHO_MAX_NOME = 6
    ADMIN_NOME = "allebe"
    ADMIN_SENHA = "123456"

    def __init__(self, id: int, nome: str, senha: str, Favoritos: list[Favoritos] | None = None, Anotacoes: list[Anotacoes] | None = None, Historico: list | None = None):
        if not isinstance(nome, str) or not nome.strip():
            raise ValueError("Nome do usuário é obrigatório.")
        nome = nome.strip()
        if len(nome) > self.TAMANHO_MAX_NOME:
            raise ValueError(
                f"Nome do usuário deve ter até {self.TAMANHO_MAX_NOME} caracteres."
            )
        if not isinstance(senha, str) or not senha:
            raise ValueError("Senha do usuário é obrigatória.")
        self.id = id
        self.nome = nome
        self.senha = senha
        self.Favoritos = list(Favoritos) if Favoritos else []
        self.Anotacoes = list(Anotacoes) if Anotacoes else []
        self.Historico = list(Historico) if Historico else []

    @property
    def e_admin(self) -> bool:
        return self.nome == self.ADMIN_NOME

    @classmethod
    def criar_admin(cls, id: int = 1):
        return cls(id, cls.ADMIN_NOME, cls.ADMIN_SENHA)

    def __str__(self):
        perfil = f"{self.nome} (admin)" if self.e_admin else self.nome
        return (
            f"{perfil} - Favoritos: {len(self.Favoritos)}"
            f" | Anotações: {len(self.Anotacoes)}"
            f" | Acessos: {len(self.Historico)}"
        )
    


