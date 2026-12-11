# KhatStudio

KhatStudio is the website and editorial CMS for Khat Architecture Atelier in Tehran. The site brings together the studio’s portfolio, its architecture journal, and a way for prospective clients to start a conversation about a project.

[Visit the live website](https://khatoffice.ir/)

![English homepage with an Iranian courtyard and the studio’s introduction](docs/screenshots/home.jpg)

## Website

- **Portfolio and services** — Browse interiors, façades, landscapes, villas, and floor plans. Project pages combine photography, plans, location, and material details, with conceptual studies labeled separately in the portfolio.
- **Architecture journal** — Read articles about design, renovation, and the practical decisions that go into planning a project.
- **Consultations and support** — Submit a brief and receive a reference code. The support icon appears after ten seconds on interior pages and opens on click.
- **Four languages** — The public interface supports Persian, English, French, and Italian, with right-to-left layouts for Persian.
- **Editorial workspace** — Manage articles, FAQs, consultation requests, and support conversations. The CMS also provides media management, revisions, scheduling, and previews.

## Screenshots

| Atelier services | Project categories |
| --- | --- |
| ![Illustrated architecture service cards](docs/screenshots/services.jpg) | ![Persian project categories with architectural sketches](docs/screenshots/project-categories.jpg) |
| **Portfolio** | **Tehranpars project** |
| ![Portfolio index with architecture photographs and category controls](docs/screenshots/portfolio.jpg) | ![Tehranpars project detail and image gallery](docs/screenshots/project-detail.jpg) |
| **Architecture journal** | **FAQ** |
| ![Architecture journal with illustrated article cards](docs/screenshots/journal.jpg) | ![Frequently asked questions and a courtyard illustration](docs/screenshots/faq.jpg) |

### Consultation and mobile layouts

![English consultation request page with the project brief form](docs/screenshots/consultation.jpg)

| Persian homepage | Persian consultation |
| --- | --- |
| <img src="docs/screenshots/home-mobile.jpg" width="300" alt="Persian homepage at mobile width"> | <img src="docs/screenshots/consultation-mobile.jpg" width="300" alt="Persian consultation form at mobile width"> |

## Run locally

KhatStudio uses Python 3.11 or newer, Flask, Jinja, SQLite, and Waitress. The frontend uses CSS and JavaScript with no build step.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m waitress --listen=127.0.0.1:8030 studio_wsgi:application
```

Open the [local website](http://127.0.0.1:8030/) or the [editorial workspace](http://127.0.0.1:8030/admin/). On macOS or Linux, use `.venv/bin/python` in the same commands. `studio_wsgi:application` serves both the public site and the admin workspace.

For CMS access on a fresh instance, copy `.env.example` to `.env` and set `ARCHITECTURE_ADMIN_PASSWORD` to a unique password before the first launch. Sign in as `admin`. The initialization setting only applies when the database is first created. You can remove the password from `.env` after initialization. The default private data directory is `instance/`.

## Source layout

| Path | Contents |
| --- | --- |
| `studio_site/` | Public routes, translations, templates, portfolio content, and assets |
| `astan/` | Editorial CMS, content storage, and admin interface |
| `studio_wsgi.py` | WSGI entry point for the public site and CMS |
| `tests/` | Python integration tests and JavaScript model tests |

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
node --test tests/astan-model.test.mjs
```
