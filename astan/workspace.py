"""Editorial operations for the studio workspace, using the existing admin identity."""
import calendar
from collections import Counter
from datetime import datetime, timezone
import json
import math
import re
import unicodedata
from zoneinfo import ZoneInfo
from flask import abort, flash, redirect, render_template, request, Response, url_for
from . import store
from .admin import bp, protected, KINDS

TEHRAN=ZoneInfo('Asia/Tehran')
STATES={'published':'منتشرشده','draft':'پیش‌نویس','scheduled':'زمان‌بندی‌شده','archived':'بایگانی','trash':'بازیافت'}
ACTIONS={'create':'ایجاد محتوا','update':'ویرایش محتوا','trash':'انتقال به بازیافت','restore':'بازیابی محتوا','revision':'بازگردانی نسخه','settings':'تنظیمات سایت','security':'امنیت حساب','login':'ورود مدیر','task':'وظیفه تحریریه','media':'کتابخانه تصاویر','migration':'توسعه استودیو'}

def normalized(value):
    text=unicodedata.normalize('NFKC',str(value)).replace('ي','ی').replace('ك','ک').replace('\u200c',' ')
    return ''.join(c for c in text if not unicodedata.combining(c)).casefold()

def all_records(include_deleted=False):
    return [dict(item,kind=kind) for kind in KINDS for item in store.items(kind,False,include_deleted)]

def readiness(item):
    checks=[bool(item.get('title')),bool(item.get('intro') or item.get('body')),bool(item.get('image')),bool(item.get('seo_title')),bool(item.get('seo_description'))]
    return sum(checks)*20

def local_time(value,pattern='%Y/%m/%d · %H:%M'):
    try:
        date=datetime.fromisoformat(value)
        if date.tzinfo is None: date=date.replace(tzinfo=timezone.utc)
        return date.astimezone(TEHRAN).strftime(pattern).translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))
    except (ValueError,TypeError): return '—'

def schedule_value(value):
    if not value: return None
    try: date=datetime.fromisoformat(value)
    except ValueError: raise ValueError('زمان انتشار معتبر نیست.')
    if date.tzinfo is None: date=date.replace(tzinfo=TEHRAN)
    return date.astimezone(timezone.utc).isoformat(timespec='seconds')

def input_time(value):
    try: return datetime.fromisoformat(value).astimezone(TEHRAN).strftime('%Y-%m-%dT%H:%M')
    except (ValueError,TypeError): return ''

def public_path(kind,item):
    if kind=='project': return url_for('project',slug=item['slug'])
    if kind=='article': return url_for('article',slug=item['slug'])
    if kind=='service': return url_for('service',slug=item['slug'])
    if kind=='page': return request.script_root+(item.get('path') or {'about':'/about/','approach':'/approach/','privacy':'/privacy/'}.get(item['slug'],'/pages/'+item['slug']+'/'))
    return url_for('home')

@bp.context_processor
def workspace_context():
    return dict(states=STATES,action_labels=ACTIONS,local_time=local_time,input_time=input_time,readiness=readiness,public_path=public_path,workspace_date=datetime.now(TEHRAN).strftime('%Y/%m/%d'),nav_counts={kind:len(store.items(kind,False)) for kind in KINDS},editorial_groups={'spaces':'فضاها','materials':'مصالح','guides':'راهنماها','studio':'استودیو'})

