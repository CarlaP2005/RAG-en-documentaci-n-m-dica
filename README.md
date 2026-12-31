<p align="center">
  <img src="src/web/static/logo.svg" alt="" width="72">
</p>

<h1 align="center">RAG de fichas técnicas de medicamentos</h1>

<p align="center">
  Responde en español preguntas sobre medicamentos, cita la sección exacta de la
  ficha técnica oficial y reconoce cuándo la ficha no da la respuesta.
</p>

![Página de inicio de la demo, con la pregunta «¿Puedo coger el coche si tomo pregabalina?»](docs/demo-inicio.png)

> [!WARNING]
> Proyecto personal con fines de aprendizaje. No es un producto sanitario ni
> sustituye el consejo de un profesional.

## Un ejemplo

La respuesta lleva la sección de la ficha en la que se basa, con el fragmento y el
enlace a CIMA para comprobarla:

![Respuesta de la demo: no se recomienda conducir mientras se toma pregabalina. Cita la sección 4.7 de la ficha](docs/demo.png)

## Estado

- [x] 1. Descarga y exploración de los datos
- [x] 2. RAG básico y evaluación
- [x] 3. Mejoras medidas
- [x] 4. Demo web

## Resultados

| Qué se mide | Primera versión | Versión actual |
| --- | --- | --- |
| Respuestas correctas | 48 de 50 (96 %) | 49 de 50 (98 %), provisional |
| Cita el fragmento esperado | 35 de 42 (83 %) | 39 de 42 (93 %) |
| Se abstiene cuando no hay respuesta | 8 de 8 | 8 de 8 |
| Encuentra el fragmento entre los 5 primeros | 74 % | 95 % |

