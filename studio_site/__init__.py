"""Public website for KhatStudio."""
from contextlib import closing
from datetime import datetime, timezone
from hmac import compare_digest
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring
import json
import re
import secrets
import sqlite3

from flask import Flask, abort, g, has_request_context, redirect, render_template, request, send_from_directory, session, url_for
from jinja2 import pass_context

from astan.content import PROJECTS, SERVICES
from .enquiry_followup import FOLLOWUP_DEFAULTS
from .faq import FAQ_GROUPS, DEFAULT_FAQS, localized_faqs

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent

BRAND = 'آتلیه معماری خط'
LANGUAGES = {'fa': 'فارسی', 'en': 'English', 'fr': 'Français', 'it': 'Italiano'}
STUDIO_CONTACT = {'tel': '+989120986887', 'number': '۰۹۱۲ ۰۹۸ ۶۸۸۷', 'name': 'سجاد زارع'}
OFFICE_ADDRESS = 'تهران، خیابان پاسداران، بین دشتستان پنجم و ششم، پلاک ۵۶'
OFFICE_PHONES = (('+982122858883', '۰۲۱ ۲۲۸۵ ۸۸۸۳'), ('+982122858884', '۰۲۱ ۲۲۸۵ ۸۸۸۴'))
OFFICE_LOCATION = 'https://www.google.com/maps?q=35.75853729248047%2C51.45326614379883&z=17'
STUDIO_FONT_ASSETS = {
    'fonts/peyda-vf.woff2', 'fonts/vazir.css', 'fonts/Vazir-Regular.woff2',
    'fonts/Vazir-Medium.woff2', 'fonts/Vazir-Bold.woff2', 'fonts/NotoNastaliq-Khat.woff2',
}

app = Flask(__name__, static_url_path='/studio-static')
app.config.update(MAX_CONTENT_LENGTH=16_384, SESSION_COOKIE_SECURE=True,
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
                  SESSION_COOKIE_NAME='khatstudio_public', SHOW_LANDING_MENU_PREVIEWS=True)
PROJECT_STUDIES = {project['slug']: project for project in PROJECTS}
BLUE_HOUSE = PROJECT_STUDIES['house-of-blue']
JOURNAL = {
    article['slug']: article
    for filename in ('journal.json', 'journal-guides.json')
    for article in json.loads((ROOT / 'content' / filename).read_text(encoding='utf-8'))
}
STUDIO_PROJECTS = {
    project['slug']: project
    for project in json.loads((ROOT / 'content' / 'portfolio.json').read_text(encoding='utf-8'))
}
GARDEN_STUDY = {
    'image': 'olive-courtyard.webp', 'title': 'حیاط زیتونی', 'materials': 'مطالعه مفهومی · کاشی سبز، سنگ روشن',
}
CLAY_STUDY = {
    'image': 'rose-clay-arch.webp', 'title': 'قوس خاکی', 'materials': 'مطالعه مفهومی · آجر، اندود گلی',
}
GALLERY_STUDIES = (
    BLUE_HOUSE, GARDEN_STUDY, PROJECT_STUDIES['mist-villa'], CLAY_STUDY,
    PROJECT_STUDIES['threshold-house'], PROJECT_STUDIES['light-workspace'],
    PROJECT_STUDIES['pomegranate-courtyard'],
    dict(PROJECT_STUDIES['material-dialogue'], gallery_asset='gallery/material-courtyard.webp'),
)
STUDIO_SERVICES = json.loads((ROOT / 'content' / 'services.json').read_text(encoding='utf-8'))
STUDIO_SERVICE_NAMES = {service['slug']: service['title'] for service in STUDIO_SERVICES}
SERVICE_NAMES = {**{service['slug']: service['title'] for service in SERVICES}, **STUDIO_SERVICE_NAMES}
PROJECT_CATEGORY_NAMES = {
    'interiors': 'داخلی', 'facade': 'نما', 'landscape': 'فضای سبز', 'villa': 'ویلایی', 'floor-plan': 'پلان',
}
LANDING_MENU_VARIANTS = {'transparent', 'fade', 'glass', 'ivory', 'sage', 'graphite'}
DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
FORM_FIELDS = ('name', 'contact', 'service', 'message')
TRANSLATIONS = {
    language: json.loads((ROOT / 'content' / f'translations-{language}.json').read_text(encoding='utf-8'))
    for language in LANGUAGES if language != 'fa'
}
for filename in ('interface.json', 'journal-guides-translations.json'):
    for source, translations in json.loads((ROOT / 'content' / filename).read_text(encoding='utf-8')).items():
        for language, translation in zip(TRANSLATIONS, translations, strict=True):
            TRANSLATIONS[language][source] = translation


