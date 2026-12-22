import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import verificar_imagenes as v

BASE = "https://ejemplo.com.ar/"


def pagina(productos, extra=""):
    datos = json.dumps({"productos": productos}, ensure_ascii=False).replace("</", "<\\/")
    return (
        f'<html><body><img src="assets/logo.webp" alt="">{extra}'
        f'<script id="datos" type="application/json">{datos}</script></body></html>'
    )


class ExtraerImagenes(unittest.TestCase):
    def test_junta_fotos_de_productos_y_imagenes_fijas(self):
        html = pagina([{"foto": "acelga.jpg"}, {"foto": "choclo.jpg"}])
        self.assertEqual(
            v.extraer_imagenes(html, BASE),
            [BASE + "assets/logo.webp", BASE + "img/acelga.jpg", BASE + "img/choclo.jpg"],
        )

    def test_productos_sin_foto_se_ignoran(self):
        html = pagina([{"foto": ""}, {"nombre": "Sin campo"}])
        self.assertEqual(v.extraer_imagenes(html, BASE), [BASE + "assets/logo.webp"])

    def test_sin_repetidos(self):
        html = pagina([{"foto": "acelga.jpg"}, {"foto": "acelga.jpg"}])
        self.assertEqual(len(v.extraer_imagenes(html, BASE)), 2)

    def test_urls_externas_se_respetan(self):
        html = pagina([{"foto": "https://otro.com/x.jpg"}])
        self.assertIn("https://otro.com/x.jpg", v.extraer_imagenes(html, BASE))

    def test_nombres_con_espacios_y_tildes_se_codifican(self):
        urls = v.extraer_imagenes(pagina([{"foto": "frutos del bosque ñ.jpg"}]), BASE)
        self.assertIn(BASE + "img/frutos%20del%20bosque%20%C3%B1.jpg", urls)

    def test_sin_json_de_datos_devuelve_solo_las_fijas(self):
        html = '<img src="assets/logo.webp">'
        self.assertEqual(v.extraer_imagenes(html, BASE), [BASE + "assets/logo.webp"])


class RevisarImagenes(unittest.TestCase):
    def test_todo_bien_no_devuelve_nada(self):
        self.assertEqual(v.revisar(["a", "b"], lambda url: (200, "image/jpeg")), [])

    def test_404_se_informa(self):
        self.assertEqual(v.revisar(["a"], lambda url: (404, "text/html")), [("a", "respondió 404")])

    def test_sin_respuesta_se_informa(self):
        self.assertEqual(v.revisar(["a"], lambda url: (None, "")), [("a", "no respondió")])

    def test_200_que_no_es_imagen_se_informa(self):
        rotas = v.revisar(["a"], lambda url: (200, "text/html; charset=utf-8"))
        self.assertEqual(len(rotas), 1)
        self.assertIn("no es una imagen", rotas[0][1])

    def test_informa_solo_las_que_fallan(self):
        respuestas = {"a": (200, "image/webp"), "b": (404, ""), "c": (200, "image/png")}
        rotas = v.revisar(["a", "b", "c"], lambda url: respuestas[url])
        self.assertEqual([url for url, _ in rotas], ["b"])


if __name__ == "__main__":
    unittest.main()
