"""Password-only editorial workspace. No public registration or phone collection."""
from datetime import timedelta
from functools import wraps
from hashlib import sha256
import hmac
import io
import secrets
import time
import uuid
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.security import check_password_hash, generate_password_hash
from . import store

bp=Blueprint('admin',__name__,url_prefix='/admin')
KINDS={'project':'پروژه‌ها','article':'نوشته‌های مجله','service':'خدمات','feature':'تاب‌های صفحه نخست','page':'صفحه‌های سایت'}
FIELDS={
    'project':[('title','عنوان','text'),('english','عنوان انگلیسی','text'),('category','دسته‌بندی','text'),('image','تصویر اصلی','image'),('location','موقعیت','text'),('area','مساحت','text'),('year','سال','text'),('materials','مصالح','text'),('intro','معرفی کوتاه','textarea'),('story','روایت پروژه','textarea'),('idea','ایده طراحی','textarea'),('gallery','گالری؛ شناسه تصاویر، هر خط یک مورد','lines'),('tags','برچسب‌ها؛ هر خط یک مورد','lines')],
    'article':[('title','عنوان نوشته','text'),('category','دسته‌بندی','text'),('image','تصویر نوشته','image'),('intro','چکیده','textarea'),('date','تاریخ نمایشی','text'),('read','زمان مطالعه، مانند ۵ دقیقه','text'),('quote','نقل‌قول برجسته','textarea')],
    'service':[('title','عنوان خدمت','text'),('english','عنوان انگلیسی','text'),('image','تصویر','image'),('intro','معرفی کوتاه','textarea'),('body','توضیح خدمت','textarea'),('outputs','خروجی‌ها؛ هر خط یک مورد','lines'),('questions','پرسش‌های شروع؛ هر خط یک مورد','lines')],
    'feature':[('title','عنوان بنر','text'),('eyebrow','تیتر کوتاه بالای بنر','text'),('body','توضیح','textarea'),('image','تصویر','image'),('project','پروژه مرتبط','project')],
    'page':[('title','عنوان صفحه','text'),('tag','نشان بخش','text'),('parent','مجموعه مادر','collection'),('intro','معرفی کوتاه','textarea'),('image','تصویر صفحه','image'),('body','متن صفحه؛ میان بخش‌ها یک خط خالی بگذارید','textarea')]
}
SETTING_LABELS={'brand':'نام استودیو','tagline':'متن نوار بالای سایت','hero_label':'عنوان کوچک بالای تیتر','hero_title':'خط اول تیتر اصلی','hero_accent':'خط آبی تیتر اصلی','hero_intro':'معرفی کوتاه بالای تصویر','hero_image':'تصویر اصلی هیرو','hero_caption':'عنوان روی تصویر هیرو','intro_title':'تیتر معرفی استودیو','intro_accent':'خط دوم معرفی','intro_body':'متن معرفی استودیو','closing_title':'تیتر دعوت به گفت‌وگو','closing_accent':'خط دوم دعوت','footer_text':'متن کوتاه پایین سایت','footer_note':'توضیح پایانی استودیو'}

def csrf():
    if '_astan_csrf' not in session: session['_astan_csrf']=secrets.token_urlsafe(32)
    return session['_astan_csrf']

def signed_in():
    return session.get('astan_admin') is True and session.get('auth_version')==store.meta('auth_version')

def protected(view):
    @wraps(view)
    def wrapped(*args,**kwargs):
        if not signed_in(): return redirect(url_for('admin.login'))
        return view(*args,**kwargs)
    return wrapped

@bp.before_request
def guard():
    if request.method=='POST':
        expected=session.get('_astan_csrf','')
        if not expected or not hmac.compare_digest(expected.encode(),request.form.get('csrf_token','').encode()): abort(400,description='نشست فرم معتبر نیست. صفحه را تازه کنید و دوباره تلاش کنید.')

@bp.context_processor
def context():
    return dict(csrf_token=csrf,admin_kinds=KINDS,admin_logged=signed_in())

