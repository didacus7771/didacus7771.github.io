"""Genera el sitio estático en docs/ a partir de content/ y templates/.

Uso: python build.py
Solo usa la biblioteca estándar de Python. La salida es determinista: dos corridas
seguidas producen archivos idénticos byte a byte.
"""
from __future__ import annotations

import html
import json
import posixpath
import shutil
import struct
from pathlib import Path
from string import Template

RAIZ = Path(__file__).resolve().parent
CONTENT = RAIZ / "content"
TEMPLATES = RAIZ / "templates"
ASSETS = RAIZ / "assets"
DOCS = RAIZ / "docs"
IDIOMAS = ("en", "es")


def esc(texto: str) -> str:
    return html.escape(texto, quote=False)


def attr(texto: str) -> str:
    return html.escape(texto, quote=True)


def plantilla(nombre: str) -> Template:
    return Template((TEMPLATES / nombre).read_text(encoding="utf-8"))


def medidas_imagen(ruta: Path) -> tuple[int, int]:
    """Ancho y alto de un PNG o JPEG, sin bibliotecas externas."""
    datos = ruta.read_bytes()
    if datos[:8] == b"\x89PNG\r\n\x1a\n":
        ancho, alto = struct.unpack(">II", datos[16:24])
        return ancho, alto
    if datos[:2] == b"\xff\xd8":
        i = 2
        while i < len(datos):
            if datos[i] != 0xFF:
                i += 1
                continue
            marca = datos[i + 1]
            if marca in (0xD8, 0x01) or 0xD0 <= marca <= 0xD7:
                i += 2
                continue
            largo = struct.unpack(">H", datos[i + 2:i + 4])[0]
            if marca in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                alto, ancho = struct.unpack(">HH", datos[i + 5:i + 9])
                return ancho, alto
            i += 2 + largo
    raise ValueError(f"No se pudo leer el tamaño de {ruta}")


def ruta_inicio(lang: str) -> str:
    return "index.html" if lang == "en" else "es/index.html"


def ruta_relato(lang: str, slug: str) -> str:
    return f"projects/{slug}.html" if lang == "en" else f"es/proyectos/{slug}.html"


def relativa(desde: str, hacia: str) -> str:
    """Ruta relativa entre dos archivos de docs/ (rutas con /)."""
    return posixpath.relpath(hacia, posixpath.dirname(desde) or ".")


def url_publica(base: str, ruta: str) -> str:
    if ruta.endswith("index.html"):
        ruta = ruta[: -len("index.html")]
    return base + ruta


def raiz_desde(ruta: str) -> str:
    niveles = ruta.count("/")
    return "../" * niveles


SCRIPT_CORREO = """<script>
(function () {
  var boton = document.getElementById("ver-correo");
  var salida = document.getElementById("correo");
  if (!boton || !salida) { return; }
  boton.hidden = false;
  boton.addEventListener("click", function () {
    var c = JSON.parse(boton.getAttribute("data-c"));
    var s = "";
    for (var i = c.length - 1; i >= 0; i--) { s += String.fromCharCode(c[i] - 3); }
    var a = document.createElement("a");
    a.href = "mailto:" + s;
    a.textContent = s;
    salida.textContent = "";
    salida.appendChild(a);
    boton.hidden = true;
  });
})();
</script>"""


def pagina(base: Template, ui: dict, sitio: dict, lang: str, ruta: str, ruta_otra: str,
           titulo: str, descripcion: str, contenido: str, script: str = "") -> str:
    otro = "es" if lang == "en" else "en"
    return base.substitute(
        lang=lang,
        lang_otro=otro,
        titulo=esc(titulo),
        descripcion=attr(descripcion),
        url_propia=attr(url_publica(sitio["url_base"], ruta)),
        url_otra=attr(url_publica(sitio["url_base"], ruta_otra)),
        raiz=raiz_desde(ruta),
        inicio=attr(relativa(ruta, ruta_inicio(lang))),
        href_otro=attr(relativa(ruta, ruta_otra)),
        idioma_aria=attr(ui["idioma_otro_aria"][lang]),
        idioma_otro=esc(ui["idioma_otro"][lang]),
        contenido=contenido.strip("\n"),
        pie_sitio=esc(ui["pie_sitio"][lang]),
        script=script,
    )