@app.before_request
def set_language():
    requested = request.args.get('lang', 'fa')
    g.locale = requested if requested in LANGUAGES else 'fa'


@app.url_defaults
def keep_language(endpoint, values):
    if has_request_context() and endpoint not in {'static', 'studio_asset'} and g.get('locale', 'fa') != 'fa':
        values.setdefault('lang', g.locale)


def language_url(language):
    values = {key: request.args[key] for key in ('page', 'size', 'tools', 'service', 'category') if key in request.args}
    values.update(request.view_args or {})
    values['lang'] = language if language != 'fa' else None
    return url_for(request.endpoint or 'preview_home', **values)


def translate(value):
    locale = g.get('locale', 'fa')
    if locale == 'fa' or type(value) is not str:
        return value
    return TRANSLATIONS.get(locale, {}).get(value, value.translate(DIGITS))


@app.template_filter('tr')
@pass_context
def translate_in_template(context, value):
    return translate(value)


def new_enquiry():
    return session.setdefault('csrf', secrets.token_urlsafe(32)), secrets.token_hex(16)


@app.context_processor
def branding():
    locale = g.get('locale', 'fa')
    return {'brand': translate(BRAND), 'featured': BLUE_HOUSE, 'service_names': SERVICE_NAMES,
            'new_enquiry': new_enquiry, 'locale': locale, 'direction': 'rtl' if locale == 'fa' else 'ltr',
            'languages': LANGUAGES, 'language_url': language_url,
            'studio_projects': STUDIO_PROJECTS.values(), 'studio_projects_by_slug': STUDIO_PROJECTS,
            'studio_services': STUDIO_SERVICES, 'studio_service_names': STUDIO_SERVICE_NAMES,
            'project_category_names': PROJECT_CATEGORY_NAMES,
            'studio_contact': STUDIO_CONTACT, 'office_address': OFFICE_ADDRESS,
            'office_phones': OFFICE_PHONES, 'office_location': OFFICE_LOCATION}


@app.after_request
def public_headers(response):
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    if request.endpoint in {'preview_thanks', 'consultation_thanks', 'preview_service_cards', 'preview_landing_menu'} or response.status_code >= 400:
        response.headers['X-Robots-Tag'] = 'noindex, nofollow'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; style-src 'self'; img-src 'self'; script-src 'self'; "
        "font-src 'self'; object-src 'none'; frame-ancestors 'none'; "
        "form-action 'self'; base-uri 'none'"
    )
    if response.mimetype == 'text/html':
        response.headers['Content-Security-Policy'] += '; frame-src https://www.google.com'
        response.headers['Cache-Control'] = 'no-store'
    return response


@app.get('/studio-assets/<path:filename>')
def studio_asset(filename):
    if filename not in STUDIO_FONT_ASSETS and not (filename.startswith('images/') and filename.endswith('.webp')):
        abort(404)
    return send_from_directory(PROJECT_ROOT / 'astan' / 'static', filename, max_age=3600)


@app.get('/robots.txt')
def robots():
    rules = ('User-agent: *\nDisallow: /admin/\nDisallow: /preview/\nDisallow: /support-chat/\n'
             'Disallow: /contact/thanks/\nDisallow: /consultation/thanks/\n')
    return app.response_class(rules + f'Sitemap: {url_for("sitemap", lang=None, _external=True)}\n', mimetype='text/plain')


