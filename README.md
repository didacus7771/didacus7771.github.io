# didacus7771.github.io

Personal portfolio site of Diego Robledo, data analyst. It is a static, bilingual site (English at `/`, Spanish at `/es/`) with a home page and one story page per project. No JavaScript frameworks, no third-party services, no cookies and no analytics.

*Sitio personal de Diego Robledo, analista de datos. Sitio estático y bilingüe (inglés en `/`, español en `/es/`), con una página de inicio y una página de relato por proyecto.*

## How it is built

`build.py` generates the published site in `docs/` from the content and the templates. It only uses the Python standard library (tested with Python 3.12).

```
python build.py
```

Two consecutive runs produce identical files. GitHub Pages serves the site from the `main` branch, `/docs` folder.

To preview it locally:

```
python -m http.server 8000 -d docs
```

and open <http://localhost:8000>.

## Where things are

| Path | Contents |
|---|---|
| `content/textos.json` | All page texts (home, labels, Tableau dashboards), each with an `es` and an `en` key |
| `content/proyectos.json` | Each project: slug, question, stack, steps with images, captions and alt text, results and links |
| `templates/` | HTML templates (`base.html`, `inicio.html`, `relato.html`, `404.html`) |
| `assets/css/site.css` | Styles (system fonts, no remote fonts) |
| `assets/img/<project>/` | Screenshots, resized to 1600 px wide at most and saved without metadata |
| `docs/` | Generated site (do not edit by hand) |

Screenshots that showed credentials were transcribed as code blocks with the sensitive values hidden, or covered with an opaque rectangle. The contact email is not written in the HTML: a small inline script shows it when the visitor clicks the button.

## License

Code: MIT (see `LICENSE`). Texts and images: © Diego Robledo.
