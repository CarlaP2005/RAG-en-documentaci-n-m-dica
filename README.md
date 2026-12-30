# RAG de fichas técnicas de medicamentos

Asistente que responderá en español preguntas sobre medicamentos citando la
sección exacta de la ficha técnica, y que reconocerá cuándo no tiene respaldo
para responder.

> Proyecto personal con fines de aprendizaje. No es un producto sanitario ni
> sustituye el consejo de un profesional.

## Estado

- [ ] 1. Descarga y exploración de los datos
- [ ] 2. RAG básico y evaluación
- [ ] 3. Mejoras medidas
- [ ] 4. Demo

## Instalación (Windows, PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Fuente de los datos

Fichas técnicas de [CIMA](https://cima.aemps.es), de la Agencia Española de
Medicamentos y Productos Sanitarios (AEMPS), obtenidas con su
[API REST](https://www.aemps.gob.es/apps/cima/docs/CIMA_REST_API.pdf).
Los datos no se incluyen en el repositorio.


## Derechos

© 2026 Carla Piñeiro Santamaría. Todos los derechos reservados sobre el código.
Puedes consultarlo, pero no reutilizarlo sin permiso.
Los datos pertenecen a sus fuentes originales.