@bp.route('/login/',methods=['GET','POST'])
def login():
    if signed_in(): return redirect(url_for('admin.dashboard'))
    error=''
    if request.method=='POST':
        identity=hmac.new(current_app.secret_key.encode(),(request.remote_addr or 'unknown').encode(),'sha256').hexdigest()
        row=store.db().execute('SELECT * FROM login_attempts WHERE identity=?',(identity,)).fetchone()
        current=time.time()
        if row and current-row['started']<900 and row['failures']>=8:
            return render_template('admin/login.html',error='تلاش‌های ورود بیش از حد است. پانزده دقیقه بعد دوباره تلاش کنید.'),429
        valid_password=check_password_hash(store.meta('password_hash'),request.form.get('password','')[:256])
        if request.form.get('username','')=='admin' and valid_password:
            session.clear();session['astan_admin']=True;session['auth_version']=store.meta('auth_version');session.permanent=True;csrf()
            store.db().execute('DELETE FROM login_attempts WHERE identity=?',(identity,));store.db().commit()
            store.event('login',summary='ورود موفق مدیر استودیو')
            return redirect(url_for('admin.dashboard'))
        store.db().execute('''INSERT INTO login_attempts VALUES (?,1,?) ON CONFLICT(identity) DO UPDATE SET
            failures=CASE WHEN login_attempts.started>? THEN login_attempts.failures+1 ELSE 1 END,
            started=CASE WHEN login_attempts.started>? THEN login_attempts.started ELSE excluded.started END''',(identity,current,current-900,current-900))
        store.db().execute('DELETE FROM login_attempts WHERE started<?',(current-86400,));store.db().commit()
        error='نام کاربری یا رمز عبور درست نیست.'
    return render_template('admin/login.html',error=error),401 if error else 200

@bp.post('/logout/')
@protected
def logout():
    session.clear()
    return redirect(url_for('admin.login'))

@bp.get('/')
@protected
def dashboard():
    from .workspace import dashboard_data
    return render_template('admin/dashboard.html',**dashboard_data())


@bp.route('/settings/',methods=['GET','POST'])
@protected
def settings():
    data=store.SETTINGS|store.meta('settings',{})
    error=''
    if request.method=='POST':
        data={key:request.form.get(key,'').strip()[:(2000 if key in ['intro_body','hero_intro','footer_note'] else 240)] for key in store.SETTINGS}
        if not all(data.values()): error='همه فیلدها را کامل کنید.'
        elif not store.valid_image(data['hero_image']): error='تصویر معتبر انتخاب کنید.'
        else:
            store.set_meta('settings',data);flash('تنظیمات ذخیره شد و در سایت نمایش داده می‌شود.');return redirect(url_for('admin.settings'))
    return render_template('admin/settings.html',data=data,labels=SETTING_LABELS,images=store.images(),error=error)

@bp.get('/content/<kind>/')
@protected
def listing(kind):
    if kind not in KINDS: abort(404)
    from .workspace import catalog_data
    return render_template('admin/list.html',kind=kind,can_create=kind!='service',**catalog_data(kind))

def read_record(kind,slug):
    data={'slug':slug}
    for key,label,field_type in FIELDS[kind]:
        value=request.form.get(key,'').strip()
        if field_type=='lines': data[key]=[line.strip()[:240] for line in value.splitlines() if line.strip()][:12]
        else: data[key]=value[:(20000 if field_type=='textarea' else 240)]
    if not data.get('title'): raise ValueError('عنوان را بنویسید.')
    if not store.valid_image(data.get('image','')): raise ValueError('یک تصویر معتبر انتخاب کنید.')
    if kind=='project':
        if request.form.getlist('gallery_images'): data['gallery']=request.form.getlist('gallery_images')[:12]
        if any(not store.valid_image(image) for image in data['gallery']): raise ValueError('شناسه تصویر گالری معتبر نیست؛ از فهرست تصاویر کپی کنید.')
        data['gallery']=(data['gallery']+[data['image']]*3)[:max(3,len(data['gallery']))]
        for key in ['area','location','year','materials','english','category']: data[key]=data.get(key) or '—'
    if kind=='article':
        sections=[];used=set()
        titles=request.form.getlist('section_title');bodies=request.form.getlist('section_body');ids=request.form.getlist('section_id')
        if len(titles)>12: raise ValueError('حداکثر دوازده بخش برای هر نوشته بنویسید.')
        for i,(heading,body) in enumerate(zip(titles,bodies)):
            if not heading.strip() and not body.strip(): continue
            if not heading.strip() or not body.strip(): raise ValueError('عنوان و متن هر بخش را با هم کامل کنید.')
            section_id=ids[i] if i<len(ids) and store.valid_slug(ids[i]) else 'section-'+uuid.uuid4().hex[:10]
            if section_id in used: section_id='section-'+uuid.uuid4().hex[:10]
            used.add(section_id);sections.append([section_id,heading.strip()[:180],body.strip()[:20000]])
        if not sections: raise ValueError('حداقل یک بخش برای متن نوشته اضافه کنید.')
        data['sections']=sections;data['category']=data['category'] or 'زندگی در خانه';data['read']=data['read'] or '۵ دقیقه'
    if kind=='feature' and data['project'] and not store.get_item('project',data['project'],False): raise ValueError('پروژه مرتبط معتبر نیست.')
    if kind=='page':
        if data.get('parent') not in ['', 'spaces','materials','guides','studio']: raise ValueError('مجموعه مادر معتبر نیست.')
        if data.get('parent')==slug: raise ValueError('یک صفحه نمی‌تواند مجموعه مادر خودش باشد.')
        data['custom']=True
    try: position=int(request.form.get('position','0'))
    except ValueError: raise ValueError('ترتیب نمایش باید یک عدد باشد.')
    if abs(position)>10000: raise ValueError('ترتیب نمایش بیش از حد بزرگ است.')
    return data,request.form.get('published')=='1',position

