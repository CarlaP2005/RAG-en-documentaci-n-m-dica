"""Tres mejoras sobre el buscador por palabras, todas gratuitas y en tu ordenador.

  Semántico    compara significados: encuentra "conducir" si preguntas por "coche"
  Híbrido      combina la lista por palabras con la lista por significado
  Reordenado   un segundo modelo relee los mejores resultados y los ordena

Este programa usa el que mejor resultado da por su sencillez: buscar por palabras y
reordenar (la comparación está en comparar_busqueda.py). La primera vez descarga su
modelo, de unos 140 MB. El semántico necesita otro de 120 MB y calcular los vectores
de todos los fragmentos, que puede tardar media hora; se guardan en data/.

Uso: python src/buscar_mejor.py "¿Puedo conducir si tomo pregabalina?"
"""

import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import onnxruntime
from huggingface_hub import hf_hub_download
from tokenizers import Padding, Tokenizer, Truncation

from buscar import CARPETA_DATOS, BuscadorBM25, cargar_fragmentos

# Modelo y versión exacta, para que los resultados se puedan repetir.
MODELO_VECTORES = (
    "ibm-granite/granite-embedding-97m-multilingual-r2",
    "d0638e6c9b1f30388df3fd3187951b547c422883",
)
MODELO_REORDENAR = (
    "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
    "1427fd652930e4ba29e8149678df786c240d8825",
)
MAXIMO_TOKENS = 512
CANDIDATOS = 50  # resultados de cada buscador que se combinan
RELEIDOS = 30  # resultados que relee el segundo modelo
K_RRF = 60  # valor habitual en la combinación de listas; no lo hemos ajustado


def texto_completo(f):
    """El fragmento con su medicamento, porque el texto no siempre lo nombra."""
    return f"{f['medicamento']} ({f['principio_activo']}). {f['titulo']}\n{f['texto']}"


class Modelo:
    """Un modelo de Hugging Face en formato ONNX, que no necesita tarjeta gráfica."""

    def __init__(self, nombre, version):
        def descargar(archivo):
            return hf_hub_download(nombre, archivo, revision=version)

        tokenizador = Tokenizer.from_file(descargar("tokenizer.json"))
        tokenizador.truncation = Truncation(max_length=MAXIMO_TOKENS)
        self.tokenizador = tokenizador.compile()
        # Se rellena hasta el texto más largo de cada grupo, no hasta el máximo.
        config = json.loads(Path(descargar("config.json")).read_text(encoding="utf-8"))
        self.relleno = Padding(pad_id=config["pad_token_id"])
        opciones = onnxruntime.SessionOptions()
        opciones.intra_op_num_threads = os.cpu_count() or 1
        self.sesion = onnxruntime.InferenceSession(
            descargar("onnx/model_quint8_avx2.onnx"), opciones, providers=["CPUExecutionProvider"]
        )
        self.entradas = {e.name for e in self.sesion.get_inputs()}

    def __call__(self, textos):
        lote = self.tokenizador.encode_batch(textos, padding=self.relleno)
        datos = {
            "input_ids": np.array([t.ids for t in lote], dtype=np.int64),
            "attention_mask": np.array([t.attention_mask for t in lote], dtype=np.int64),
            "token_type_ids": np.array([t.type_ids for t in lote], dtype=np.int64),
        }
        return self.sesion.run(None, {k: v for k, v in datos.items() if k in self.entradas})[0]


class BuscadorSemantico:
    def __init__(self, fragmentos):
        self.fragmentos = fragmentos
        self.modelo = Modelo(*MODELO_VECTORES)
        self.vectores = self._cargar_vectores()

    def _calcular(self, textos):
        vectores = self.modelo(textos)[:, 0]  # este modelo resume el texto en el primer token
        return vectores / np.linalg.norm(vectores, axis=1, keepdims=True)

    def _cargar_vectores(self):
        textos = [texto_completo(f) for f in self.fragmentos]
        # Si cambian los textos o el modelo, cambia la huella y se recalculan.
        huella = hashlib.sha256("\n".join([*MODELO_VECTORES, *textos]).encode()).hexdigest()[:12]
        ruta = CARPETA_DATOS / f"vectores-{huella}.npy"
        if ruta.exists():
            return np.load(ruta)

        orden = sorted(range(len(textos)), key=lambda i: len(textos[i]))
        vectores = np.zeros((len(textos), 384), dtype=np.float32)
        for inicio in range(0, len(orden), 16):
            grupo = orden[inicio : inicio + 16]
            vectores[grupo] = self._calcular([textos[i] for i in grupo])
            print(f"\rCalculando vectores: {inicio + len(grupo)} de {len(textos)}", end="", flush=True)
        print()
        np.save(ruta, vectores)
        return vectores

    def buscar(self, pregunta, cantidad=5):
        parecido = self.vectores @ self._calcular([pregunta])[0]
        mejores = np.argsort(-parecido)[:cantidad]
        return [(float(parecido[i]), self.fragmentos[i]) for i in mejores]


class BuscadorHibrido:
    """Suma 1 / (60 + posición) de cada lista: gana lo que sale alto en ambas."""

    def __init__(self, *buscadores):
        self.buscadores = buscadores

    def buscar(self, pregunta, cantidad=5):
        puntos, fragmentos = {}, {}
        for buscador in self.buscadores:
            for posicion, (_, f) in enumerate(buscador.buscar(pregunta, CANDIDATOS), start=1):
                puntos[f["id"]] = puntos.get(f["id"], 0) + 1 / (K_RRF + posicion)
                fragmentos[f["id"]] = f
        mejores = sorted(puntos, key=puntos.get, reverse=True)[:cantidad]
        return [(puntos[i], fragmentos[i]) for i in mejores]


class BuscadorReordenado:
    def __init__(self, buscador):
        self.buscador = buscador
        self.modelo = Modelo(*MODELO_REORDENAR)

    def buscar(self, pregunta, cantidad=5):
        fragmentos = [f for _, f in self.buscador.buscar(pregunta, RELEIDOS)]
        puntos = self.modelo([(pregunta, texto_completo(f)) for f in fragmentos])[:, 0]
        mejores = np.argsort(-puntos)[:cantidad]
        return [(float(puntos[i]), fragmentos[i]) for i in mejores]


def main():
    if len(sys.argv) < 2:
        sys.exit('Uso: python src/buscar_mejor.py "tu pregunta"')
    buscador = BuscadorReordenado(BuscadorBM25(cargar_fragmentos()))
    for _, f in buscador.buscar(" ".join(sys.argv[1:])):
        print(f"\n{f['medicamento']} · {f['seccion']} {f['titulo']}")
        print(f"  {' '.join(f['texto'].split())[:200]}…")
        print(f"  {f['url']}")


if __name__ == "__main__":
    main()