def dashboard_data():
    records=all_records();counts={kind:sum(r['kind']==kind for r in records) for kind in KINDS}
    statuses=Counter(item['status'] for item in records)
    recent=sorted(records,key=lambda item:item['updated'],reverse=True)[:6]
    upcoming=sorted([item for item in records if item['status']=='scheduled'],key=lambda item:item['publish_at'])[:4]
    tasks=[dict(row) for row in store.db().execute("SELECT * FROM tasks WHERE state!='done' ORDER BY CASE WHEN due='' THEN 1 ELSE 0 END,due,id DESC LIMIT 4")]
    activity=[dict(row) for row in store.db().execute('SELECT * FROM activity ORDER BY id DESC LIMIT 6')]
    return dict(counts=counts,statuses=statuses,recent=recent,upcoming=upcoming,tasks=tasks,activity=activity,media_count=len(store.images()),seo_pending=sum(readiness(item)<100 for item in records if item['kind']!='feature'),total=len(records),public_total=10+sum(len(store.items(kind)) for kind in ['project','article','service'])+sum(item['slug'] not in ['about','approach','privacy'] for item in store.items('page')))

def catalog_data(kind):
    all_items=store.items(kind,False);q=request.args.get('q','').strip()[:100];state=request.args.get('state','');sort=request.args.get('sort','position');group=request.args.get('group','')
    records=[item for item in all_items if (not q or normalized(q) in normalized(item.get('title','')+' '+item.get('category','')+' '+item['slug'])) and (state not in STATES or item['status']==state) and (not group or item.get('parent')==group or item['slug']==group)]
    if sort=='updated': records.sort(key=lambda item:item['updated'],reverse=True)
    elif sort=='title': records.sort(key=lambda item:item['title'])
    else: sort='position'
    try: page=max(1,min(int(request.args.get('p','1')),10000))
    except ValueError: page=1
    pages=max(1,math.ceil(len(records)/12));page=min(page,pages)
    return dict(records=records[(page-1)*12:page*12],q=q,state=state,sort=sort,group=group,page=page,pages=pages,filtered_total=len(records),total=len(all_items),status_counts=Counter(item['status'] for item in all_items))

@bp.post('/content/<kind>/bulk/')
@protected
def bulk(kind):
    if kind not in KINDS: abort(404)
    action=request.form.get('action');slugs=list(dict.fromkeys(request.form.getlist('selected')))[:50];changed=0
    for slug in slugs:
        item=store.get_item(kind,slug,False)
        if not item: continue
        core=kind in ['service'] or (kind=='page' and slug in ['about','privacy','approach'])
        if action=='trash' and not core: store.trash_item(kind,slug)
        elif action in ['published','draft','archived'] and (not core or action=='published'):
            store.save_item(kind,slug,item,action=='published',item['position'],None,action=='archived')
        else: continue
        changed+=1
    flash(str(changed).translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))+' مورد به‌روزرسانی شد.')
    return redirect(url_for('admin.listing',kind=kind))

@bp.post('/content/<kind>/<slug>/duplicate/')
@protected
def duplicate(kind,slug):
    if kind not in ['project','article','feature','page']: abort(404)
    item=store.get_item(kind,slug,False)
    if not item: abort(404)
    import secrets
    new_slug=slug[:65]+'-copy-'+secrets.token_hex(3)
    item['title']+=' · نسخه تازه'
    if kind=='page': item.pop('path',None);item.pop('parent',None);item['custom']=True
    store.save_item(kind,new_slug,item,False,item['position']+1)
    flash('یک نسخه پیش‌نویس ساخته شد.');return redirect(url_for('admin.edit',kind=kind,slug=new_slug))

@bp.get('/preview/<kind>/<slug>/')
@protected
def preview(kind,slug):
    if kind not in KINDS: abort(404)
    item=store.get_item(kind,slug,False)
    if not item: abort(404)
    kwargs=dict(item=item,title=item['title'],description=item.get('intro',''),active={'article':'journal','project':'projects','service':'services'}.get(kind,''),preview_mode=True,preview_back=url_for('admin.edit',kind=kind,slug=slug),related=[])
    if kind=='page': return render_template('editorial.html',managed=item,children=[],**kwargs)
    if kind=='feature': return render_template('home.html',features=[item],**kwargs)
    return render_template({'article':'article.html','project':'project.html','service':'service.html'}[kind],**kwargs)