@bp.route('/content/<kind>/new/',methods=['GET','POST'],defaults={'slug':None})
@bp.route('/content/<kind>/<slug>/',methods=['GET','POST'])
@protected
def edit(kind,slug):
    if kind not in KINDS or (slug is None and kind=='service'): abort(404)
    existing=store.get_item(kind,slug,False) if slug else None
    if slug and not existing: abort(404)
    data=existing or dict(title='',image='hero',position=0,published=False,sections=[])
    error=''
    if request.method=='POST':
        new_slug=slug or request.form.get('slug','').strip()
        try:
            if not store.valid_slug(new_slug): raise ValueError('نشانی فقط شامل حروف کوچک انگلیسی، عدد و خط تیره باشد و با حرف شروع شود.')
            if not slug and store.get_item(kind,new_slug,False,True): raise ValueError('این نشانی قبلاً استفاده شده است.')
            from .workspace import schedule_value
            payload,published,position=read_record(kind,new_slug)
            payload=(existing or {})|payload
            for key,limit in [('seo_title',160),('seo_description',320),('focus_keyword',80)]: payload[key]=request.form.get(key,payload.get(key,'')).strip()[:limit]
            workflow=request.form.get('workflow','published' if published else 'draft')
            if workflow not in ['draft','published','scheduled','archived']: raise ValueError('وضعیت انتشار معتبر نیست.')
            published=workflow in ['published','scheduled']
            publish_at=schedule_value(request.form.get('publish_at','')) if workflow=='scheduled' else None
            if workflow=='scheduled' and (not publish_at or publish_at<=store.now()): raise ValueError('برای زمان‌بندی، یک زمان آینده انتخاب کنید.')
            if (kind=='service' or kind=='page' and new_slug in ['about','privacy','approach']) and workflow!='published': raise ValueError('صفحه‌های اصلی و خدمات سایت باید منتشرشده باقی بمانند.')
            store.save_item(kind,new_slug,payload,published,position,publish_at,workflow=='archived')
            flash('محتوا ذخیره شد. '+('انتشار برای زمان انتخابی برنامه‌ریزی شد.' if publish_at and publish_at>store.now() else 'اکنون در سایت منتشر شده است.' if published else 'محتوا برای بازدیدکنندگان نمایش داده نمی‌شود.'))
            return redirect(url_for('admin.edit',kind=kind,slug=new_slug))
        except ValueError as exc:
            error=str(exc);data=dict(request.form);data.update(published=request.form.get('published')=='1',sections=list(zip(request.form.getlist('section_id'),request.form.getlist('section_title'),request.form.getlist('section_body'))))
    return render_template('admin/edit.html',kind=kind,data=data,fields=FIELDS[kind],images=store.images(),projects=store.items('project',False),error=error,is_new=slug is None)

@bp.post('/content/<kind>/<slug>/delete/')
@protected
def delete(kind,slug):
    if kind not in ['project','article','feature','page'] or (kind=='page' and slug in ['about','privacy','approach']): abort(404)
    if request.form.get('confirm')!='1': abort(400)
    store.trash_item(kind,slug)
    flash('محتوا به بازیافت منتقل شد و قابل بازیابی است.');return redirect(url_for('admin.listing',kind=kind))

