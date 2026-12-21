import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import build


class ConfigEnvioGratis(unittest.TestCase):
    def test_encendido_pasa_el_umbral(self):
        config = {"envio_gratis": {"mostrar": True, "desde": 50000}}
        self.assertEqual(build.envio_gratis(config), {"desde": 50000})

    def test_apagado_o_ausente_no_muestra_nada(self):
        self.assertIsNone(build.envio_gratis({}))
        self.assertIsNone(build.envio_gratis({"envio_gratis": {"mostrar": False, "desde": 50000}}))

    def test_umbral_invalido_no_muestra_nada(self):
        for desde in (None, 0, -5, "50000", True):
            with self.subTest(desde=desde):
                self.assertIsNone(build.envio_gratis({"envio_gratis": {"mostrar": True, "desde": desde}}))

    def test_config_del_repo_lo_trae_encendido_con_50000(self):
        config = json.loads((build.RAIZ / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(build.envio_gratis(config), {"desde": 50000})


class LugarEnElGlobo(unittest.TestCase):
    def test_el_texto_va_abajo_de_todo_el_globo(self):
        plantilla = (build.RAIZ / "plantilla" / "index.html").read_text(encoding="utf-8")
        globo = plantilla.split('id="pedido"')[1].split("</div>\n\n<script", 1)[0]
        self.assertGreater(globo.index('id="envio"'), globo.index('id="enviar"'))
        self.assertNotIn('id="envio"', globo.split('id="resumen"')[1].split("</div>")[0])


@unittest.skipUnless(shutil.which("node"), "hace falta node para probar el JS de la página")
class MensajeEnPagina(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        plantilla = (build.RAIZ / "plantilla" / "index.html").read_text(encoding="utf-8")
        cls.funcion = re.search(r"/\* ENVIO_GRATIS_INICIO \*/(.*?)/\* ENVIO_GRATIS_FIN \*/", plantilla, re.S).group(1)

    def evaluar(self, total, desde):
        js = (
            'const pesos = n => "$" + n.toLocaleString("es-AR");'
            f"{self.funcion}console.log(JSON.stringify(envioGratis({total}, {desde})));"
        )
        salida = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", check=True).stdout
        return json.loads(salida)

    def test_debajo_del_umbral_dice_cuanto_falta(self):
        r = self.evaluar(32500, 50000)
        self.assertFalse(r["logrado"])
        self.assertIn("$17.500", r["texto"])
        self.assertIn("en CABA", r["texto"])

    def test_justo_en_el_umbral_ya_tiene_envio_gratis(self):
        self.assertTrue(self.evaluar(50000, 50000)["logrado"])

    def test_arriba_del_umbral_tiene_envio_gratis(self):
        r = self.evaluar(73000, 50000)
        self.assertTrue(r["logrado"])
        self.assertIn("envío gratis en CABA", r["texto"])

    def test_sin_umbral_no_muestra_nada(self):
        self.assertIsNone(self.evaluar(1000, "null"))


if __name__ == "__main__":
    unittest.main()
