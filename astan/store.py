"""Private, independent SQLite content store and uploaded image library."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
from flask import current_app, g
from werkzeug.security import generate_password_hash
from .content import BRAND, PROJECTS, SERVICES, ARTICLES, FAQS

INITIAL_HASH = ''
BUILTINS = ['hero','blue-house','courtyard','villa','material','studio']
SETTINGS = dict(brand=BRAND, tagline='معماریِ ریشه‌دار، زندگیِ امروز.', hero_label=BRAND,
    hero_title='جایی میان ریشه،', hero_accent='روشنایی و زندگی.', hero_intro='خانه فقط چیزی که می‌بینیم نیست. چیزی‌ست که در آن احساس می‌کنیم.',
    hero_image='hero', hero_caption='یک آستان، برای ورود به آرامش.', intro_title='از گذشته الهام می‌گیریم.', intro_accent='برای امروز طراحی می‌کنیم.',
    intro_body=f'{BRAND}، جست‌وجوی تعادلی‌ست میان سادگی معاصر و کیفیتی که از خانه ایرانی می‌شناسیم: نور، حیاط، آستان و حس تعلق.',
    closing_title='خانه‌ای در ذهن دارید؟', closing_accent='بگذارید از آن بگوییم.', footer_text='برای فضاهایی که زندگی در آن‌ها جریان دارد.',
    footer_note='از کیفیت خانه ایرانی الهام می‌گیریم؛ برای زندگی‌ای که امروز در جریان است.')
FEATURES = [dict(slug='courtyard',title='یک حیاط؛ هزار شکلِ زندگی.',eyebrow='حیاط، به زبان امروز',body='سایه آجر، خنکای آب و آسمانی که به خانه نزدیک می‌شود. مطالعه حیاط انار را کشف کنید.',image='courtyard',project='pomegranate-courtyard'),
    dict(slug='interior',title='رنگی آشنا، در فضایی تازه.',eyebrow='طراحی از درون',body='لاجورد در کنار گردو و سنگ روشن؛ روایتی آرام از یک خانه شهری، با جزئیاتی برای زندگی روزمره.',image='blue-house',project='house-of-blue'),
    dict(slug='landscape',title='مرز خانه و منظره را دوباره ببینیم.',eyebrow='زندگی در امتداد طبیعت',body='تراسی برای مکث، پنجره‌ای برای مه و حجمی که به آرامی در زمینه می‌نشیند. به ویلای مه سر بزنید.',image='villa',project='mist-villa')]
PAGES = [dict(slug='about',title='از آستانه، به حس خانه.',intro='میان بیرون و درون، میان حرکت و مکث؛ ما معماری را از همین فاصله‌های پرمعنا می‌خوانیم.',image='studio',body='ریشه داشتن، با رو به آینده بودن منافاتی ندارد.\nالهام گرفتن از خانه ایرانی، برای ما به معنای تکرار جزئیات آن نیست. حیاط، ایوان، سایه و آستان، کیفیت‌هایی برای دوباره فکر کردن‌اند.\n\nزندگی، پیش از تصویر\nفضا را از فعالیت‌ها و عادت‌های آدم‌ها می‌شناسیم؛ زیبایی باید در تجربه روزمره هم ادامه داشته باشد.\n\nدرباره این مجموعه\nپروژه‌ها و تصاویر این مجموعه، مطالعات مفهومی هستند و به عنوان سوابق اجرایی معرفی نمی‌شوند.'),
    dict(slug='approach',title='با هم می‌شنویم. با هم شکل می‌دهیم.',intro='از گفت‌وگوی اول، تا یک روایت روشن برای فضا.',image='studio',body='گفت‌وگو\nنیازها، عادت‌ها، محدودیت‌ها و تصویرهایی را که دوست دارید مرور می‌کنیم.\n\nشناخت زمینه\nنور، رابطه‌ها و امکان‌های موجود را کنار هم می‌گذاریم تا اولویت‌های پروژه روشن شوند.\n\nمقایسه ایده‌ها\nگزینه‌ها را با دیاگرام، چیدمان و مدل مفهومی بررسی می‌کنیم.\n\nتوسعه و جمع‌بندی\nمسیر منتخب در مقیاس دقیق‌تر رنگ، مصالح و ارتباط فضاها توسعه پیدا می‌کند. دامنه ادامه کار و مسئولیت‌ها با توافق روشن می‌شوند.'),
    dict(slug='privacy',title='اطلاعات شما، در اختیار شما.',intro=f'نحوه نگهداری اطلاعات در {BRAND}.',image='material',body='خلاصه پروژه\nفرم تماس یک پیش‌نویس شخصی می‌سازد. اطلاعات آن ارسال نمی‌شود و ذخیره پیش‌نویس تنها در مرورگر شما انجام می‌شود.\n\nدریافت و حذف\nخلاصه را می‌توانید دریافت کنید یا با دکمه پاک کردن پیش‌نویس، از مرورگر حذف کنید.\n\nمدیریت محتوا\nپنل مدیریت از کوکی نشست برای ورود استفاده می‌کند. محتوا و تصاویر مدیر در فضای خصوصی برنامه نگهداری می‌شوند؛ تنها مطالب منتشرشده و تصاویر انتخابی برای بازدیدکنندگان قابل مشاهده‌اند.\n\nتصاویر و حرکت\nتصاویر و قلم از همین سایت بارگیری می‌شوند. ترجیح توقف حرکت در مرورگر نگهداری می‌شود. رهگیر شخص ثالثی در این مجموعه وجود ندارد.')]

def _upgrade_persian_brand(connection):
    settings_row = connection.execute("SELECT value FROM meta WHERE key='settings'").fetchone()
    if settings_row:
        settings = json.loads(settings_row['value'])
        updated_settings = settings.copy()
        for field, old in [('brand', 'آستان'), ('hero_label', 'استودیوی معماری آستان')]:
            if settings.get(field) == old:
                updated_settings[field] = BRAND
        intro = settings.get('intro_body')
        if isinstance(intro, str) and intro.startswith('آستان، جست‌وجوی'):
            updated_settings['intro_body'] = intro.replace('آستان', BRAND, 1)
        if updated_settings != settings:
            connection.execute("UPDATE meta SET value=? WHERE key='settings'",
                               (json.dumps(updated_settings, ensure_ascii=False),))

    faqs_row = connection.execute("SELECT value FROM meta WHERE key='faqs'").fetchone()
    if faqs_row:
        faqs = json.dumps(json.loads(faqs_row['value']), ensure_ascii=False)
        updated_faqs = faqs.replace('آیا آستان فقط با رنگ لاجوردی', f'آیا {BRAND} فقط با رنگ لاجوردی')
        updated_faqs = updated_faqs.replace('زبان طراحی آستان هستند', f'زبان طراحی {BRAND} هستند')
        if updated_faqs != faqs:
            connection.execute("UPDATE meta SET value=? WHERE key='faqs'", (updated_faqs,))

    changes = [
        ('page', 'about', 'از آستان، به حس خانه.', 'از آستانه، به حس خانه.'),
        ('page', 'privacy', 'نحوه نگهداری اطلاعات در آستان.', f'نحوه نگهداری اطلاعات در {BRAND}.'),
        ('page', 'materials-lapis', 'پالت آستان،', f'پالت {BRAND}،'),
        ('page', 'guides-brief', 'فرم آستان یک پیش‌نویس', f'فرم {BRAND} یک پیش‌نویس'),
        ('page', 'studio', 'آستان در این مجموعه، یک هویت مفهومی', f'{BRAND} در این مجموعه، یک هویت مفهومی'),
        ('article', 'three-materials-one-room', 'پالت آستان،', f'پالت {BRAND}،'),
    ]
    for kind, slug, old, new in changes:
        row = connection.execute('SELECT payload FROM content WHERE kind=? AND slug=?', (kind, slug)).fetchone()
        if row:
            payload = json.dumps(json.loads(row['payload']), ensure_ascii=False)
            updated = payload.replace(old, new)
            if updated != payload:
                connection.execute('UPDATE content SET payload=? WHERE kind=? AND slug=?', (updated, kind, slug))

    connection.execute("INSERT INTO meta VALUES ('persian_brand_v1','true')")


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

def db():
    if 'astan_db' not in g:
        g.astan_db = sqlite3.connect(current_app.config['ASTAN_DATABASE'], timeout=10)
        g.astan_db.row_factory = sqlite3.Row
        g.astan_db.execute('PRAGMA foreign_keys=ON')
        g.astan_db.execute('PRAGMA busy_timeout=10000')
    return g.astan_db

def init_app(app):
    project_root=Path(app.instance_path).parent
    configured=app.config.get('ASTAN_DATA_DIR') or os.environ.get('ARCHITECTURE_DATA_DIR')
    root=Path(configured) if configured else Path(app.instance_path)
    if not root.is_absolute(): root=project_root/root
    root=root.resolve()
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    if os.name!='nt': root.chmod(0o700)
    media=root/'media';media.mkdir(exist_ok=True,mode=0o700)
    key=root/'session.key'
    if not key.exists():
        candidate=root/('.session-'+secrets.token_hex(12))
        descriptor=os.open(candidate,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        try:
            with os.fdopen(descriptor,'w') as handle: handle.write(secrets.token_hex(48))
            try: os.link(candidate,key)
            except FileExistsError: pass
        finally: candidate.unlink(missing_ok=True)
    if len(key.read_text().strip())<64: raise RuntimeError('ASTAN session key is incomplete.')
    app.config.update(SECRET_KEY=key.read_text().strip(),ASTAN_DATA_DIR=root,ASTAN_DATABASE=str(root/'content.sqlite3'),ASTAN_MEDIA=media)
    @app.teardown_appcontext
    def close_db(error=None):
        connection=g.pop('astan_db',None)
        if connection is not None: connection.close()
    with app.app_context():
        connection=db()
        connection.executescript('''
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY,value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS content (kind TEXT NOT NULL,slug TEXT NOT NULL,payload TEXT NOT NULL,published INTEGER NOT NULL DEFAULT 1,position INTEGER NOT NULL DEFAULT 0,updated TEXT NOT NULL,PRIMARY KEY(kind,slug));
            CREATE TABLE IF NOT EXISTS content_workflow (kind TEXT NOT NULL,slug TEXT NOT NULL,publish_at TEXT,deleted_at TEXT,archived INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(kind,slug));
            CREATE TABLE IF NOT EXISTS media (stem TEXT PRIMARY KEY,title TEXT NOT NULL,created TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS revisions (id INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL,slug TEXT NOT NULL,snapshot TEXT NOT NULL,created TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS activity (id INTEGER PRIMARY KEY AUTOINCREMENT,action TEXT NOT NULL,kind TEXT NOT NULL,slug TEXT NOT NULL,summary TEXT NOT NULL,created TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,state TEXT NOT NULL DEFAULT 'todo',due TEXT NOT NULL DEFAULT '',created TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS login_attempts (identity TEXT PRIMARY KEY,failures INTEGER NOT NULL,started REAL NOT NULL);
        ''')
        connection.execute('BEGIN IMMEDIATE')
        columns={row['name'] for row in connection.execute('PRAGMA table_info(content)')}
        # Keep the original content schema compatible with the previous release.
        # Import metadata from early local previews without changing production columns.
        if {'publish_at','deleted_at','archived'} <= columns:
            connection.execute('INSERT OR IGNORE INTO content_workflow SELECT kind,slug,publish_at,deleted_at,archived FROM content')
        if connection.execute("SELECT 1 FROM meta WHERE key='seeded'").fetchone() is None:
            for kind,values in [('project',PROJECTS),('service',SERVICES),('article',ARTICLES),('feature',FEATURES),('page',PAGES)]:
                for position,item in enumerate(values):
                    connection.execute('INSERT INTO content (kind,slug,payload,published,position,updated) VALUES (?,?,?,?,?,?)',(kind,item['slug'],json.dumps(item,ensure_ascii=False),1,position,now()))
            initial_password = os.environ.get('ARCHITECTURE_ADMIN_PASSWORD')
            password_hash = generate_password_hash(initial_password) if initial_password else INITIAL_HASH
            for key_name,value in [('settings',SETTINGS),('faqs',FAQS),('password_hash',password_hash),('auth_version',1),('seeded',True)]:
                connection.execute('INSERT INTO meta VALUES (?,?)',(key_name,json.dumps(value,ensure_ascii=False)))
        if connection.execute("SELECT 1 FROM meta WHERE key='pro_collections_v1'").fetchone() is None:
            from .collections import PAGES as EXTRA_PAGES, ARTICLES as EXTRA_ARTICLES
            for kind,records in [('page',EXTRA_PAGES),('article',EXTRA_ARTICLES)]:
                for position,item in enumerate(records):
                    connection.execute('INSERT OR IGNORE INTO content (kind,slug,payload,published,position,updated) VALUES (?,?,?,?,?,?)',(kind,item['slug'],json.dumps(item,ensure_ascii=False),1,position+20,now()))
            connection.execute('INSERT INTO meta VALUES (?,?)',('pro_collections_v1','true'))
        if connection.execute("SELECT 1 FROM meta WHERE key='persian_brand_v1'").fetchone() is None:
            _upgrade_persian_brand(connection)
        connection.commit()
        if os.name!='nt': Path(app.config['ASTAN_DATABASE']).chmod(0o600)

def meta(key,default=None):
    row=db().execute('SELECT value FROM meta WHERE key=?',(key,)).fetchone()
    return json.loads(row['value']) if row else default

def event(action,kind='',slug='',summary='',commit=True):
    db().execute('INSERT INTO activity(action,kind,slug,summary,created) VALUES (?,?,?,?,?)',(action,kind,slug,summary[:400],now()))
    if commit: db().commit()


def set_meta(key,value):
    db().execute('INSERT INTO meta VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,json.dumps(value,ensure_ascii=False)))
    if key in ['settings','faqs','studio_faqs','password_hash']:
        event('settings' if key!='password_hash' else 'security',summary={'settings':'ویرایش هویت و تنظیمات سایت','faqs':'ویرایش پرسش‌های رایج','studio_faqs':'ویرایش پرسش‌های رایج','password_hash':'تغییر رمز عبور مدیریت'}[key],commit=False)
    db().commit()


def status(item):
    if item.get('deleted_at'): return 'trash'
    if item.get('archived'): return 'archived'
    if not item.get('published'): return 'draft'
    if item.get('publish_at'):
        try:
            date=datetime.fromisoformat(item['publish_at'])
            if date.tzinfo is None: date=date.replace(tzinfo=timezone.utc)
            if date>datetime.now(timezone.utc): return 'scheduled'
        except (ValueError,TypeError): return 'draft'
    return 'published'


def items(kind,public=True,include_deleted=False):
    query='SELECT c.kind,c.slug,c.payload,c.published,c.position,c.updated,w.publish_at,w.deleted_at,w.archived FROM content c LEFT JOIN content_workflow w ON c.kind=w.kind AND c.slug=w.slug WHERE c.kind=?'+(' AND w.deleted_at IS NULL' if not include_deleted else '')+' ORDER BY c.position,c.slug'
    records=[decode(row) for row in db().execute(query,(kind,)).fetchall()]
    return [item for item in records if item['status']=='published'] if public else records


def decode(row):
    row=dict(row);item=json.loads(row['payload'])
    item.update(slug=row['slug'],published=bool(row['published']),position=row.get('position',0),updated=row['updated'],publish_at=row.get('publish_at'),deleted_at=row.get('deleted_at'),archived=bool(row.get('archived',0)))
    item['status']=status(item)
    return item


def get_item(kind,slug,public=True,include_deleted=False):
    row=db().execute('SELECT c.kind,c.slug,c.payload,c.published,c.position,c.updated,w.publish_at,w.deleted_at,w.archived FROM content c LEFT JOIN content_workflow w ON c.kind=w.kind AND c.slug=w.slug WHERE c.kind=? AND c.slug=?'+(' AND w.deleted_at IS NULL' if not include_deleted else ''),(kind,slug)).fetchone()
    item=decode(row) if row else None
    return item if item and (not public or item['status']=='published') else None


def save_item(kind,slug,payload,published,position,publish_at=None,archived=False):
    old=get_item(kind,slug,False,True)
    clean={key:value for key,value in payload.items() if key not in ['published','position','updated','publish_at','deleted_at','archived','status']}
    snapshot=old or dict(clean,published=bool(published),position=position,publish_at=publish_at,archived=archived)
    db().execute('INSERT INTO revisions(kind,slug,snapshot,created) VALUES (?,?,?,?)',(kind,slug,json.dumps(snapshot,ensure_ascii=False),now()))
    db().execute('INSERT INTO content (kind,slug,payload,published,position,updated) VALUES (?,?,?,?,?,?) ON CONFLICT(kind,slug) DO UPDATE SET payload=excluded.payload,published=excluded.published,position=excluded.position,updated=excluded.updated',(kind,slug,json.dumps(clean,ensure_ascii=False),int(published),position,now()))
    db().execute('INSERT INTO content_workflow(kind,slug,publish_at,archived) VALUES (?,?,?,?) ON CONFLICT(kind,slug) DO UPDATE SET publish_at=excluded.publish_at,archived=excluded.archived',(kind,slug,publish_at,int(archived)))
    event('update' if old else 'create',kind,slug,clean.get('title',''),False)
    db().commit()


def trash_item(kind,slug):
    item=get_item(kind,slug,False)
    if not item: return False
    db().execute('INSERT INTO content_workflow(kind,slug,deleted_at) VALUES (?,?,?) ON CONFLICT(kind,slug) DO UPDATE SET deleted_at=excluded.deleted_at',(kind,slug,now()))
    db().execute('UPDATE content SET updated=? WHERE kind=? AND slug=?',(now(),kind,slug))
    event('trash',kind,slug,item.get('title',''),False);db().commit();return True


def restore_item(kind,slug):
    item=get_item(kind,slug,False,True)
    if not item: return False
    db().execute('INSERT INTO content_workflow(kind,slug) VALUES (?,?) ON CONFLICT(kind,slug) DO UPDATE SET deleted_at=NULL,archived=0,publish_at=NULL',(kind,slug))
    db().execute('UPDATE content SET published=0,updated=? WHERE kind=? AND slug=?',(now(),kind,slug))
    event('restore',kind,slug,item.get('title',''),False);db().commit();return True


def images():
    defaults=[(stem,{'hero':'خانه آستان','blue-house':'خانه آبی','courtyard':'حیاط انار','villa':'ویلای مه','material':'بافت و مصالح','studio':'استودیو'}[stem]) for stem in BUILTINS]
    overrides=meta('image_details',{})
    return [(stem,overrides.get(stem,{}).get('title',title)) for stem,title in defaults]+[(row['stem'],overrides.get(row['stem'],{}).get('title',row['title'])) for row in db().execute('SELECT * FROM media ORDER BY created DESC')]


def valid_image(stem):
    return stem if stem in dict(images()) else None


def valid_slug(slug):
    return bool(re.fullmatch(r'[a-z][a-z0-9-]{0,79}',slug))
