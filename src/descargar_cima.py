"""Descarga una muestra de fichas técnicas desde la API REST de CIMA (AEMPS).

Guarda en la carpeta de salida:
  catalogo.json         todos los medicamentos comercializados
  muestra.json          los medicamentos elegidos
  fichas/<nregistro>.json   la ficha técnica de cada uno, dividida en secciones

Si se interrumpe, al volver a ejecutarlo continúa donde se quedó.
"""

import argparse
import json
import random
import time
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

API = "https://cima.aemps.es/cima/rest"
FICHA_TECNICA = 1  # tipo de documento en la API (2 sería el prospecto)
CARPETA_DATOS = Path(__file__).resolve().parent.parent / "data"


def crear_sesion():
    """Sesión HTTP que reintenta los fallos temporales del servidor."""
    reintentos = Retry(total=4, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
    sesion = requests.Session()
    sesion.mount("https://", HTTPAdapter(max_retries=reintentos))
    sesion.headers["Accept"] = "application/json"
    return sesion


def pedir_json(sesion, ruta, pausa, **parametros):
    respuesta = sesion.get(f"{API}/{ruta}", params=parametros, timeout=60)
    respuesta.raise_for_status()
    time.sleep(pausa)  # para no saturar un servicio público
    return respuesta.json()


def guardar_json(ruta, datos):
    """Escribe en un temporal y renombra, para no dejar archivos a medias."""
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    temporal.replace(ruta)


def leer_json(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def descargar_catalogo(sesion, pausa):
    medicamentos, pagina = [], 1
    while True:
        datos = pedir_json(sesion, "medicamentos", pausa, comerc=1, pagina=pagina)
        if not datos["resultados"]:
            break
        medicamentos += datos["resultados"]
        print(f"\rCatálogo: {len(medicamentos)} de {datos['totalFilas']}", end="", flush=True)
        if len(medicamentos) >= datos["totalFilas"]:
            break
        pagina += 1
    print()
    return medicamentos


def tiene_ficha_por_secciones(medicamento):
    return any(d["tipo"] == FICHA_TECNICA and d.get("secc") for d in medicamento.get("docs", []))


def elegir_muestra(catalogo, cantidad, semilla):
    """Elige al azar un medicamento por principio activo.

    Los genéricos de un mismo principio activo tienen fichas muy parecidas,
    así que una muestra sin este filtro estaría llena de repeticiones.
    """
    por_principio = {}
    for medicamento in catalogo:
        principio = (medicamento.get("vtm") or {}).get("nombre")
        if principio and tiene_ficha_por_secciones(medicamento):
            por_principio.setdefault(principio, []).append(medicamento)

    azar = random.Random(semilla)
    principios = azar.sample(sorted(por_principio), min(cantidad, len(por_principio)))
    return [
        azar.choice(sorted(por_principio[p], key=lambda m: m["nregistro"])) for p in principios
    ]


def main():
    parser = argparse.ArgumentParser(description="Descarga una muestra de fichas técnicas de CIMA.")
    parser.add_argument("--cantidad", type=int, default=200, help="medicamentos de la muestra")
    parser.add_argument("--semilla", type=int, default=42, help="para repetir la misma muestra")
    parser.add_argument("--pausa", type=float, default=0.3, help="segundos entre peticiones")
    parser.add_argument("--salida", type=Path, default=CARPETA_DATOS)
    parser.add_argument("--actualizar", action="store_true", help="vuelve a descargar todo")
    args = parser.parse_args()

    carpeta_fichas = args.salida / "fichas"
    carpeta_fichas.mkdir(parents=True, exist_ok=True)
    sesion = crear_sesion()

    ruta_catalogo = args.salida / "catalogo.json"
    if args.actualizar or not ruta_catalogo.exists():
        guardar_json(ruta_catalogo, descargar_catalogo(sesion, args.pausa))
    catalogo = leer_json(ruta_catalogo)

    muestra = elegir_muestra(catalogo, args.cantidad, args.semilla)
    guardar_json(args.salida / "muestra.json", muestra)

    fallos = []
    for i, medicamento in enumerate(muestra, start=1):
        nregistro = medicamento["nregistro"]
        ruta = carpeta_fichas / f"{nregistro}.json"
        if args.actualizar or not ruta.exists(): 
            try:
                secciones = pedir_json(
                    sesion,
                    f"docSegmentado/contenido/{FICHA_TECNICA}",
                    args.pausa,
                    nregistro=nregistro,
                )
                if not secciones:
                    raise ValueError("ficha vacía")
                guardar_json(ruta, secciones)
            except (requests.RequestException, ValueError) as error:
                fallos.append((nregistro, error))
        print(f"\rFichas: {i} de {len(muestra)}", end="", flush=True)

    print(f"\nListo: {len(muestra) - len(fallos)} fichas en {carpeta_fichas}")
    for nregistro, error in fallos:
        print(f"  Falló {nregistro}: {error}")


if __name__ == "__main__":
    main()