def construir_inicio(textos: dict, proyectos: list, lang: str) -> str:
    ui, ini, sitio = textos["ui"], textos["inicio"], textos["sitio"]
    ruta = ruta_inicio(lang)
    raiz = raiz_desde(ruta)
    repo = sitio["repo"]

    tarjetas = []
    filas = []
    for p in proyectos:
        relato = relativa(ruta, ruta_relato(lang, p["slug"]))
        codigo = f"{repo}/tree/main/{p['carpeta']}"
        if p["grupo"] == "destacado":
            enlaces = [
                f'<li><a href="{attr(relato)}">{esc(ui["leer_relato"][lang])}</a></li>',
                f'<li><a href="{attr(codigo)}">{esc(ui["codigo"][lang])}</a></li>',
                f'<li><a href="{attr(repo + "/blob/main/" + p["tablero_pdf"])}">{esc(ui["tablero_pdf"][lang])}</a></li>',
            ]
            tarjetas.append(
                '<article class="tarjeta">\n'
                f'<h3><a href="{attr(relato)}">{esc(p["titulo"][lang])}</a></h3>\n'
                "<dl>\n"
                f'<dt>{esc(ui["pregunta"][lang])}</dt>\n<dd>{esc(p["pregunta"][lang])}</dd>\n'
                f'<dt>{esc(ui["resultado"][lang])}</dt>\n<dd>{esc(p["resultado_corto"][lang])}</dd>\n'
                f'<dt>{esc(ui["stack"][lang])}</dt>\n<dd>{esc(p["stack"][lang])}</dd>\n'
                "</dl>\n"
                '<ul class="enlaces">\n' + "\n".join(enlaces) + "\n</ul>\n"
                "</article>"
            )
        else:
            filas.append(
                "<tr>"
                f'<td><code>{esc(p["carpeta"])}</code></td>'
                f'<td>{esc(p["que_hace"][lang])}</td>'
                "<td><ul>"
                f'<li><a href="{attr(relato)}">{esc(ui["relato"][lang])}</a></li>'
                f'<li><a href="{attr(codigo)}">{esc(ui["codigo"][lang])}</a></li>'
                "</ul></td>"
                "</tr>"
            )

    tableros = []
    for t in textos["tableau"]:
        img = ASSETS / "img" / t["imagen"]
        ancho, alto = medidas_imagen(img)
        alt_txt = f'{ui["miniatura"][lang]}: {t["titulo"][lang]}'
        tableros.append(
            f'<li><a href="{attr(t["url"])}">'
            f'<img src="{attr(raiz + "assets/img/" + t["imagen"])}" alt="{attr(alt_txt)}" width="{ancho}" height="{alto}" loading="lazy">'
            f'<span>{esc(t["titulo"][lang])}</span>'
            f'<small>{esc(ui["abrir_tableau"][lang])}</small>'
            "</a></li>"
        )

    contenido = plantilla("inicio.html").substitute(
        rol=esc(ini["rol"][lang]),
        frase=esc(ini["frase"][lang]),
        nav_aria=attr(ui["nav_aria"][lang]),
        nav_proyectos=esc(ui["nav_proyectos"][lang]),
        nav_dashboards=esc(ui["nav_dashboards"][lang]),
        nav_como=esc(ui["nav_como"][lang]),
        nav_sobre=esc(ui["nav_sobre"][lang]),
        nav_contacto=esc(ui["nav_contacto"][lang]),
        destacados_titulo=esc(ini["destacados_titulo"][lang]),
        destacados_intro=esc(ini["destacados_intro"][lang]),
        destacados="\n".join(tarjetas),
        etl_titulo=esc(ini["etl_titulo"][lang]),
        etl_intro=esc(ini["etl_intro"][lang]),
        col_carpeta=esc(ui["carpeta"][lang]),
        col_que_hace=esc(ui["que_hace"][lang]),
        col_enlaces=esc(ui["enlaces"][lang]),
        filas_etl="\n".join(filas),
        dashboards_titulo=esc(ini["dashboards_titulo"][lang]),
        dashboards_intro=esc(ini["dashboards_intro"][lang]),
        tableros="\n".join(tableros),
        como_titulo=esc(ini["como_titulo"][lang]),
        como_intro=esc(ini["como_intro"][lang]),
        # Los puntos de "Cómo trabajo" traen <strong> propio (texto de confianza, de content/).
        como_puntos="\n".join(f"<li>{x[lang]}</li>" for x in ini["como_puntos"]),
        herramientas_titulo=esc(ini["herramientas_titulo"][lang]),
        herr_publicados_titulo=esc(ini["herr_publicados_titulo"][lang]),
        herr_publicados="\n".join(f"<li>{esc(x)}</li>" for x in ini["herr_publicados"]),
        herr_laboral_titulo=esc(ini["herr_laboral_titulo"][lang]),
        herr_laboral="\n".join(f"<li>{esc(x)}</li>" for x in ini["herr_laboral"]),
        sobre_titulo=esc(ini["sobre_titulo"][lang]),
        sobre_parrafos="\n".join(f"<p>{esc(x[lang])}</p>" for x in ini["sobre_parrafos"]),
        contacto_titulo=esc(ini["contacto_titulo"][lang]),
        contacto_frase=esc(ini["contacto_frase"][lang]),
        linkedin=attr(sitio["linkedin"]),
        github=attr(sitio["github"]),
        email_cifrado=attr(json.dumps(sitio["email_cifrado"], separators=(",", ":"))),
        mostrar_correo=esc(ui["mostrar_correo"][lang]),
    )
    otro = "es" if lang == "en" else "en"
    return pagina(plantilla("base.html"), ui, sitio, lang, ruta, ruta_inicio(otro),
                  ini["titulo_pagina"][lang], ini["descripcion"][lang], contenido, SCRIPT_CORREO)


