import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import build


class BannerHtml(unittest.TestCase):
    def test_sin_textos_no_muestra_nada(self):
        self.assertEqual(build.banner_html({}), "")
        self.assertEqual(build.banner_html({"banner": []}), "")

    def test_ignora_textos_vacios(self):
        self.assertEqual(build.banner_html({"banner": ["", "   "]}), "")

    def test_un_texto(self):
        salida = build.banner_html({"banner": ["Envío gratis en CABA a partir de $50.000"]})
        # Dos grupos: el segundo es la copia que cierra el loop y no se lee en voz alta.
        self.assertEqual(salida.count("Envío gratis en CABA a partir de $50.000"), 2)
        self.assertEqual(salida.count('aria-hidden="true"'), 1)

    def test_varios_textos_van_juntos_en_un_grupo(self):
        salida = build.banner_html({"banner": ["Uno", "Dos"]})
        self.assertEqual(salida.count('class="banner-item"'), 4)
        self.assertEqual(salida.count('class="banner-pista"'), 1)

    def test_escapa_html(self):
        salida = build.banner_html({"banner": ["<script>x</script>"]})
        self.assertNotIn("<script>", salida)
        self.assertIn("&lt;script&gt;", salida)

    def test_mas_texto_tarda_mas_en_dar_la_vuelta(self):
        corto = build.banner_html({"banner": ["Hola"]})
        largo = build.banner_html({"banner": ["Hola " * 20]})
        seg = lambda s: int(s.split("--duracion:")[1].split("s")[0])
        self.assertGreater(seg(largo), seg(corto))


class SeparadorDelBanner(unittest.TestCase):
    def test_un_solo_texto_no_lleva_punto(self):
        # El punto se dibuja con CSS: tiene que excluir al texto que está solo en su grupo.
        css = (build.RAIZ / "plantilla" / "base.css").read_text(encoding="utf-8")
        self.assertIn(".banner-item:not(:only-child)::after", css)
        self.assertNotIn('.banner-item::after { content', css)


class ConfigDelRepo(unittest.TestCase):
    def test_config_json_trae_el_texto_inicial(self):
        import json
        config = json.loads((build.RAIZ / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(config["banner"], ["Envío gratis en CABA a partir de $50.000"])


if __name__ == "__main__":
    unittest.main()
