import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent))
import build

DISPONIBLES = {"acelga.jpg", "choclo.jpg"}


def producto(nombre, foto):
    return {"nombre": nombre, "foto": foto}


def revisar(productos):
    with mock.patch("builtins.print"):
        return build.revisar_fotos(productos, DISPONIBLES)


class DeteccionDeFotos(unittest.TestCase):
    def test_todo_en_orden_no_informa_nada(self):
        informe = revisar([producto("Acelga", "acelga.jpg"), producto("Choclo", "choclo.jpg")])
        self.assertEqual(informe, {"faltan": [], "mayusculas": [], "sin_foto": []})
        self.assertEqual(build.resumen_fotos(informe), "")

    def test_foto_que_no_existe_se_informa_y_queda_vacia(self):
        productos = [producto("Brócoli", "brocoli.jpg")]
        informe = revisar(productos)
        self.assertEqual(informe["faltan"], [("Brócoli", "brocoli.jpg")])
        self.assertEqual(productos[0]["foto"], "")

    def test_foto_mal_escrita_se_informa(self):
        informe = revisar([producto("Acelga", "acelga.jpeg")])
        self.assertEqual(informe["faltan"], [("Acelga", "acelga.jpeg")])

    def test_mayusculas_distintas_se_corrigen_y_se_informan(self):
        productos = [producto("Acelga", "Acelga.JPG")]
        informe = revisar(productos)
        self.assertEqual(informe["mayusculas"], [("Acelga", "Acelga.JPG", "acelga.jpg")])
        self.assertEqual(informe["faltan"], [])
        self.assertEqual(productos[0]["foto"], "acelga.jpg")

    def test_producto_sin_foto_asignada_se_informa(self):
        informe = revisar([producto("Brócoli", "")])
        self.assertEqual(informe["sin_foto"], ["Brócoli"])

    def test_foto_con_url_no_se_busca_en_img(self):
        informe = revisar([producto("Acelga", "https://ejemplo.com/acelga.jpg")])
        self.assertEqual(informe, {"faltan": [], "mayusculas": [], "sin_foto": []})


class ResumenDeLaCorrida(unittest.TestCase):
    def test_el_resumen_nombra_cada_producto_con_problema(self):
        informe = revisar([producto("Brócoli", "brocoli.jpg"), producto("Acelga", "Acelga.JPG"), producto("Maíz", "")])
        texto = build.resumen_fotos(informe)
        for esperado in ("Brócoli", "brocoli.jpg", "Acelga.JPG", "Maíz"):
            self.assertIn(esperado, texto)

    def test_se_escribe_en_el_resumen_de_github_si_hay_problemas(self):
        informe = revisar([producto("Brócoli", "brocoli.jpg")])
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "resumen.md"
            with mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(ruta)}):
                build.escribir_resumen_fotos(informe)
            self.assertIn("Brócoli", ruta.read_text(encoding="utf-8"))

    def test_no_escribe_nada_si_todo_esta_bien(self):
        informe = revisar([producto("Acelga", "acelga.jpg")])
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "resumen.md"
            with mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(ruta)}):
                build.escribir_resumen_fotos(informe)
            self.assertFalse(ruta.exists())

    def test_sin_la_variable_no_falla(self):
        informe = revisar([producto("Brócoli", "brocoli.jpg")])
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GITHUB_STEP_SUMMARY", None)
            build.escribir_resumen_fotos(informe)


if __name__ == "__main__":
    unittest.main()