def construir_relato(textos: dict, p: dict, lang: str) -> str:
    ui, sitio = textos["ui"], textos["sitio"]
    ruta = ruta_relato(lang, p["slug"])
    raiz = raiz_desde(ruta)

    pasos = []
    for paso in p["pasos"]:
        partes = [f'<li>\n<p>{esc(paso["texto"][lang])}</p>']
        if "codigo" in paso:
            cod = paso["codigo"]
            partes.append(
                "<figure>\n"
                f'<pre><code class="language-{attr(cod["lenguaje"])}">{esc(cod["texto"])}</code></pre>\n'
                f'<figcaption>{esc(paso["pie"][lang])}<span class="nota">{esc(ui["nota_transcripcion"][lang])}</span></figcaption>\n'
                "</figure>"
            )
        else:
            img = ASSETS / "img" / paso["imagen"]
            ancho, alto = medidas_imagen(img)
            partes.append(
                "<figure>\n"
                f'<img src="{attr(raiz + "assets/img/" + paso["imagen"])}" alt="{attr(paso["alt"][lang])}" width="{ancho}" height="{alto}" loading="lazy">\n'
                f'<figcaption>{esc(paso["pie"][lang])}</figcaption>\n'
                "</figure>"
            )
        partes.append("</li>")
        pasos.append("\n".join(partes))

    enlaces = [f'<li><a href="{attr(sitio["repo"] + "/tree/main/" + p["carpeta"])}">{esc(ui["ver_codigo"][lang])}</a></li>']
    if p.get("tablero_pdf"):
        enlaces.append(f'<li><a href="{attr(sitio["repo"] + "/blob/main/" + p["tablero_pdf"])}">{esc(ui["tablero_pdf"][lang])}</a></li>')

    contenido = plantilla("relato.html").substitute(
        inicio=attr(relativa(ruta, ruta_inicio(lang))),
        volver=esc(ui["volver"][lang]),
        titulo=esc(p["titulo"][lang]),
        etiqueta_pregunta=esc(ui[p["tipo"]][lang]),
        pregunta=esc(p["pregunta"][lang]),
        etiqueta_anio=esc(ui["anio"][lang]),
        anio=esc(p["anio"]),
        etiqueta_stack=esc(ui["stack"][lang]),
        stack=esc(p["stack"][lang]),
        que_hice=esc(ui["que_hice"][lang]),
        pasos="\n".join(pasos),
        que_encontre=esc(ui["que_encontre"][lang]),
        encontre="\n".join(f"<p>{esc(x[lang])}</p>" for x in p["encontre"]),
        distinto_titulo=esc(ui["distinto"][lang]),
        distinto="\n".join(f"<li>{esc(x[lang])}</li>" for x in p["distinto"]),
        enlaces="\n".join(enlaces),
    )
    otro = "es" if lang == "en" else "en"
    return pagina(plantilla("base.html"), ui, sitio, lang, ruta, ruta_relato(otro, p["slug"]),
                  f'{p.get("titulo_corto", p["titulo"])[lang]} · Diego Robledo', p["pregunta"][lang], contenido)


def escribir(ruta: str, texto: str) -> None:
    destino = DOCS / ruta
    destino.parent.mkdir(parents=True, exist_ok=True)
    with open(destino, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto.rstrip("\n") + "\n")


def copiar_assets() -> None:
    for origen in sorted(ASSETS.rglob("*")):
        if origen.is_file():
            destino = DOCS / "assets" / origen.relative_to(ASSETS)
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(origen, destino)


def main() -> None:
    textos = json.loads((CONTENT / "textos.json").read_text(encoding="utf-8"))
    proyectos = json.loads((CONTENT / "proyectos.json").read_text(encoding="utf-8"))["proyectos"]

    if DOCS.exists():
        shutil.rmtree(DOCS)
    DOCS.mkdir()
    (DOCS / ".nojekyll").write_bytes(b"")
    copiar_assets()

    for lang in IDIOMAS:
        escribir(ruta_inicio(lang), construir_inicio(textos, proyectos, lang))
        for p in proyectos:
            escribir(ruta_relato(lang, p["slug"]), construir_relato(textos, p, lang))

    e = textos["error404"]
    escribir("404.html", plantilla("404.html").substitute(
        titulo=esc(e["titulo"]), texto_es=esc(e["texto_es"]), texto_en=esc(e["texto_en"]),
        ir_es=esc(e["ir_es"]), ir_en=esc(e["ir_en"])))

    total = sum(1 for x in DOCS.rglob("*") if x.is_file())
    print(f"docs/ generado: {total} archivos")


if __name__ == "__main__":
    main()
