"""Divide las secciones en fragmentos del tamaño adecuado para buscar.

Lee data/secciones.jsonl y escribe data/fragmentos.jsonl. Una sección corta es
un solo fragmento. Una larga se corta entre líneas, nunca a mitad de una frase,
y si el corte cae en una tabla se repite su cabecera.
"""

import json
from pathlib import Path

CARPETA_DATOS = Path(__file__).resolve().parent.parent / "data"
MAX_PALABRAS = 250


def es_fila(linea):
    return " | " in linea


def dividir(texto, maximo=MAX_PALABRAS):
    fragmentos, actual, palabras = [], [], 0
    cabecera = None  # primera fila de la tabla en la que estamos
    for linea in texto.split("\n"):
        if not es_fila(linea):
            cabecera = None
        elif cabecera is None:
            cabecera = linea

        cantidad = len(linea.split())
        if actual and palabras + cantidad > maximo:
            fragmentos.append("\n".join(actual))
            actual, palabras = [], 0
            if cabecera and cabecera != linea:
                actual, palabras = [cabecera], len(cabecera.split())
        actual.append(linea)
        palabras += cantidad
    fragmentos.append("\n".join(actual))
    return fragmentos


def main():
    salida = CARPETA_DATOS / "fragmentos.jsonl"
    total = 0
    with (
        (CARPETA_DATOS / "secciones.jsonl").open(encoding="utf-8") as entrada,
        salida.open("w", encoding="utf-8") as archivo,
    ):
        for linea in entrada:
            seccion = json.loads(linea)
            for i, texto in enumerate(dividir(seccion["texto"])):
                fragmento = seccion | {
                    "id": f"{seccion['nregistro']}-{seccion['seccion']}-{i}",
                    "texto": texto,
                }
                archivo.write(json.dumps(fragmento, ensure_ascii=False) + "\n")
                total += 1
    print(f"Listo: {total} fragmentos en {salida}")


if __name__ == "__main__":
    main()
