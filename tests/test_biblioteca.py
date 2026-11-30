import json
import os
import unittest
from unittest.mock import Mock, patch

from app import BASE, create_app
from rag import GeneracionNoDisponible, Indice, SIN_EVIDENCIA, cargar_fragmentos, responder


class BibliotecaTest(unittest.TestCase):
    def setUp(self):
        self.indice = Indice(cargar_fragmentos(BASE / "documentos"))

    def test_indice_y_consultas_del_corpus(self):
        self.assertEqual(len(self.indice.fragmentos), 10)
        ejemplos = {
            "¿Puedo extender el préstamo?": "renovaciones-1",
            "¿La biblioteca abre los sábados?": "horarios-2",
            "¿Cómo reservo una sala de estudio?": "servicios-1",
            "¿Cuántos libros puedo llevar?": "prestamos-1",
            "¿Qué pasa con la multa por retraso?": "multas-1",
        }
        for pregunta, id_esperado in ejemplos.items():
            with self.subTest(pregunta=pregunta):
                self.assertEqual(self.indice.buscar(pregunta)[0].id, id_esperado)

    def test_sin_contexto_no_consume_una_llamada(self):
        generar = Mock()
        resultado = responder("¿Cuál es la capital de Francia?", self.indice, generar)
        self.assertEqual(resultado.texto, SIN_EVIDENCIA)
        self.assertEqual(resultado.estado, "sin_evidencia")
        generar.assert_not_called()

    def test_el_generador_recibe_los_fragmentos_y_la_interfaz_muestra_citas(self):
        def generar(contexto):
            datos = json.loads(contexto)
            self.assertEqual(datos["pregunta"], "¿Puedo extender el préstamo?")
            self.assertEqual(datos["fragmentos"][0]["id"], "renovaciones-1")
            self.assertIn("siete días", datos["fragmentos"][0]["texto"])
            return json.dumps({
                "respuesta": "Sí, puedes renovar una vez por siete días adicionales.",
                "citas": ["renovaciones-1", "renovaciones-1"],
            })

        app = create_app(generar)
        client = app.test_client()
        self.assertEqual(client.get("/").status_code, 200)
        self.assertTrue(client.get("/salud").json["generacion_configurada"])
        respuesta = client.post("/", data={"pregunta": "¿Puedo extender el préstamo?"})
        cuerpo = respuesta.get_data(as_text=True)
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("Sí, puedes renovar una vez", cuerpo)
        self.assertIn("Fuentes consultadas", cuerpo)
        self.assertEqual(cuerpo.count("renovaciones-1"), 1)

    def test_el_modelo_puede_abstenerse(self):
        generar = Mock(return_value='{"respuesta":"", "citas":[]}')
        resultado = responder("¿Puedo extender el préstamo?", self.indice, generar)
        self.assertEqual(resultado.estado, "sin_evidencia")
        generar.assert_called_once()

    def test_rechaza_citas_inventadas(self):
        generar = Mock(return_value='{"respuesta":"Sí.", "citas":["inventada-1"]}')
        resultado = responder("¿Puedo extender el préstamo?", self.indice, generar)
        self.assertEqual(resultado.estado, "sin_evidencia")
        self.assertEqual(resultado.fuentes, ())

    def test_entrada_invalida_no_invoca_generacion(self):
        generar = Mock()
        client = create_app(generar).test_client()
        for pregunta, estado in [("   ", 400), ("a" * 321, 400), ("a" * 9000, 413)]:
            with self.subTest(estado=estado):
                self.assertEqual(client.post("/", data={"pregunta": pregunta}).status_code, estado)
        generar.assert_not_called()

    def test_manejo_de_fallo_del_proveedor_o_json_malformado(self):
        generadores = [Mock(side_effect=GeneracionNoDisponible), Mock(return_value="texto sin JSON")]
        for generar in generadores:
            with self.subTest(generar=generar):
                client = create_app(generar).test_client()
                resultado = client.post("/", data={"pregunta": "¿Puedo extender el préstamo?"})
                self.assertEqual(resultado.status_code, 503)
                self.assertIn("generación no está disponible", resultado.get_data(as_text=True))

    def test_configuracion_sin_clave(self):
        with patch("app.load_dotenv"), patch.dict(os.environ, {"GEMINI_API_KEY": "", "LLAMA_URL": ""}):
            client = create_app().test_client()
        self.assertFalse(client.get("/salud").json["generacion_configurada"])
        self.assertEqual(client.post("/", data={"pregunta": "¿Puedo extender el préstamo?"}).status_code, 503)


if __name__ == "__main__":
    unittest.main()
