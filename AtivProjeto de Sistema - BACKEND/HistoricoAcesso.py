from datetime import datetime
from Usuario import Usuario
from Versiculo import Versiculo

class HistoricoAcesso:
    def __init__(self, id: int, dataAcesso: datetime, usuario: Usuario, versiculo: Versiculo):
        self.id = id
        self.dataAcesso = dataAcesso
        self.usuario = usuario
        self.versiculo = versiculo

    def __str__(self):
        return f"{self.usuario.nome} - {self.versiculo} - {self.dataAcesso}"
