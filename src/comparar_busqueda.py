"""Compara cinco buscadores con dos grupos de preguntas.

  desarrollo   evaluacion/preguntas.csv, las que hemos ido mirando al programar
  validación   evaluacion/preguntas_validacion.csv, escritas antes de medir y
               sobre medicamentos que no aparecen en las primeras

Si algo mejora solo en desarrollo, puede ser casualidad. Con unas 50 preguntas
por grupo el azar pesa, así que junto a cada acierto@5 se da su intervalo del 95 %.

Guarda la tabla en evaluacion/comparacion.csv.
"""

import csv
import random
import time
from pathlib import Path

from buscar import BuscadorBM25, cargar_fragmentos
from buscar_mejor import BuscadorHibrido, BuscadorReordenado, BuscadorSemantico
from evaluar_busqueda import PROFUNDIDAD, posicion_correcta, resumir

EVALUACION = Path(__file__).resolve().parent.parent / "evaluacion"
GRUPOS = {"desarrollo": "preguntas.csv", "validación": "preguntas_validacion.csv"}
COLUMNAS = ["grupo", "buscador", "preguntas", "acierto@1", "acierto@5", "intervalo@5",
            "acierto@10", "MRR", "segundos"]


def leer_preguntas(nombre):
    with (EVALUACION / nombre).open(encoding="utf-8", newline="") as archivo:
        return [p for p in csv.DictReader(archivo) if p["tipo"] != "sin_respuesta"]


def intervalo(posiciones, k=5, repeticiones=10_000):
    """Entre qué valores se movería el acierto@k con otras preguntas parecidas."""
    aciertos = [p is not None and p <= k for p in posiciones]
    azar = random.Random(42)
    n = len(aciertos)
    medias = sorted(sum(azar.choices(aciertos, k=n)) / n for _ in range(repeticiones))
    return medias[int(repeticiones * 0.025)], medias[int(repeticiones * 0.975)]


def main():
    fragmentos = cargar_fragmentos()
    palabras = BuscadorBM25(fragmentos)
    significado = BuscadorSemantico(fragmentos)
    hibrido = BuscadorHibrido(palabras, significado)
    buscadores = {
        "Palabras (BM25)": palabras,
        "Semántico": significado,
        "Híbrido": hibrido,
        "Palabras + reordenar": BuscadorReordenado(palabras),
        "Híbrido + reordenar": BuscadorReordenado(hibrido),
    }

    filas = []
    for grupo, archivo in GRUPOS.items():
        preguntas = leer_preguntas(archivo)
        print(f"\n{grupo} ({len(preguntas)} preguntas)")
        print(f"{'':20} {'@1':>5} {'@5':>5} {'IC 95 %':>10} {'@10':>5} {'MRR':>5} {'s/preg.':>8}")
        for nombre, buscador in buscadores.items():
            inicio = time.perf_counter()
            posiciones = [
                posicion_correcta(buscador.buscar(p["pregunta"], PROFUNDIDAD), p) for p in preguntas
            ]
            segundos = (time.perf_counter() - inicio) / len(preguntas)
            a1, a5, a10, mrr = resumir(posiciones)
            bajo, alto = intervalo(posiciones)
            rango = f"{bajo:.0%}-{alto:.0%}"
            print(f"{nombre:20} {a1:5.0%} {a5:5.0%} {rango:>10} {a10:5.0%} {mrr:5.2f} {segundos:8.2f}")
            valores = [grupo, nombre, len(preguntas), f"{a1:.3f}", f"{a5:.3f}", rango,
                       f"{a10:.3f}", f"{mrr:.3f}", f"{segundos:.2f}"]
            filas.append(dict(zip(COLUMNAS, valores, strict=True)))

    with (EVALUACION / "comparacion.csv").open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, COLUMNAS, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)


if __name__ == "__main__":
    main()
