#!/usr/bin/env python3
"""Revisa que todas las imágenes de la página PUBLICADA se puedan bajar.

Uso: python verificar_imagenes.py [URL]
Sin URL usa https://<dominio de config.json>/.

Baja la página, junta las imágenes (las fotos de los productos, que viajan en el JSON de la
página, y las <img> fijas como el logo), pide cada una y verifica que responda 200 con
tipo de contenido «image/...». Si alguna falla, la lista y termina con error: la GitHub
Action queda en rojo y GitHub avisa por mail.

Solo usa la biblioteca estándar de Python.
"""
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

RAIZ = Path(__file__).parent
TIMEOUT = 30


class _Imagenes(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fijas = []
        self.datos = None
        self._en_datos = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "img" and attrs.get("src"):
            self.fijas.append(attrs["src"])
        if tag == "script" and attrs.get("id") == "datos":
            self._en_datos = True
            self.datos = ""

    def handle_endtag(self, tag):
        if tag == "script":
            self._en_datos = False

    def handle_data(self, data):
        if self._en_datos:
            self.datos += data


def extraer_imagenes(pagina, base):
    """URLs completas de las imágenes de la página: fotos de productos (JSON «datos») y <img> fijas."""
    parser = _Imagenes()
    parser.feed(pagina)
    rutas = list(parser.fijas)
    if parser.datos is not None:
        productos = json.loads(parser.datos).get("productos", [])
        rutas += [
            p["foto"] if re.match(r"https?://", p["foto"]) else "img/" + p["foto"]
            for p in productos
            if p.get("foto")
        ]
    urls = []
    for ruta in rutas:
        url = urllib.parse.urljoin(base, urllib.parse.quote(ruta, safe=":/%?=&#"))
        if url not in urls:
            urls.append(url)
    return urls


def pedir(url):
    """(código HTTP, tipo de contenido) de la URL; el código es None si ni siquiera respondió."""
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as r:
            r.read(1)
            return r.status, r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", "")
    except Exception:
        return None, ""


def revisar(urls, pedir=pedir):
    """Lista de (url, motivo) de las imágenes que no se pudieron bajar bien."""
    rotas = []
    for url in urls:
        codigo, tipo = pedir(url)
        if codigo is None:
            rotas.append((url, "no respondió"))
        elif codigo != 200:
            rotas.append((url, f"respondió {codigo}"))
        elif not tipo.lower().startswith("image/"):
            rotas.append((url, f"no es una imagen (tipo «{tipo or 'vacío'}»)"))
    return rotas


def main(argv):
    if len(argv) > 1:
        base = argv[1]
    else:
        config = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))
        base = f"https://{config['dominio'].strip()}/"
    print(f"Revisando las imágenes de {base}")
    with urllib.request.urlopen(base, timeout=TIMEOUT) as r:
        pagina = r.read().decode("utf-8")
    urls = extraer_imagenes(pagina, base)
    if not urls:
        print("::error::No se encontró ninguna imagen en la página: ¿cambió su estructura?")
        return 1
    rotas = revisar(urls)
    if rotas:
        for url, motivo in rotas:
            print(f"::error::{url}: {motivo}")
        print(f"{len(rotas)} de {len(urls)} imágenes con problemas.")
        return 1
    print(f"Las {len(urls)} imágenes responden bien.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
