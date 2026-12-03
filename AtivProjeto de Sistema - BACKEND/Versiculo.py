from Capitulo import Capitulo
from Tema import Tema

class Versiculo:
    def __init__(self, id: int, numero: int, texto: str, capitulo: Capitulo, tema: Tema):
        self.id = id
        self.numero = numero
        self.texto = texto
        self.capitulo = capitulo
        self.tema = tema

    def __str__(self):
        return f"{self.capitulo} - Versículo {self.numero}: {self.texto}"