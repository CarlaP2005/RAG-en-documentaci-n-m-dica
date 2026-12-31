"""Demo web del RAG, para abrirla en tu ordenador.

Uso: python src/demo.py   y abre http://127.0.0.1:5000
"""

from flask import Flask, jsonify, render_template, request
from waitress import serve

from responder import buscar_fragmentos, crear_buscador, redactar_con_respaldo

MAXIMO_CARACTERES = 300
PUERTO = 5000
EJEMPLOS = [
    "¿Cuál es la dosis máxima de amlodipino?",
    "¿Puedo coger el coche si tomo pregabalina?",
    "¿Se puede tomar colchicina con Paxlovid?",
    "¿Qué dosis de amlodipino se le da a un perro?",
]

app = Flask(__name__, static_folder="web/static", template_folder="web")
buscador = None  # se carga al arrancar, en main()


def fuente(f):
    return {k: f[k] for k in ("medicamento", "seccion", "titulo", "texto", "url")}


@app.get("/")
def inicio():
    medicamentos = sorted({f["medicamento"] for f in app.config["FRAGMENTOS"]})
    return render_template(
        "index.html", ejemplos=EJEMPLOS, medicamentos=medicamentos, maximo=MAXIMO_CARACTERES
    )


@app.post("/api/preguntar")
def preguntar():
    datos = request.get_json(silent=True)
    pregunta = datos.get("pregunta") if isinstance(datos, dict) else None
    if not isinstance(pregunta, str) or not pregunta.strip():
        return jsonify(error="Escribe una pregunta."), 400
    pregunta = pregunta.strip()
    if len(pregunta) > MAXIMO_CARACTERES:
        return jsonify(error=f"La pregunta no puede pasar de {MAXIMO_CARACTERES} caracteres."), 400

    fragmentos = buscar_fragmentos(buscador, pregunta)
    resultado = redactar_con_respaldo(pregunta, fragmentos)
    if resultado is None:  # ningún modelo contesta: al menos se enseña lo encontrado
        return jsonify(estado="sin_modelo", fuentes=[fuente(f) for f in fragmentos[:3]])
    return jsonify(
        estado="respondida" if resultado["hay_respuesta"] else "sin_respaldo",
        respuesta=resultado["respuesta"],
        modelo=resultado["modelo"],
        fuentes=[fuente(f) for f in resultado["citas"]],
    )


def main():
    global buscador
    print("Cargando el buscador. La primera vez descarga un modelo de unos 140 MB...")
    buscador = crear_buscador()
    app.config["FRAGMENTOS"] = buscador.buscador.fragmentos
    print(f"Lista. Abre http://127.0.0.1:{PUERTO} (Ctrl+C para cerrarla)")
    serve(app, host="127.0.0.1", port=PUERTO)  # solo se puede abrir desde este ordenador


if __name__ == "__main__":
    main()
