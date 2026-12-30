"""Buscador por palabras (BM25) sobre los fragmentos de las fichas técnicas.

BM25 puntúa más un fragmento cuantas más palabras de la pregunta contiene, y da
más peso a las palabras raras ("amlodipino") que a las habituales ("dosis").

Uso: python src/buscar.py "¿Cuál es la dosis máxima de amlodipino?"
"""

import json
import math
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

CARPETA_DATOS = Path(__file__).resolve().parent.parent / "data"


def separar_palabras(texto):
    """Minúsculas y sin tildes, para que "Posología" y "posologia" coincidan."""
    sin_tildes = unicodedata.normalize("NFD", texto.lower())
    sin_tildes = "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn")
    return re.findall(r"\w+", sin_tildes)


def cargar_fragmentos():
    with (CARPETA_DATOS / "fragmentos.jsonl").open(encoding="utf-8") as archivo:
        return [json.loads(linea) for linea in archivo]


class BuscadorBM25:
    def __init__(self, fragmentos, k1=1.5, b=0.75):
        self.fragmentos = fragmentos
        self.k1, self.b = k1, b
        self.indice = defaultdict(list)  # palabra -> [(fragmento, veces que aparece)]
        self.longitudes = []
        for i, f in enumerate(fragmentos):
            # El fragmento no siempre nombra el medicamento, así que lo añadimos.
            palabras = separar_palabras(
                f"{f['medicamento']} {f['principio_activo']} {f['titulo']} {f['texto']}"
            )
            self.longitudes.append(len(palabras))
            for palabra, veces in Counter(palabras).items():
                self.indice[palabra].append((i, veces))
        self.longitud_media = sum(self.longitudes) / len(self.longitudes)

    def buscar(self, pregunta, cantidad=5):
        """Devuelve los mejores fragmentos como pares (puntuación, fragmento)."""
        puntos = defaultdict(float)
        for palabra in set(separar_palabras(pregunta)):
            apariciones = self.indice.get(palabra, [])
            n = len(apariciones)
            rareza = math.log(1 + (len(self.fragmentos) - n + 0.5) / (n + 0.5))
            for i, veces in apariciones:
                relativa = self.longitudes[i] / self.longitud_media
                freno = self.k1 * (1 - self.b + self.b * relativa)
                puntos[i] += rareza * veces * (self.k1 + 1) / (veces + freno)
        mejores = sorted(puntos, key=puntos.get, reverse=True)[:cantidad]
        return [(puntos[i], self.fragmentos[i]) for i in mejores]


def main():
    if len(sys.argv) < 2:
        sys.exit('Uso: python src/buscar.py "tu pregunta"')
    buscador = BuscadorBM25(cargar_fragmentos())
    for puntos, f in buscador.buscar(" ".join(sys.argv[1:])):
        print(f"\n[{puntos:.1f}] {f['medicamento']} · {f['seccion']} {f['titulo']}")
        print(f"  {' '.join(f['texto'].split())[:200]}…")
        print(f"  {f['url']}")


if __name__ == "__main__":
    main()
