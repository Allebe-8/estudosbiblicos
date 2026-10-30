from datetime import datetime
import Versiculo

class Anotacoes:
    def __init__(self, id: int, texto: str, criadoEm: datetime, versiculo: Versiculo):
        self.id = id
        self.texto = texto
        self.criadoEm = criadoEm
        self.versiculo = versiculo

    def __str__(self):
        return f"{self.Versiculo} - {self.CriadoEm}"

    