@bp.get('/search/')
@protected
def search():
    q=request.args.get('q','').strip()[:100]
    records=[item for item in all_records() if q and normalized(q) in normalized(' '.join([item.get('title',''),item.get('intro',''),item.get('category',''),item['slug']]))][:50]
    return render_template('admin/search.html',records=records,q=q)

@bp.get('/activity/')
@protected
def activity():
    records=[dict(row) for row in store.db().execute('SELECT * FROM activity ORDER BY id DESC LIMIT 120')]
    return render_template('admin/activity.html',records=records)

@bp.get('/revisions/')
@protected
def revisions():
    kind=request.args.get('kind','');slug=request.args.get('slug','')
    query='SELECT * FROM revisions'+(' WHERE kind=? AND slug=?' if kind in KINDS and slug else '')+' ORDER BY id DESC LIMIT 80'
    records=[dict(row) for row in store.db().execute(query,(kind,slug) if kind in KINDS and slug else ())]
    for record in records:
        record['content']=json.loads(record['snapshot'])
        record['available']=store.get_item(record['kind'],record['slug'],False) is not None
    return render_template('admin/revisions.html',records=records,kind=kind,slug=slug)

@bp.post('/revisions/<int:revision_id>/restore/')
@protected
def restore_revision(revision_id):
    row=store.db().execute('SELECT * FROM revisions WHERE id=?',(revision_id,)).fetchone()
    if not row: abort(404)
    if not store.get_item(row['kind'],row['slug'],False): abort(404)
    old=json.loads(row['snapshot'])
    core=row['kind']=='service' or row['kind']=='page' and row['slug'] in ['about','privacy','approach']
    if core:
        flash('برای صفحه‌های اصلی، نسخه پیشین را در ویرایشگر مرور و ذخیره کنید؛ انتشار آن‌ها پیوسته می‌ماند.')
        return redirect(url_for('admin.edit',kind=row['kind'],slug=row['slug']))
    store.save_item(row['kind'],row['slug'],old,False,old.get('position',0))
    store.event('revision',row['kind'],row['slug'],old.get('title',''))
    flash('نسخه انتخابی به صورت پیش‌نویس بازگردانده شد.');return redirect(url_for('admin.edit',kind=row['kind'],slug=row['slug']))

@bp.get('/trash/')
@protected
def trash():
    records=sorted([item for item in all_records(True) if item['deleted_at']],key=lambda item:item['deleted_at'],reverse=True)
    return render_template('admin/trash.html',records=records)

@bp.post('/trash/<kind>/<slug>/restore/')
@protected
def restore_trash(kind,slug):
    if kind not in KINDS or not store.restore_item(kind,slug): abort(404)
    flash('محتوا به صورت پیش‌نویس بازیابی شد.');return redirect(url_for('admin.edit',kind=kind,slug=slug))

@bp.route('/tasks/',methods=['GET','POST'])
@protected
def tasks():
    error=''
    if request.method=='POST':
        title=request.form.get('title','').strip()[:240];state=request.form.get('state','todo');due=request.form.get('due','')
        try:
            if due: datetime.strptime(due,'%Y-%m-%d')
            if not title or state not in ['todo','doing','done']: raise ValueError()
            if request.form.get('id','').isdigit():
                result=store.db().execute('UPDATE tasks SET title=?,state=?,due=? WHERE id=?',(title,state,due,int(request.form['id'])))
                if result.rowcount!=1: abort(404)
            else: store.db().execute('INSERT INTO tasks(title,state,due,created) VALUES (?,?,?,?)',(title,state,due,store.now()))
            store.event('task',summary=title);flash('وظیفه ذخیره شد.');return redirect(url_for('admin.tasks'))
        except ValueError: error='عنوان، وضعیت و تاریخ را به درستی وارد کنید.'
    records=[dict(row) for row in store.db().execute('SELECT * FROM tasks ORDER BY id DESC LIMIT 150')]
    return render_template('admin/tasks.html',records=records,error=error)

