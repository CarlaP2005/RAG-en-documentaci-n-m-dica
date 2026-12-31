"""Pasa las preguntas de evaluación por el RAG completo y guarda las respuestas.

Mide de forma automática dos cosas:
  cita correcta   en las preguntas con respuesta, si cita el fragmento con la evidencia
  se abstiene     en las preguntas sin respuesta, si reconoce que no lo sabe

Que la respuesta sea correcta hay que juzgarlo leyéndola: para eso está la
columna "correcta" (si/no) de evaluacion/respuestas-*.csv. Si se agota el límite
gratuito, al volver a ejecutarlo continúa donde se quedó.

Las 50 preguntas las contesta un solo modelo, sin respaldo: si se mezclaran dos,
no se sabría de cuál son los resultados.

Uso: python src/evaluar_respuestas.py [groq | gemini]
"""

import csv
import sys
import time
from pathlib import Path

from responder import MODELOS, buscar_fragmentos, crear_buscador, redactar

RAIZ = Path(__file__).resolve().parent.parent
COLUMNAS = ["id", "tipo", "modelo", "pregunta", "esperada", "respuesta", "hay_respuesta",
            "cita_correcta", "citas", "correcta"]
# Segundos entre preguntas. Groq da 8.000 tokens por minuto y cada una gasta unos 2.000.
PAUSA = {"groq": 18, "gemini": 6}
INTENTOS = 4  # por pregunta, si Gemini falla de forma temporal
ESPERA_MAXIMA = 120  # si pide esperar más segundos, es mejor parar y seguir otro día


def leer_csv(ruta):
    with ruta.open(encoding="utf-8", newline="") as archivo:
        return list(csv.DictReader(archivo))


def guardar(filas, salida):
    with salida.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, COLUMNAS, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)


def evaluar(pregunta, resultado):
    acierta = any(
        f["nregistro"] == pregunta["nregistro"] and pregunta["evidencia"] in f["texto"]
        for f in resultado["citas"]
    )
    con_respuesta = pregunta["tipo"] != "sin_respuesta"
    return {
        "id": pregunta["id"],
        "tipo": pregunta["tipo"],
        "modelo": resultado["modelo"],
        "pregunta": pregunta["pregunta"],
        "esperada": pregunta["respuesta"],
        "respuesta": resultado["respuesta"],
        "hay_respuesta": "si" if resultado["hay_respuesta"] else "no",
        "cita_correcta": ("si" if acierta else "no") if con_respuesta else "",
        "citas": " ".join(f["id"] for f in resultado["citas"]),
        "correcta": "",
    }


def redactar_con_reintentos(pregunta, fragmentos, proveedor):
    """Reintenta los fallos temporales avisando en pantalla de cada espera."""
    for intento in range(1, INTENTOS + 1):
        try:
            return redactar(pregunta, fragmentos, proveedor)
        except Exception as error:
            codigo = getattr(error, "status_code", None)
            if codigo not in (429, 500, 502, 503, 504) or intento == INTENTOS:
                raise
            pedida = error.response.headers.get("retry-after", "")
            try:
                espera = float(pedida)
            except ValueError:
                espera = 15 * 2 ** (intento - 1)
            if espera > ESPERA_MAXIMA:
                raise
            print(f"\nError {codigo}. Reintento en {espera:.0f} s...", flush=True)
            time.sleep(espera)


def mostrar(nombre, filas, columna, valor):
    if filas:
        aciertos = sum(f[columna] == valor for f in filas)
        print(f"{nombre:28} {aciertos}/{len(filas)} ({aciertos / len(filas):.0%})")


def main():
    proveedor = sys.argv[1] if len(sys.argv) > 1 else "groq"
    if proveedor not in MODELOS:
        sys.exit("Uso: python src/evaluar_respuestas.py [groq | gemini]")
    salida = RAIZ / "evaluacion" / f"respuestas-{proveedor}-reordenado.csv"
    filas = leer_csv(salida) if salida.exists() else []
    hechas = {f["id"] for f in filas}
    pendientes = [p for p in leer_csv(RAIZ / "evaluacion" / "preguntas.csv") if p["id"] not in hechas]

    if pendientes:
        minutos = len(pendientes) * PAUSA[proveedor] / 60
        print(f"{len(pendientes)} preguntas con {MODELOS[proveedor]}: unos {minutos:.0f} minutos")
        buscador = crear_buscador()
    for i, pregunta in enumerate(pendientes, start=1):
        try:
            fragmentos = buscar_fragmentos(buscador, pregunta["pregunta"])
            resultado = redactar_con_reintentos(pregunta["pregunta"], fragmentos, proveedor)
            filas.append(evaluar(pregunta, resultado))
        except Exception as error:  # sin conexión, límite agotado, respuesta mal formada...
            print(f"\nParado en {pregunta['id']}: {error}")
            print("Lo hecho está guardado. Vuelve a ejecutarlo más tarde para continuar.")
            break
        guardar(filas, salida)
        print(f"\r{i} de {len(pendientes)}", end="", flush=True)
        if i < len(pendientes):
            time.sleep(PAUSA[proveedor])

    print("\n")
    con_respuesta = [f for f in filas if f["tipo"] != "sin_respuesta"]
    mostrar("Cita la fuente correcta", con_respuesta, "cita_correcta", "si")
    mostrar("Dice que no sin motivo", con_respuesta, "hay_respuesta", "no")
    mostrar("Se abstiene cuando debe", [f for f in filas if f["tipo"] == "sin_respuesta"],
            "hay_respuesta", "no")
    mostrar("Correctas (revisadas a mano)", [f for f in filas if f["correcta"]], "correcta", "si")


if __name__ == "__main__":
    main()
