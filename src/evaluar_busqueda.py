"""Mide si el buscador encuentra el fragmento que contiene cada respuesta.

  acierto@k  en qué parte de las preguntas está entre los k primeros resultados
  MRR        media de 1/posición: 1 si siempre sale el primero, 0,5 si sale segundo

Las preguntas sin respuesta no se evalúan aquí: no hay nada que encontrar.
"""

import csv
from collections import defaultdict
from pathlib import Path

from buscar import BuscadorBM25, cargar_fragmentos

RAIZ = Path(__file__).resolve().parent.parent
PROFUNDIDAD = 10


def posicion_correcta(resultados, pregunta):
    """Posición (desde 1) del primer fragmento con la evidencia, o None."""
    for posicion, (_, f) in enumerate(resultados, start=1):
        misma_ficha = f["nregistro"] == pregunta["nregistro"]
        if misma_ficha and pregunta["evidencia"] in f["texto"]:
            return posicion
    return None


def resumir(posiciones):
    total = len(posiciones)
    aciertos = [sum(p is not None and p <= k for p in posiciones) / total for k in (1, 5, 10)]
    mrr = sum(1 / p for p in posiciones if p) / total
    return aciertos + [mrr]


def main():
    with (RAIZ / "evaluacion" / "preguntas.csv").open(encoding="utf-8", newline="") as archivo:
        preguntas = [p for p in csv.DictReader(archivo) if p["tipo"] != "sin_respuesta"]
    buscador = BuscadorBM25(cargar_fragmentos())

    por_tipo, fallos = defaultdict(list), []
    for p in preguntas:
        posicion = posicion_correcta(buscador.buscar(p["pregunta"], PROFUNDIDAD), p)
        por_tipo[p["tipo"]].append(posicion)
        if posicion is None or posicion > 5:
            fallos.append((p, posicion))

    print(f"{'tipo':15} {'n':>3} {'@1':>5} {'@5':>5} {'@10':>5} {'MRR':>5}")
    grupos = list(por_tipo.items()) + [("TOTAL", sum(por_tipo.values(), []))]
    for tipo, posiciones in grupos:
        a1, a5, a10, mrr = resumir(posiciones)
        print(f"{tipo:15} {len(posiciones):3} {a1:5.0%} {a5:5.0%} {a10:5.0%} {mrr:5.2f}")

    print("\nFuera de los 5 primeros:")
    for p, posicion in fallos:
        print(f"  {p['id']} ({posicion or f'más de {PROFUNDIDAD}'}) {p['pregunta']}")


if __name__ == "__main__":
    main()
