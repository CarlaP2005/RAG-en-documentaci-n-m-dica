"""Comprueba que las preguntas de evaluación son coherentes con las fichas.

Cada pregunta con respuesta debe citar un texto que aparezca literalmente en la
sección indicada. Así nos aseguramos de evaluar el RAG con respuestas reales.

Uso: python src/comprobar_preguntas.py [preguntas_validacion.csv]
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def main():
    with (RAIZ / "data" / "secciones.jsonl").open(encoding="utf-8") as archivo:
        filas = [json.loads(linea) for linea in archivo]
    textos = {(f["nregistro"], f["seccion"]): f["texto"] for f in filas}

    nombre = sys.argv[1] if len(sys.argv) > 1 else "preguntas.csv"
    with (RAIZ / "evaluacion" / nombre).open(encoding="utf-8", newline="") as archivo:
        preguntas = list(csv.DictReader(archivo))

    errores = []
    for p in preguntas:
        if p["tipo"] == "sin_respuesta":
            if p["nregistro"] or p["evidencia"]:
                errores.append(f"{p['id']}: no debería citar ninguna ficha")
            continue
        texto = textos.get((p["nregistro"], p["seccion"]))
        if texto is None:
            errores.append(f"{p['id']}: no existe la sección {p['seccion']} de {p['nregistro']}")
        elif not p["evidencia"] or p["evidencia"] not in texto:
            errores.append(f"{p['id']}: la evidencia no aparece en la sección {p['seccion']}")

    for tipo, cantidad in Counter(p["tipo"] for p in preguntas).items():
        print(f"{tipo:15} {cantidad}")
    print(f"\n{len(preguntas)} preguntas, {len(errores)} errores")
    for error in errores:
        print(f"  {error}")


if __name__ == "__main__":
    main()
