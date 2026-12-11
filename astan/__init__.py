"""ASTAN: an independent, local-first Persian architecture studio concept."""
from hashlib import sha256
from pathlib import Path
import mimetypes
import os
import re
from dotenv import load_dotenv
from flask import Flask, abort, render_template, request, Response, url_for, g, send_from_directory
from . import store


def create_app(test_config=None):
    mimetypes.add_type('text/javascript', '.mjs')
    project_root=Path(__file__).resolve().parent.parent
    load_dotenv(project_root/'.env',override=False)
    app = Flask(__name__,instance_path=str(project_root/'instance'))
    app.config.update(TEMPLATES_AUTO_RELOAD=True, SESSION_COOKIE_SECURE=os.environ.get('ARCHITECTURE_ENV')=='production')
    if test_config: app.config.update(test_config)
    store.init_app(app)
    from .admin import init_app as init_admin
    init_admin(app)
    app.jinja_env.filters['fa'] = lambda value: str(value).translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))
    fingerprints = {}
    app.jinja_env.filters['paragraphs'] = lambda value: str(value).replace('\\n','\n').split('\n')

    def catalog():
        if 'astan_catalog' not in g:
            g.astan_catalog = dict(projects=store.items('project'),services=store.items('service'),articles=store.items('article'),features=store.items('feature'),faqs=store.meta('faqs',[]),site=store.SETTINGS|store.meta('settings',{}))
        return g.astan_catalog

    @app.template_global()
    def asset(filename):
        path = Path(app.static_folder) / filename
        if path.is_file():
            stamp = path.stat().st_mtime_ns
            if fingerprints.get(filename, (None,))[0] != stamp:
                fingerprints[filename] = (stamp, sha256(path.read_bytes()).hexdigest()[:12])
            return url_for('static', filename=filename, v=fingerprints[filename][1])
        return url_for('static', filename=filename)

    @app.template_global()
    def image_url(stem, width=1600):
        if re.fullmatch(r'upload-[a-f0-9]{32}',str(stem)):
            return url_for('media_file',filename=stem+'-'+str(width)+'.webp')
        return asset('images/'+str(stem)+'-'+str(width)+'.webp')

    @app.template_global()
    def project_url(slug):
        return url_for('project',slug=slug) if any(p['slug']==slug for p in catalog()['projects']) else url_for('projects_page')

    @app.get('/media/<filename>')
    def media_file(filename):
        if not re.fullmatch(r'upload-[a-f0-9]{32}-(?:640|1600)\.webp',filename): abort(404)
        return send_from_directory(app.config['ASTAN_MEDIA'],filename,max_age=31536000)

    @app.template_global()
    def image_alt(stem,fallback):
        if 'astan_image_details' not in g: g.astan_image_details=store.meta('image_details',{})
        return g.astan_image_details.get(stem,{}).get('alt') or fallback

    @app.template_global()
    def image_caption(stem,fallback):
        if 'astan_image_details' not in g: g.astan_image_details=store.meta('image_details',{})
        return g.astan_image_details.get(stem,{}).get('caption') or fallback

    from .workspace import public_path
    app.add_template_global(public_path)

    @app.context_processor
    def common():
        return catalog()

    def page(template, title, description, **values):
        managed=store.get_item('page',request.endpoint)
        if managed and managed.get('custom'):
            template='managed.html';title=managed['title'];description=managed['intro'];values['managed']=managed
        seo=values.get('item') or managed or {}
        values.update(meta_title=seo.get('seo_title') or title,meta_description=seo.get('seo_description') or description)
        return render_template(template, title=title, description=description, canonical=url_for(request.endpoint, **(request.view_args or {}), _external=True), **values)

    @app.get('/')
    def home():
        return page('home.html','معماری برای زندگی',f'{catalog()["site"]["brand"]}؛ گفت‌وگویی میان خانه ایرانی، نور، بافت و زندگی امروز.',active='home')

    @app.get('/projects/')
    def projects_page():
        return page('projects.html','پروژه‌ها و مطالعات طراحی','روایت خانه‌ها، حیاط‌ها و فضاهایی با نگاه معاصر ایرانی.',active='projects')

    @app.get('/projects/<slug>/')
    def project(slug):
        item=next((p for p in catalog()['projects'] if p['slug']==slug),None)
        if item is None: abort(404)
        return page('project.html',item['title'],item['intro'],active='projects',item=item,related=[p for p in catalog()['projects'] if p['slug']!=slug][:2])

    @app.get('/services/')
    def services_page():
        return page('services.html','از ایده تا حس خانه',f'طراحی معماری، طراحی داخلی، بازآفرینی و مطالعات فضا در {catalog()["site"]["brand"]}.',active='services')

    @app.get('/services/<slug>/')
    def service(slug):
        item=next((s for s in catalog()['services'] if s['slug']==slug),None)
        if item is None: abort(404)
        return page('service.html',item['title'],item['intro'],active='services',item=item)

    @app.get('/journal/')
    def journal():
        return page('journal.html','مجله؛ یادداشت‌هایی برای بهتر زیستن','درباره رنگ لاجوردی، نور، خانه ایرانی، مصالح و بازخوانی فضاهای آشنا.',active='journal')

    @app.get('/journal/<slug>/')
    def article(slug):
        item=next((a for a in catalog()['articles'] if a['slug']==slug),None)
        if item is None: abort(404)
        return page('article.html',item['title'],item['intro'],active='journal',item=item,related=[a for a in catalog()['articles'] if a['slug']!=slug][:3])

    @app.get('/about/')
    def about():
        return page('about.html','میان ریشه و امروز',f'نگاه {catalog()["site"]["brand"]} به معماری: دقت در زندگی روزمره، شناخت زمینه و جسارت در سادگی.',active='about')

    @app.get('/approach/')
    def approach():
        return page('approach.html','مسیر همکاری','از شنیدن قصه شما تا شکل گرفتن یک روایت روشن برای فضا.',active='services')

    @app.get('/faq/')
    def faq():
        return page('faq.html','پرسش‌های شما، پیش از شروع','پاسخ پرسش‌های رایج درباره خدمات، فرایند طراحی و آماده شدن برای گفت‌وگوی اول.',active='faq')

    @app.get('/contact/')
    def contact():
        chosen=request.args.get('service','')
        if chosen not in {s['slug'] for s in catalog()['services']}: chosen=''
        return page('contact.html','از خانه‌ای که در ذهن دارید بگویید','یک پیش‌نویس روشن برای اولین گفت‌وگوی معماری آماده کنید.',active='contact',chosen=chosen)

    @app.get('/privacy/')
    def privacy():
        return page('privacy.html','حریم خصوصی','اطلاعاتی که در این تجربه محلی وارد می‌کنید چگونه نگهداری می‌شوند.',active='privacy')

    @app.get('/search/')
    def search():
        from .workspace import normalized
        q=request.args.get('q','').strip()[:100]
        results=[]
        for kind in ['project','article','service','page']:
            for item in store.items(kind):
                text=' '.join(str(item.get(key,'')) for key in ['title','intro','body','category','materials'])
                if q and normalized(q) in normalized(text): results.append(dict(item,kind=kind))
        return page('search.html','جست‌وجو',f'کشف پروژه‌ها، راهنماها و یادداشت‌های {catalog()["site"]["brand"]}.',active='search',q=q,results=results[:50],labels={'project':'مطالعه طراحی','article':'مجله','service':'خدمات','page':'راهنما و روایت'})

    @app.get('/resources/project-checklist.txt')
    def project_checklist():
        text=f'{catalog()["site"]["brand"]} | چک‌لیست گفت‌وگوی اول\n\n۱. شهر و موقعیت پروژه\n۲. مساحت تقریبی و وضعیت ملک\n۳. کاربران فضا و ریتم یک روز معمولی\n۴. سه اولویت اصلی\n۵. چیزهایی که می‌خواهید حفظ شوند\n۶. عکس‌ها و نقشه موجود\n۷. تصویرهای مرجع، همراه با دلیل انتخاب\n۸. پرسش‌ها و اطلاعات نامشخص\n\nاین چک‌لیست برای آماده شدن است؛ بررسی تخصصی هر پروژه جداگانه انجام می‌شود.'
        return Response(text,mimetype='text/plain',headers={'Content-Disposition':'attachment; filename=astan-project-checklist.txt'})

    def editorial(path):
        item=next((item for item in store.items('page') if (item.get('path') or '/pages/'+item['slug']+'/')==path),None)
        if not item: abort(404)
        children=[child for child in store.items('page') if child.get('parent')==item['slug']]
        return render_template('editorial.html',managed=item,children=children,title=item['title'],description=item['intro'],meta_title=item.get('seo_title') or item['title'],meta_description=item.get('seo_description') or item['intro'],active='explore',canonical=request.base_url)

    @app.get('/<section>/',strict_slashes=False)
    def editorial_index(section):
        return editorial('/'+section+'/')

    @app.get('/<section>/<slug>/',strict_slashes=False)
    def editorial_detail(section,slug):
        return editorial('/'+section+'/'+slug+'/')

    @app.get('/robots.txt')
    def robots():
        return Response('User-agent: *\nDisallow: /\n',mimetype='text/plain')

    @app.errorhandler(404)
    def missing(error):
        return render_template('404.html',title='این مسیر هنوز ساخته نشده',description='صفحه مورد نظر پیدا نشد.',active=''),404

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['X-Robots-Tag']='noindex, follow'
        response.headers['Referrer-Policy']='strict-origin-when-cross-origin'
        form_policy="'self'" if request.endpoint and (request.endpoint.startswith('admin.') or request.endpoint=='search') else "'none'"
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action "+form_policy+"; frame-ancestors 'none'"
        if response.mimetype=='text/html': response.headers['Cache-Control']='no-store'
        return response
    return app