@app.get('/sitemap.xml')
def sitemap():
    urls = Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    endpoints = [(endpoint, {}) for endpoint in (
        'preview_home', 'preview_portfolio', 'preview_journal', 'studio_about', 'studio_faq',
        'preview_contact', 'preview_consultation', 'privacy',
    )]
    endpoints.extend(('preview_portfolio_project', {'slug': slug}) for slug in (*STUDIO_PROJECTS, *PROJECT_STUDIES))
    endpoints.extend(('preview_article', {'slug': article['slug']}) for article in journal_items())
    for endpoint, values in endpoints:
        SubElement(SubElement(urls, 'url'), 'loc').text = url_for(endpoint, **values, lang=None, _external=True)
    return app.response_class(tostring(urls, encoding='utf-8', xml_declaration=True), mimetype='application/xml')


@app.get('/')
@app.get('/preview/service-cards/', endpoint='preview_service_cards')
@app.get('/preview/menu/<variant>/', endpoint='preview_landing_menu')
def preview_home(variant=None):
    if request.endpoint == 'preview_service_cards' and not app.config.get('SHOW_SERVICE_CARD_PREVIEW', False):
        abort(404)
    if variant is not None and (not app.config.get('SHOW_LANDING_MENU_PREVIEWS') or variant not in LANDING_MENU_VARIANTS):
        abort(404)
    return render_template('home.html', current='home', gallery=GALLERY_STUDIES,
                           articles=journal_items()[:2], menu_preview=variant)


@app.get('/preview/')
def legacy_preview_home():
    return redirect(url_for('preview_home'), code=308)


@app.get('/projects/')
def preview_portfolio():
    return render_template('portfolio.html', current='portfolio')


@app.get('/projects/<slug>/')
def preview_portfolio_project(slug):
    project = STUDIO_PROJECTS.get(slug)
    if project is None:
        study = PROJECT_STUDIES.get(slug)
        if study is None:
            abort(404)
        return render_template('project.html', current='project', project=study)
    related = (item for key, item in STUDIO_PROJECTS.items() if key != slug)
    photos = sorted(project['gallery'], key=lambda photo: photo['file'] != project['cover']['file'])
    detail = next((photo for photo in photos if photo.get('design_caption')), None)
    if detail and photos.index(detail) > 2:
        photos.remove(detail)
        photos.insert(2, detail)
    photo_count = str(len(photos))
    if g.locale == 'fa':
        photo_count = photo_count.translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))
    return render_template('portfolio_project.html', current='portfolio', project=project, related=related,
                           photos=photos, detail=detail, photo_count=photo_count)


def journal_items():
    provider = app.config.get('JOURNAL_PROVIDER')
    return [*(provider() if provider else ()), *JOURNAL.values()]


@app.get('/journal/')
def preview_journal():
    articles = journal_items()
    categories = tuple(dict.fromkeys(article['category'] for article in articles if article['category']))
    category = request.args.get('category')
    if category in categories:
        articles = [article for article in articles if article['category'] == category]
    else:
        category = None
    return render_template('journal.html', current='journal', articles=articles, categories=categories, category=category)


@app.get('/journal/<slug>/')
def preview_article(slug):
    article = JOURNAL.get(slug)
    if article is None:
        abort(404)
    related = [JOURNAL[key] for key in article.get('related', ())]
    if not related:
        related = [item for item in JOURNAL.values() if slug in item.get('related', ())][:2]
    projects = STUDIO_PROJECTS | PROJECT_STUDIES
    return render_template('journal_article.html', current='journal', article=article,
                           project=projects[article['project']], related=related)


@app.get('/about/')
def studio_about():
    return render_template('studio_about.html', current='about')


@app.get('/faq/')
def studio_faq():
    read_faqs = app.config.get('FAQ_PROVIDER')
    records = read_faqs() if read_faqs else DEFAULT_FAQS
    groups = localized_faqs(records, g.locale)
    return render_template('studio_faq.html', current='faq', groups=groups, titles=FAQ_GROUPS)


@app.get('/preview/projects/<slug>/')
def legacy_project(slug):
    if slug not in PROJECT_STUDIES:
        abort(404)
    return redirect(url_for('preview_portfolio_project', slug=slug), code=308)


def valid_contact(value):
    if re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value):
        return True
    number = re.sub(r'[\s()-]', '', value.translate(DIGITS))
    return bool(re.fullmatch(r'(?:0|\+98|0098)9[0-9]{9}', number))