@bp.route('/faqs/',methods=['GET','POST'])
@protected
def faqs():
    records=store.meta('faqs',[]);error=''
    if request.method=='POST':
        records=[]
        for category,question,answer in list(zip(request.form.getlist('category'),request.form.getlist('question'),request.form.getlist('answer')))[:40]:
            if not question.strip() and not answer.strip(): continue
            if not question.strip() or not answer.strip(): error='متن پرسش و پاسخ را با هم کامل کنید.'
            records.append([category if category in ['شروع همکاری','طراحی','فرایند','حریم خصوصی'] else 'طراحی',question.strip()[:300],answer.strip()[:4000]])
        if not error:
            store.set_meta('faqs',records);flash('پرسش‌ها و پاسخ‌ها ذخیره شدند.');return redirect(url_for('admin.faqs'))
    return render_template('admin/faqs.html',records=records,error=error)

@bp.route('/media/',methods=['GET','POST'])
@protected
def media():
    error=''
    if request.method=='POST':
        upload=request.files.get('image');title=request.form.get('title','').strip()[:180]
        try:
            if not upload or not title: raise ValueError('عنوان و تصویر را انتخاب کنید.')
            raw=upload.read(8*1024*1024+1)
            if len(raw)>8*1024*1024: raise ValueError('حجم تصویر باید کمتر از ۸ مگابایت باشد.')
            with Image.open(io.BytesIO(raw)) as source:
                if source.format not in ['JPEG','PNG','WEBP'] or source.width*source.height>25_000_000: raise ValueError('تصویر JPG، PNG یا WebP با حداکثر ۲۵ میلیون پیکسل انتخاب کنید.')
                if min(source.size)<300: raise ValueError('ضلع کوتاه تصویر باید حداقل ۳۰۰ پیکسل باشد.')
                source=ImageOps.exif_transpose(source).convert('RGB');stem='upload-'+uuid.uuid4().hex
                for width in [640,1600]:
                    target=current_app.config['ASTAN_MEDIA']/(stem+'-'+str(width)+'.webp')
                    ImageOps.fit(source,(width,round(width*9/16)),method=Image.Resampling.LANCZOS).save(target,'WEBP',quality=88)
                    target.chmod(0o600)
            store.db().execute('INSERT INTO media VALUES (?,?,?)',(stem,title,store.now()));store.db().commit()
            store.event('media',slug=stem,summary=title)
            flash('تصویر آماده شد؛ حالا آن را در ویرایش محتوا انتخاب کنید.');return redirect(url_for('admin.media'))
        except (ValueError,UnidentifiedImageError,OSError,Image.DecompressionBombError) as exc:
            error=str(exc) if isinstance(exc,ValueError) else 'فایل تصویر قابل خواندن نیست؛ تصویر معتبر دیگری انتخاب کنید.'
    q=request.args.get('q','').strip()[:100]
    from .workspace import normalized, all_records
    image_list=[(stem,title) for stem,title in store.images() if not q or normalized(q) in normalized(title)]
    records=all_records()
    usage={stem:sum(stem in [r.get('image'),*r.get('gallery',[])] for r in records) for stem,title in image_list}
    return render_template('admin/media.html',images=image_list,error=error,q=q,usage=usage)

@bp.route('/password/',methods=['GET','POST'])
@protected
def password():
    error=''
    if request.method=='POST':
        old=request.form.get('current','');new=request.form.get('new','')
        if not check_password_hash(store.meta('password_hash'),old): error='رمز فعلی درست نیست.'
        elif not 10<=len(new)<=128: error='رمز جدید بین ۱۰ تا ۱۲۸ نویسه باشد.'
        elif new!=request.form.get('confirm',''): error='تکرار رمز جدید یکسان نیست.'
        else:
            store.set_meta('password_hash',generate_password_hash(new));version=store.meta('auth_version')+1;store.set_meta('auth_version',version)
            session.clear();session['astan_admin']=True;session['auth_version']=version;session.permanent=True;csrf()
            flash('رمز عبور تغییر کرد و نشست‌های قبلی بسته شدند.');return redirect(url_for('admin.dashboard'))
    return render_template('admin/password.html',error=error)

def init_app(app):
    app.config.update(SESSION_COOKIE_NAME='architecture_admin_v1',SESSION_COOKIE_PATH='/',SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',PERMANENT_SESSION_LIFETIME=timedelta(hours=8),MAX_CONTENT_LENGTH=10*1024*1024)
    from . import workspace
    app.register_blueprint(bp)
