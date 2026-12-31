"""Responde preguntas usando solo las fichas técnicas, y cita la fuente.

Pregunta primero a Gemini y, si falla, hace la misma consulta a Groq. Necesita las
claves en el archivo .env (nunca lo subas a GitHub):
    GEMINI_API_KEY=tu_clave
    GROQ_API_KEY=tu_clave

Uso: python src/responder.py "¿Cuál es la dosis máxima de amlodipino?"
"""

import json
import os
import sys
from functools import cache
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from groq import Groq

from buscar import BuscadorBM25, cargar_fragmentos
from buscar_mejor import BuscadorReordenado

RAIZ = Path(__file__).resolve().parent.parent
# Por orden: si el primero falla, se prueba con el siguiente.
MODELOS = {"gemini": "gemini-3.8-flash", "groq": "openai/gpt-oss-120b"}
ESPERA = 30  # segundos como máximo por cada petición
FRAGMENTOS = 5  # al reordenar, con 5 se acierta casi lo mismo que con 10 y se gasta la mitad

INSTRUCCIONES = """\
Respondes preguntas sobre medicamentos usando únicamente las fuentes numeradas
que recibes, que son fragmentos de fichas técnicas oficiales.

- No uses lo que sepas por tu cuenta, aunque estés seguro.
- Comprueba que la fuente trata del medicamento por el que se pregunta.
- En las tablas, la columna y su cabecera forman parte del dato.
- Si las fuentes no contestan la pregunta, pon hay_respuesta en false, deja
  fuentes vacío y di en respuesta que no aparece en las fichas disponibles.
- Si contestan, responde en español, claro y breve, y pon en fuentes solo los
  números de las que respaldan la respuesta.
"""

ESQUEMA = {
    "type": "object",
    "properties": {
        "hay_respuesta": {"type": "boolean"},
        "respuesta": {"type": "string"},
        "fuentes": {"type": "array", "items": {"type": "integer"}},
    },
    "required": ["hay_respuesta", "respuesta", "fuentes"],
    "additionalProperties": False,
}


@cache  # se crea una vez y se reutiliza
def crear_cliente(proveedor):
    load_dotenv(RAIZ / ".env")
    variable = f"{proveedor.upper()}_API_KEY"
    if not os.getenv(variable):
        raise RuntimeError(f"falta la clave: añade {variable}=tu_clave al archivo .env")
    # Sin reintentos automáticos: se hacen en silencio y el programa parece colgado.
    if proveedor == "groq":
        return Groq(timeout=ESPERA, max_retries=0)
    return genai.Client(http_options={"timeout": ESPERA * 1000, "retry_options": {"attempts": 1}})


def crear_buscador():
    """El que mejor ha salido en comparar_busqueda.py."""
    return BuscadorReordenado(BuscadorBM25(cargar_fragmentos()))


def buscar_fragmentos(buscador, pregunta):
    return [f for _, f in buscador.buscar(pregunta, FRAGMENTOS)]


def escribir_mensaje(pregunta, fragmentos):
    fuentes = [
        f"[{i}] {f['medicamento']}, sección {f['seccion']} {f['titulo']}\n{f['texto']}"
        for i, f in enumerate(fragmentos, start=1)
    ]
    return "FUENTES\n\n" + "\n\n".join(fuentes) + f"\n\nPREGUNTA\n{pregunta}"


def preguntar_groq(mensaje):
    respuesta = crear_cliente("groq").chat.completions.create(
        model=MODELOS["groq"],
        messages=[
            {"role": "system", "content": INSTRUCCIONES},
            {"role": "user", "content": mensaje},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": "respuesta", "strict": True, "schema": ESQUEMA},
        },
        reasoning_effort="low",
        temperature=0,
        max_completion_tokens=2000,
    )
    return respuesta.choices[0].message.content


def preguntar_gemini(mensaje):
    interaccion = crear_cliente("gemini").interactions.create(
        model=MODELOS["gemini"],
        system_instruction=INSTRUCCIONES,
        input=mensaje,
        response_format={"type": "text", "mime_type": "application/json", "schema": ESQUEMA},
        generation_config={"thinking_level": "low"},
        store=False,
    )
    return interaccion.output_text


def redactar(pregunta, fragmentos, proveedor):
    """Devuelve la respuesta, los fragmentos que cita y el modelo que la ha escrito."""
    preguntar = preguntar_groq if proveedor == "groq" else preguntar_gemini
    datos = json.loads(preguntar(escribir_mensaje(pregunta, fragmentos)))
    # El modelo podría citar un número que no existe: esas citas se descartan.
    citas = [fragmentos[n - 1] for n in datos["fuentes"] if 1 <= n <= len(fragmentos)]
    return {
        "hay_respuesta": datos["hay_respuesta"],
        "respuesta": datos["respuesta"],
        "citas": citas if datos["hay_respuesta"] else [],
        "modelo": MODELOS[proveedor],
    }


def redactar_con_respaldo(pregunta, fragmentos):
    """Prueba los modelos por orden hasta que uno conteste."""
    for proveedor, modelo in MODELOS.items():
        print(f"Preguntando a {modelo}...", flush=True)
        try:
            return redactar(pregunta, fragmentos, proveedor)
        except Exception as error:  # saturado, límite agotado, sin clave, sin conexión...
            print(f"  No ha respondido: {error}")
    return None


def main():
    if len(sys.argv) < 2:
        sys.exit('Uso: python src/responder.py "tu pregunta"')
    pregunta = " ".join(sys.argv[1:])
    resultado = redactar_con_respaldo(pregunta, buscar_fragmentos(crear_buscador(), pregunta))
    if resultado is None:
        sys.exit("No ha respondido ningún modelo. Prueba otra vez en unos minutos.")
    print(f"\n{resultado['respuesta']}\n")
    for f in resultado["citas"]:
        print(f"- {f['medicamento']}, {f['seccion']} {f['titulo']}\n  {f['url']}")
    print(f"\nRespuesta redactada por {resultado['modelo']}")


if __name__ == "__main__":
    main()
