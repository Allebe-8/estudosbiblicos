from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from Anotacoes import Anotacoes
    from Favoritos import Favoritos
    from HistoricoAcesso import HistoricoAcesso


class Usuario:
    """Usuario do sistema, dono dos favoritos, anotacoes e historico.

    O nome tem no maximo 6 caracteres (``TAMANHO_MAX_NOME``). O usuario
    administrador usa o nome ``allebe`` com a senha ``123456``.
    """

    TAMANHO_MAX_NOME = 6
    ADMIN_NOME = "allebe"
    ADMIN_SENHA = "123456"

    def __init__(
        self,
        id: int,
        nome: str,
        senha: str,
        favoritos: list[Favoritos] | None = None,
        anotacoes: list[Anotacoes] | None = None,
        historico: list[HistoricoAcesso] | None = None,
    ):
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
        self.favoritos = list(favoritos) if favoritos else []
        self.anotacoes = list(anotacoes) if anotacoes else []
        self.historico = list(historico) if historico else []

    @property
    def e_admin(self) -> bool:
        return self.nome == self.ADMIN_NOME

    @classmethod
    def criar_admin(cls, id: int = 1) -> Usuario:
        return cls(id, cls.ADMIN_NOME, cls.ADMIN_SENHA)

    def verificar_senha(self, senha: str) -> bool:
        return self.senha == senha

    def adicionar_favorito(self, favorito: Favoritos) -> None:
        self.favoritos.append(favorito)

    def adicionar_anotacao(self, anotacao: Anotacoes) -> None:
        self.anotacoes.append(anotacao)

    def registrar_acesso(self, acesso: HistoricoAcesso) -> None:
        self.historico.append(acesso)

    def listar_favoritos(self) -> list[Favoritos]:
        return list(self.favoritos)

    def listar_anotacoes(self) -> list[Anotacoes]:
        return list(self.anotacoes)

    def listar_historico(self) -> list[HistoricoAcesso]:
        return list(self.historico)

    def __str__(self):
        perfil = f"{self.nome} (admin)" if self.e_admin else self.nome
        return (
            f"{perfil} - Favoritos: {len(self.favoritos)}"
            f" | Anotações: {len(self.anotacoes)}"
            f" | Acessos: {len(self.historico)}"
        )
