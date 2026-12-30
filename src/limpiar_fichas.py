"""Convierte las fichas técnicas de HTML a texto limpio, una fila por sección.

Lee data/muestra.json y data/fichas/, y escribe data/secciones.jsonl.
Cada línea incluye el enlace a la sección original, para poder citarla.
"""

import json
import re
from pathlib import Path

from bs4 import BeautifulSoup

CARPETA_DATOS = Path(__file__).resolve().parent.parent / "data"
URL_SECCION = "https://cima.aemps.es/cima/dochtml/ft/{nregistro}/{seccion}/FichaTecnica.html"
BLOQUES = ["p", "div", "li", "ul", "ol", "table", "h1", "h2", "h3", "h4", "h5", "h6"]


def tabla_a_texto(tabla):
    """Una línea por fila, con las celdas separadas por ' | '.

    Se conserva la posición de cada celda: las vacías se marcan con '-' y las
    que ocupan varias filas o columnas se repiten. En las tablas de reacciones
    adversas la columna indica la frecuencia, así que perderla cambia el sentido.
    """
    lineas = []
    pendientes = {}  # columna -> (filas que faltan, texto)
    for fila in tabla.find_all("tr"):
        celdas = iter(fila.find_all(["td", "th"]))
        valores = []
        while True:
            columna = len(valores)
            if columna in pendientes:
                faltan, texto = pendientes.pop(columna)
                if faltan > 1:
                    pendientes[columna] = (faltan - 1, texto)
                valores.append(texto)
                continue
            celda = next(celdas, None)
            if celda is None:
                break
            texto = " ".join(celda.get_text().split()) or "-"
            filas = int(celda.get("rowspan") or 1)
            for _ in range(int(celda.get("colspan") or 1)):
                if filas > 1:
                    pendientes[len(valores)] = (filas - 1, texto)
                valores.append(texto)
        if set(valores) <= {"-"}:
            continue
        # Un título que ocupa toda la fila se escribe una sola vez.
        lineas.append(valores[0] if len(set(valores)) == 1 else " | ".join(valores))
    return "\n".join(lineas)


def html_a_texto(contenido):
    if not contenido:
        return ""
    # Los saltos de línea del código HTML no significan nada: solo separan etiquetas.
    sopa = BeautifulSoup(re.sub(r"\s+", " ", contenido), "html.parser")
    for imagen in sopa.find_all("img"):
        imagen.decompose()
    # Sin esta marca, 10 elevado a 9 se leería como "109".
    for superindice in sopa.find_all(style=re.compile(r"vertical-align:\s*super")):
        if superindice.get_text(strip=True):
            superindice.insert(0, "^")
    for elemento in sopa.find_all("li"):
        elemento.insert(0, "- ")
    for salto in sopa.find_all("br"):
        salto.replace_with("\n")
    for bloque in sopa.find_all(BLOQUES):
        bloque.insert_before("\n")
        bloque.insert_after("\n")
    # De dentro hacia fuera, por si hay tablas dentro de tablas.
    for tabla in reversed(sopa.find_all("table")):
        tabla.replace_with("\n" + tabla_a_texto(tabla) + "\n")

    lineas = (" ".join(linea.split()) for linea in sopa.get_text().split("\n"))
    texto = "\n".join(linea for linea in lineas if linea)
    return re.sub(r"^-\n(?=\S)", "- ", texto, flags=re.MULTILINE)


def limpiar_ficha(medicamento, secciones):
    """Devuelve las secciones con texto. Las vacías solo son títulos de apartado."""
    filas = []
    for seccion in secciones:
        texto = html_a_texto(seccion.get("contenido"))
        if texto:
            filas.append(
                {
                    "nregistro": medicamento["nregistro"],
                    "medicamento": medicamento["nombre"],
                    "principio_activo": medicamento["vtm"]["nombre"],
                    "seccion": seccion["seccion"],
                    "titulo": seccion["titulo"],
                    "texto": texto,
                    "url": URL_SECCION.format(
                        nregistro=medicamento["nregistro"], seccion=seccion["seccion"]
                    ),
                }
            )
    return filas


def main():
    muestra = json.loads((CARPETA_DATOS / "muestra.json").read_text(encoding="utf-8"))
    salida = CARPETA_DATOS / "secciones.jsonl"
    total = 0
    with salida.open("w", encoding="utf-8") as archivo:
        for medicamento in muestra:
            ruta = CARPETA_DATOS / "fichas" / f"{medicamento['nregistro']}.json"
            if not ruta.exists():
                print(f"Falta la ficha {medicamento['nregistro']}, la salto")
                continue
            secciones = json.loads(ruta.read_text(encoding="utf-8"))
            for fila in limpiar_ficha(medicamento, secciones):
                archivo.write(json.dumps(fila, ensure_ascii=False) + "\n")
                total += 1
    print(f"Listo: {total} secciones con texto en {salida}")


if __name__ == "__main__":
    main()