@bp.get('/calendar/')
@protected
def publication_calendar():
    month=request.args.get('month',datetime.now(TEHRAN).strftime('%Y-%m'))
    try:
        date=datetime.strptime(month,'%Y-%m')
        if not 2020<=date.year<=2100: raise ValueError()
    except ValueError: abort(400)
    records=[item for item in all_records() if item.get('publish_at') and item['status'] in ['scheduled','published']]
    by_day={}
    for item in records:
        stamp=datetime.fromisoformat(item['publish_at']).astimezone(TEHRAN)
        if stamp.strftime('%Y-%m')==month: by_day.setdefault(stamp.day,[]).append(item)
    weeks=calendar.Calendar(firstweekday=5).monthdayscalendar(date.year,date.month)
    return render_template('admin/calendar.html',month=month,weeks=weeks,by_day=by_day,upcoming=sorted([r for r in records if r['status']=='scheduled'],key=lambda item:item['publish_at']))

@bp.route('/taxonomy/',methods=['GET','POST'])
@protected
def taxonomy():
    records=store.items('article',False);error=''
    if request.method=='POST':
        old=request.form.get('old','');new=request.form.get('new','').strip()[:80]
        if not new: error='نام تازه را وارد کنید.'
        else:
            for item in records:
                if item.get('category')==old:
                    item['category']=new;store.save_item('article',item['slug'],item,item['published'],item['position'],item['publish_at'],item['archived'])
            flash('نام دسته‌بندی و نوشته‌های مرتبط به‌روزرسانی شد.');return redirect(url_for('admin.taxonomy'))
    groups={}
    for item in records: groups.setdefault(item.get('category','بدون دسته'),[]).append(item)
    return render_template('admin/taxonomy.html',groups=groups,error=error)

@bp.get('/seo/')
@protected
def seo():
    records=sorted([item for item in all_records() if item['kind']!='feature'],key=readiness)
    return render_template('admin/seo.html',records=records)

@bp.route('/media/<stem>/',methods=['GET','POST'])
@protected
def media_details(stem):
    if not store.valid_image(stem): abort(404)
    details=store.meta('image_details',{});data=details.get(stem,dict(title=dict(store.images())[stem],alt='',caption=''))
    if request.method=='POST':
        data={key:request.form.get(key,'').strip()[:300] for key in ['title','alt','caption']}
        if data['title']:
            details[stem]=data;store.set_meta('image_details',details);store.event('media',slug=stem,summary=data['title']);flash('مشخصات تصویر ذخیره شد.');return redirect(url_for('admin.media_details',stem=stem))
    used=[item for item in all_records() if stem in [item.get('image'),*item.get('gallery',[])]]
    return render_template('admin/media_details.html',stem=stem,data=data,used=used)

@bp.get('/system/')
@protected
def system():
    from pathlib import Path
    from flask import current_app
    root=Path(current_app.config['ASTAN_DATA_DIR'])
    size=sum(path.stat().st_size for path in root.rglob('*') if path.is_file())
    return render_template('admin/system.html',size=round(size/1024,1),records=len(all_records()),image_count=len(store.images()),revisions_count=store.db().execute('SELECT count(*) FROM revisions').fetchone()[0])

@bp.get('/export/')
@protected
def export():
    payload=dict(format='astan-editorial-v1',created=store.now(),content=all_records(True),settings=store.meta('settings'),faqs=store.meta('faqs'),image_details=store.meta('image_details',{}),media=[dict(row) for row in store.db().execute('SELECT * FROM media')])
    studio_faqs = store.meta('studio_faqs')
    if studio_faqs is not None:
        payload['studio_faqs'] = studio_faqs
    store.event('settings',summary='دریافت خروجی محتوای استودیو')
    return Response(json.dumps(payload,ensure_ascii=False,indent=2),mimetype='application/json',headers={'Content-Disposition':'attachment; filename=astan-editorial-export.json'})
