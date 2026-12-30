# RAG de fichas técnicas de medicamentos

Asistente que responderá en español preguntas sobre medicamentos citando la
sección exacta de la ficha técnica, y que reconocerá cuándo no tiene respaldo
para responder.

> Proyecto personal con fines de aprendizaje. No es un producto sanitario ni
> sustituye el consejo de un profesional.

## Estado

- [x] 1. Descarga y exploración de los datos
- [ ] 2. RAG básico y evaluación
- [ ] 3. Mejoras medidas
- [ ] 4. Demo

## Instalación (Windows, PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Uso

```powershell
.venv\Scripts\python src\descargar_cima.py   # descarga 200 fichas
.venv\Scripts\python src\limpiar_fichas.py   # convierte el HTML en texto
```

Con `--cantidad` se cambia el tamaño de la muestra y con `--actualizar` se
vuelven a descargar los datos.


## Qué he aprendido de los datos

| Hallazgo | Consecuencia para el RAG |
| --- | --- |
| Las fichas van de 417 a 33.853 palabras | Buscar por fragmentos, no por fichas enteras |
| En 4 de 200 fichas hay texto en la sección equivocada | Evaluar también si la cita es correcta |
| Ocho genéricos de atorvastatina comparten entre el 52 % y el 85 % del texto | Usar un solo medicamento por principio activo |

El análisis completo está en [el notebook de exploración](notebooks/01_exploracion.ipynb).


## Fuente de los datos

Fichas técnicas de [CIMA](https://cima.aemps.es), de la Agencia Española de
Medicamentos y Productos Sanitarios (AEMPS), obtenidas con su
[API REST](https://www.aemps.gob.es/apps/cima/docs/CIMA_REST_API.pdf).
Los datos no se incluyen en el repositorio.


## Derechos

© 2026 Carla Piñeiro Santamaría. Todos los derechos reservados sobre el código.
Puedes consultarlo, pero no reutilizarlo sin permiso.
Los datos pertenecen a sus fuentes originales.