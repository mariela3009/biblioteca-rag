import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from flask import Flask, render_template, request
from google import genai
from google.genai import types
from google.genai.errors import APIError
from httpx import TransportError

from rag import (
    ESQUEMA_RESPUESTA, GeneracionNoDisponible, INSTRUCCIONES, Indice, cargar_fragmentos, responder,
)


BASE = Path(__file__).resolve().parent
EJEMPLOS = (
    "¿Cuántas veces puedo renovar un préstamo?",
    "¿La biblioteca abre los sábados?",
    "¿Cómo reservo una sala de estudio?",
)
MAX_PREGUNTA = 320


def generador_gemini():
    clave = os.getenv("GEMINI_API_KEY")
    if not clave:
        return None
    modelo = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
    cliente = genai.Client(api_key=clave, http_options=types.HttpOptions(timeout=15_000))
    configuracion = types.GenerateContentConfig(
        system_instruction=INSTRUCCIONES,
        temperature=0.1,
        max_output_tokens=700,
        response_mime_type="application/json",
        response_schema=ESQUEMA_RESPUESTA,
    )

    def generar(contexto):
        try:
            resultado = cliente.models.generate_content(
                model=modelo, contents=contexto, config=configuracion,
            )
        except (APIError, TransportError) as error:
            raise GeneracionNoDisponible from error
        return resultado.text

    return generar


def generador_llama(url):
    def generar(contexto):
        try:
            respuesta = httpx.post(url, timeout=35, json={
                "messages": [
                    {"role": "system", "content": INSTRUCCIONES},
                    {"role": "user", "content": contexto},
                ],
                "temperature": 0,
                "max_tokens": 230,
                "response_format": {"type": "json_object", "schema": ESQUEMA_RESPUESTA},
            })
            respuesta.raise_for_status()
            return respuesta.json()["choices"][0]["message"]["content"]
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as error:
            raise GeneracionNoDisponible from error

    return generar


def generador_configurado():
    llama_url = os.getenv("LLAMA_URL")
    return generador_llama(llama_url) if llama_url else generador_gemini()


def create_app(generar=None):
    load_dotenv(BASE / ".env")
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 8_192
    indice = Indice(cargar_fragmentos(BASE / "documentos"))
    generar = generar if generar is not None else generador_configurado()

    def pagina(pregunta="", resultado=None, error="", codigo=200):
        return render_template(
            "index.html", pregunta=pregunta, resultado=resultado, error=error,
            ejemplos=EJEMPLOS, max_pregunta=MAX_PREGUNTA,
            fragmentos=len(indice.fragmentos), generador_disponible=generar is not None,
        ), codigo

    @app.get("/salud")
    def salud():
        return {
            "estado": "ok",
            "generacion_configurada": generar is not None,
            "revision": os.getenv("RENDER_GIT_COMMIT", "local"),
        }

    @app.route("/", methods=["GET", "POST"])
    def inicio():
        if request.method == "GET":
            return pagina()
        pregunta = request.form.get("pregunta", "").strip()
        if not pregunta or len(pregunta) > MAX_PREGUNTA:
            return pagina(error=f"Escribe una pregunta de 1 a {MAX_PREGUNTA} caracteres.", codigo=400)
        if generar is None:
            return pagina(pregunta, error="La generación aún no está configurada.", codigo=503)
        try:
            return pagina(pregunta, resultado=responder(pregunta, indice, generar))
        except GeneracionNoDisponible:
            app.logger.warning("El proveedor de generación no devolvió una respuesta utilizable")
            return pagina(pregunta, error="La generación no está disponible por el momento. Intenta de nuevo.", codigo=503)

    @app.errorhandler(413)
    def pregunta_demasiado_larga(error):
        return pagina(error="La solicitud es demasiado grande.", codigo=413)

    return app


app = create_app()