@app.route('/contact/', methods=['GET', 'POST'])
@app.route('/consultation/', methods=['GET', 'POST'], endpoint='preview_consultation')
def preview_contact():
    dedicated = request.endpoint == 'preview_consultation'
    csrf, next_submission = new_enquiry()
    errors = {}
    if request.method == 'GET':
        values = {'service': request.args.get('service', '')}
        submission = next_submission
    else:
        wants_json = request.accept_mimetypes.best == 'application/json'
        values = {field: request.form.get(field, '').strip() for field in FORM_FIELDS}
        submission = request.form.get('submission', '')
        sent_csrf = request.form.get('csrf', '')
        if not compare_digest(sent_csrf.encode(), csrf.encode()) or not re.fullmatch(r'[a-f0-9]{32}', submission):
            abort(400)
        if not 2 <= len(values['name']) <= 100:
            errors['name'] = translate('نام را بین ۲ تا ۱۰۰ نویسه وارد کنید.')
        if len(values['contact']) > 160 or not valid_contact(values['contact']):
            errors['contact'] = translate('یک شماره همراه ایران یا نشانی ایمیل معتبر وارد کنید.')
        if values['service'] not in SERVICE_NAMES:
            errors['service'] = translate('یکی از خدمات را انتخاب کنید.')
        if not 10 <= len(values['message']) <= 1000:
            errors['message'] = translate('خلاصه پروژه را بین ۱۰ تا ۱۰۰۰ نویسه بنویسید.')
        if not errors:
            reference = record_enquiry(submission, values)
            session['reference'] = reference
            if wants_json:
                return {'reference': reference, 'submission': next_submission}
            return redirect(url_for('consultation_thanks' if dedicated else 'preview_thanks'), code=303)
        if wants_json:
            return {'errors': errors}, 422
    form = dict(csrf=csrf, values=values, errors=errors, submission=submission)
    status = 422 if errors else 200
    if dedicated:
        return render_template('consultation_page.html', current='consultation', **form), status
    return render_template('contact.html', current='contact', **form), status


def open_enquiries(path):
    database = sqlite3.connect(path)
    database.row_factory = sqlite3.Row
    try:
        database.execute('''CREATE TABLE IF NOT EXISTS enquiries (
            submission TEXT PRIMARY KEY, reference TEXT NOT NULL, created TEXT NOT NULL,
            name TEXT NOT NULL, contact TEXT NOT NULL, service TEXT NOT NULL, message TEXT NOT NULL
        )''')
    except Exception:
        database.close()
        raise
    return database


def record_enquiry(submission, values):
    with closing(open_enquiries(app.config['ENQUIRIES_DATABASE'])) as database, database:
        database.execute('INSERT OR IGNORE INTO enquiries VALUES (?, ?, ?, ?, ?, ?, ?)',
                         (submission, secrets.token_hex(5).upper(), datetime.now(timezone.utc).isoformat(),
                          *(values[field] for field in FORM_FIELDS)))
        return database.execute('SELECT reference FROM enquiries WHERE submission=?', (submission,)).fetchone()[0]


@app.get('/contact/thanks/')
@app.get('/consultation/thanks/', endpoint='consultation_thanks')
def preview_thanks():
    dedicated = request.endpoint == 'consultation_thanks'
    enquiry_endpoint = 'preview_consultation' if dedicated else 'preview_contact'
    reference = session.get('reference')
    if reference is None:
        return redirect(url_for(enquiry_endpoint))
    provider = app.config.get('CONSULTATION_FOLLOWUP_PROVIDER')
    overrides = provider() if provider else {}
    followup = FOLLOWUP_DEFAULTS[g.locale] | overrides.get(g.locale, {})
    return render_template('thanks.html', current='consultation' if dedicated else 'contact',
                           reference=reference, followup=followup)


@app.route('/preview/contact/', methods=['GET', 'POST'])
@app.get('/preview/contact/thanks/')
def legacy_contact():
    values = {'service': request.args['service']} if 'service' in request.args else {}
    return redirect(url_for('preview_contact', **values), code=308)




@app.get('/privacy/')
def privacy():
    return render_template('privacy.html')
