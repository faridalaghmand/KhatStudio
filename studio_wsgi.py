"""Passenger entry point for the public design and the existing CMS."""
from contextlib import closing
from hmac import digest
from pathlib import Path

from flask import flash, redirect, render_template, request, url_for
from jinja2 import ChoiceLoader, FileSystemLoader

from astan import store
from astan.admin import KINDS, csrf, protected
from astan.collections import ARTICLES as EXTRA_ARTICLES
from astan.content import ARTICLES as DEMO_ARTICLES
from studio_site import JOURNAL, LANGUAGES, PROJECT_STUDIES, SERVICE_NAMES, STUDIO_PROJECTS, app, open_enquiries, translate
from studio_site.enquiry_followup import FOLLOWUP_DEFAULTS, FOLLOWUP_FIELDS, REPLY_WINDOW_EXAMPLES
from studio_site.faq import manage_faqs, read_faqs
from studio_site.support import install as install_support
from wsgi import application as cms


app.config['SECRET_KEY'] = digest(cms.secret_key.encode(), b'khatstudio-public', 'sha256')
data_directory = Path(cms.config['ASTAN_DATA_DIR'])
app.config['ENQUIRIES_DATABASE'] = data_directory / 'consultations.sqlite3'

studio_directory = Path(__file__).resolve().parent / 'studio_site'

cms.jinja_loader = ChoiceLoader([
    FileSystemLoader(studio_directory / 'workspace_templates'),
    cms.jinja_loader,
    FileSystemLoader(studio_directory / 'templates'),
])
cms.add_template_filter(translate, 'tr')
cms.config['STUDIO_CONSULTATIONS'] = True
install_support(app, cms, data_directory)
cms.view_functions['admin.faqs'] = protected(manage_faqs)


def public_faqs():
    with cms.app_context():
        return read_faqs()


app.config['FAQ_PROVIDER'] = public_faqs


def consultation_followup():
    with cms.app_context():
        return store.meta('consultation_followup', {})


app.config['CONSULTATION_FOLLOWUP_PROVIDER'] = consultation_followup


legacy_article_slugs = {item['slug'] for item in (*DEMO_ARTICLES, *EXTRA_ARTICLES)}


def published_journal_articles():
    with cms.app_context():
        articles = [item for item in store.items('article')
                    if item['slug'] not in legacy_article_slugs and item['slug'] not in JOURNAL]
        descriptions = store.meta('image_details', {}) if articles else {}
    urls = cms.url_map.bind_to_environ(request.environ)
    for item in sorted(articles, key=lambda item: item['publish_at'] or item['updated'], reverse=True):
        stem = item['image']
        if stem.startswith('upload-'):
            large = urls.build('media_file', {'filename': f'{stem}-1600.webp'})
            small = urls.build('media_file', {'filename': f'{stem}-640.webp'})
        else:
            large = urls.build('static', {'filename': f'images/{stem}-1600.webp'})
            small = urls.build('static', {'filename': f'images/{stem}-640.webp'})
        cover = {'url': large, 'small_url': small, 'small_width': 640, 'width': 1600, 'height': 900,
                 'alt': descriptions.get(stem, {}).get('alt') or item['title']}
        yield {'slug': item['slug'], 'title': item['title'], 'summary': item['intro'],
               'read': item['read'], 'category': item['category'], 'cover': cover, 'persian_only': True}


app.config['JOURNAL_PROVIDER'] = published_journal_articles


@cms.get('/admin/consultations/', endpoint='admin.consultations')
@protected
def consultations():
    path = app.config['ENQUIRIES_DATABASE']
    if not path.exists():
        rows = []
    else:
        with closing(open_enquiries(path)) as database:
            rows = database.execute(
                'SELECT reference, created, name, contact, service, message FROM enquiries '
                'ORDER BY created DESC LIMIT 100 OFFSET ?',
                ((page_number() - 1) * 100,),
            ).fetchall()
    return render_template(
        'consultations.html',
        rows=rows, service_names=SERVICE_NAMES, admin_logged=True, csrf_token=csrf,
        admin_kinds=KINDS, page_number=page_number(),
    )


@cms.route('/admin/consultations/settings/', methods=['GET', 'POST'], endpoint='admin.consultation_settings')
@protected
def consultation_settings():
    errors = {}
    if request.method == 'POST':
        values = {}
        for code in LANGUAGES:
            values[code] = {}
            for field, label, limit in FOLLOWUP_FIELDS:
                value = request.form.get(f'{code}_{field}', '').strip()
                if value:
                    values[code][field] = value
                if len(value) > limit:
                    errors[f'{code}_{field}'] = f'«{label}» باید حداکثر {limit} نویسه باشد.'
        if not errors:
            store.set_meta('consultation_followup', values)
            flash('متن پیگیری درخواست ذخیره شد.')
            return redirect(url_for('admin.consultation_settings'), code=303)
    else:
        values = store.meta('consultation_followup', {})
    return render_template('consultation_settings.html', values=values, languages=LANGUAGES,
                           fields=FOLLOWUP_FIELDS, defaults=FOLLOWUP_DEFAULTS, examples=REPLY_WINDOW_EXAMPLES,
                           errors=errors, error='لطفاً متن‌های مشخص‌شده را کوتاه‌تر کنید.' if errors else ''), 422 if errors else 200


def page_number():
    return min(max(request.args.get('page', 1, type=int), 1), 1_000_000)


public_routes = {
    '/', '/projects', '/projects/', '/journal', '/journal/', '/contact', '/contact/',
    '/contact/thanks', '/contact/thanks/', '/privacy', '/privacy/', '/robots.txt', '/sitemap.xml',
    '/consultation', '/consultation/', '/consultation/thanks', '/consultation/thanks/',
    '/about', '/about/', '/faq', '/faq/',
}
public_prefixes = ('/studio-static/', '/studio-assets/', '/support-chat/')


def application(environ, start_response):
    path = environ.get('PATH_INFO', '')
    if path in public_routes or path.startswith(public_prefixes) or path == '/preview' or path.startswith('/preview/'):
        return app(environ, start_response)
    parts = path.strip('/').split('/')
    if len(parts) == 2:
        section, slug = parts
        if (section == 'projects' and (slug in STUDIO_PROJECTS or slug in PROJECT_STUDIES)
                or section == 'journal' and slug in JOURNAL):
            return app(environ, start_response)
    return cms(environ, start_response)