La primera versión busca por palabras y pasa 10 fragmentos al modelo. La actual,
además, reordena los resultados con un segundo modelo y le pasa solo 5. [Cómo se ha medido](#evaluación).

## Cómo funciona

```mermaid
flowchart LR
    A[Fichas de CIMA] --> B[Texto limpio<br>por secciones]
    B --> C[9.628 fragmentos]
    P([Pregunta]) --> D[Búsqueda por<br>palabras: 30]
    C --> D
    D --> E[Un modelo los relee<br>y elige 5]
    E --> F[Gemini redacta<br>con esos 5]
    F -. si falla .-> G[Groq]
    F --> R([Respuesta<br>con citas])
    G --> R
```

1. **Datos.** Descarga 200 fichas técnicas de la API pública de CIMA, cada una de
   un principio activo distinto, y convierte su HTML en texto. En las tablas
   conserva la posición de cada celda, porque la columna indica la frecuencia de
   cada efecto adverso.
2. **Búsqueda.** Un buscador BM25 escrito desde cero elige 30 fragmentos y un
   modelo multilingüe los relee y se queda con los 5 mejores. Todo ocurre en el
   ordenador, sin tarjeta gráfica.
3. **Respuesta.** Gemini redacta usando solo esos fragmentos y dice cuáles ha
   usado. Si falla, la misma consulta va a Groq. Si la respuesta no está en los
   fragmentos, tiene que decirlo.

## Evaluación

### El buscador

Porcentaje de preguntas en las que el fragmento con la respuesta está entre los
cinco primeros (la tabla completa está en
[`comparacion.csv`](evaluacion/comparacion.csv)):

| Buscador | Desarrollo (42) | Validación (50) |
| --- | --- | --- |
| Palabras (BM25) | 74 % | 70 % |
| Semántico | 60 % | 54 % |
| Híbrido | 76 % | 64 % |
| **Palabras + reordenar** | **95 %** | **84 %** |
| Híbrido + reordenar | 93 % | 86 % |

Las preguntas de desarrollo son las que se han ido mirando al programar. Las de
validación se escribieron antes de medir y tratan de otros medicamentos.

He elegido **palabras + reordenar**: acierta casi lo mismo que la opción híbrida
sin tener que calcular los vectores de todos los fragmentos. Frente a la búsqueda
por palabras gana 9 preguntas en desarrollo y 7 en validación, y no pierde ninguna.

### Las respuestas

El examen tiene 50 preguntas: directas, sobre tablas, coloquiales, sobre fichas
con el texto en la sección equivocada y 8 sin respuesta en los datos. Las contesta
un solo modelo, `openai/gpt-oss-120b` en Groq, para no mezclar resultados.

**Criterio:** una respuesta es correcta si el dato equivale al de la ficha, aunque
use otras palabras. Las de la primera versión las he revisado a mano una por una.
Las de la actual tienen una corrección provisional hecha con ayuda de IA, pendiente
de mi revisión.

En la primera versión:

- Los dos fallos (P27 y P38) fueron de búsqueda: el fragmento correcto no llegó al
  modelo, que contestó que no lo sabía.
- De las siete citas distintas de la esperada, tres (P07, P11 y P22) también
  respaldan la respuesta. Contándolas, el acierto sería de 38 de 42 (90 %).

En la versión actual, con las mismas preguntas:

- Las citas de la fuente esperada suben de 35 a 39 de 42. De las tres que faltan,
  dos (P07 y P20) citan otras secciones que también respaldan la respuesta.
  Contándolas, serían 41 de 42 (98 %).
- P27 ya se contesta. P38, una pregunta coloquial, es el único fallo: sigue así porque
  el buscador no encuentra el fragmento.

Las preguntas y las respuestas revisadas están en [`evaluacion/`](evaluacion).

## Qué he aprendido de los datos

| Hallazgo | Consecuencia para el RAG |
| --- | --- |
| Las fichas van de 417 a 33.853 palabras | Buscar por fragmentos, no por fichas enteras |
| En 4 de 200 fichas hay texto en la sección equivocada | Evaluar también si la cita es correcta |
| Ocho genéricos de atorvastatina comparten entre el 52 % y el 85 % del texto | Usar un solo medicamento por principio activo |

El análisis completo está en [el notebook de exploración](notebooks/01_exploracion.ipynb).

## Limitaciones

- Solo conoce 200 medicamentos, y sus fichas pueden haber cambiado desde la descarga.
- Con unas 50 preguntas por grupo, el azar pesa: los porcentajes son orientativos.
- El examen lo contesta Groq. No he medido las respuestas de Gemini.
- Las respuestas de la primera versión las ha revisado una sola persona, y la
  corrección de la versión actual es provisional.
- Las preguntas se envían a Gemini o a Groq, así que no hay que incluir datos
  personales.

## Pruébalo (Windows, PowerShell)

Desarrollado con Python 3.14.

**1. Instala las dependencias**

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

**2. Prepara los datos**

```powershell
.venv\Scripts\python src\descargar_cima.py   # descarga 200 fichas
.venv\Scripts\python src\limpiar_fichas.py   # convierte el HTML en texto
.venv\Scripts\python src\fragmentar.py       # divide el texto en fragmentos
```

Con `--cantidad` se cambia el tamaño de la muestra y con `--actualizar` se
vuelven a descargar los datos.

**3. Añade tus claves** en un archivo `.env`. Basta con una de las dos:

```
GEMINI_API_KEY=tu_clave
GROQ_API_KEY=tu_clave
```

**4. Pregunta**

```powershell
.venv\Scripts\python src\demo.py   # abre http://127.0.0.1:5000
.venv\Scripts\python src\responder.py "¿Cuál es la dosis máxima de amlodipino?"
```

La primera vez descarga el modelo que reordena, de unos 140 MB.

**Repetir la evaluación**

```powershell
.venv\Scripts\python src\comparar_busqueda.py     # compara los cinco buscadores
.venv\Scripts\python src\evaluar_respuestas.py    # unos 20 minutos con Groq
```

La comparación calcula los vectores de todos los fragmentos y puede tardar más de
media hora la primera vez.

## Fuente de los datos

Fichas técnicas de [CIMA](https://cima.aemps.es), de la Agencia Española de
Medicamentos y Productos Sanitarios (AEMPS), obtenidas con su
[API REST](https://www.aemps.gob.es/apps/cima/docs/CIMA_REST_API.pdf). La AEMPS no
participa en este proyecto. Los datos no se incluyen en el repositorio.

## Derechos

© 2026 Carla Piñeiro Santamaría. Todos los derechos reservados sobre el código.
Puedes consultarlo, pero no reutilizarlo sin permiso. Los datos pertenecen a sus
fuentes originales, y la letra Hanken Grotesk tiene
[su propia licencia](src/web/static/hanken-grotesk-LICENSE.txt).
