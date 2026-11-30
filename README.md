# Biblioteca RAG

Asistente en español para consultar cinco documentos ficticios de una biblioteca universitaria. Recupera los fragmentos más relevantes, pide a un modelo de lenguaje que redacte una respuesta con citas y muestra el texto original de cada fuente citada.

**Demo pública:** [Biblioteca RAG en GitHub Pages](https://mariela3009.github.io/biblioteca-rag/). Genera la respuesta con Qwen 2.5 en el navegador y muestra los fragmentos enviados al modelo. La primera consulta con evidencia descarga cerca de 1,8 GB de pesos. Una consulta ajena al corpus se resuelve sin descargar el modelo.

## Ejecutar localmente

Requiere Python 3.12. En Windows, desde PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.venv\Scripts\python.exe -m flask --app app run
```

Antes de iniciar, abre `.env` y configura `GEMINI_API_KEY` con una clave propia de Google AI Studio. `GEMINI_MODEL` controla la versión del modelo. El archivo `.env` se excluye de Git. Abre `http://127.0.0.1:5000/` y prueba «¿Puedo extender el préstamo?» y «¿Cuál es la capital de Francia?».

Como alternativa local, ejecuta un modelo compatible con el servidor de llama.cpp. Por ejemplo, con el modelo Qwen descargado y `llama-server` en el PATH:

```powershell
llama-server -m qwen2.5-1.5b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 8080 -c 2048
```

En `.env`, descomenta `LLAMA_URL`. Esta opción tiene prioridad sobre Gemini. Los pesos del modelo se descargan por separado. [Qwen 2.5 GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) · [Servidor de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)

## Cómo funciona

1. `rag.py` crea un fragmento por encabezado de segundo nivel en `documentos/`. Cada fragmento conserva el documento, su sección, el texto y un identificador.
2. Un índice TF-IDF en memoria compara la pregunta con los fragmentos por similitud coseno. Recupera hasta tres resultados que superen el umbral de 0,14. El umbral se aplica a este corpus de ejemplo y puede requerir ajuste con otros documentos.
3. Flask envía la pregunta y los fragmentos a Gemini o al modelo local. El modelo devuelve JSON con la respuesta y los identificadores citados. El código comprueba que todas las citas pertenecen a los fragmentos recuperados. El usuario puede abrir los fragmentos y revisar qué respaldan.
4. Si faltan evidencias en la búsqueda o en la respuesta del modelo, la interfaz indica que no encontró la información. Si el proveedor falla, presenta un aviso y devuelve HTTP 503.

La búsqueda léxica puede pasar por alto sinónimos ausentes del corpus. Comprobar los identificadores permite detectar referencias inventadas, pero la revisión del texto de la fuente sigue siendo necesaria para comprobar que la respuesta refleja su contenido.

## Pruebas

```powershell
python -m unittest discover -s tests -v
```

Las pruebas automatizadas usan un generador simulado. Validan la recuperación, el contexto enviado, las citas en la interfaz, la abstención, la entrada inválida y los errores del proveedor. GitHub Actions ejecuta estas pruebas en cambios de `main` y en solicitudes de integración.

## Despliegue automático en GitHub Pages

`python build_pages.py` exporta a `dist/` los fragmentos y el índice TF-IDF construido en Python, junto con la interfaz. El navegador consulta el índice y usa Transformers.js en un trabajador web para ejecutar Qwen 2.5 en el dispositivo. Si el dispositivo no puede cargar el modelo, la interfaz muestra los fragmentos encontrados para que el usuario pueda leerlos.

GitHub Actions ejecuta las pruebas de Flask y de la búsqueda del navegador, prepara el sitio y despliega el artefacto de Pages para cada cambio en `main`. Para reproducir la versión web local, ejecuta `python build_pages.py` y `python -m http.server 8000 --directory dist` y abre `http://127.0.0.1:8000/`.

[Flujos personalizados de GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [Qwen 2.5 para Transformers.js](https://huggingface.co/onnx-community/Qwen2.5-1.5B-Instruct)

## Alternativa de despliegue con Flask en Render

Conecta a Render el repositorio desde la integración de GitHub. En Render, crea un **Blueprint** con `render.yaml` e introduce `GEMINI_API_KEY` directamente en el panel. La configuración inicia Gunicorn, usa `/salud` como comprobación HTTP y activa el despliegue automático después de que pasen las comprobaciones de GitHub.

Para verificar la automatización, publica un segundo cambio en `main`, abre su ejecución de GitHub Actions y comprueba que Render haya desplegado esa misma revisión. `GET /salud` informa la revisión desplegada y si el proveedor está configurado. Verifica la generación con una pregunta que cite una fuente desde la URL pública.

[Documentación de Render para Flask](https://render.com/docs/deploy-flask) · [Despliegues tras comprobaciones de CI](https://render.com/docs/deploys#integrating-with-ci) · [Documentación de Gemini](https://ai.google.dev/gemini-api/docs)
