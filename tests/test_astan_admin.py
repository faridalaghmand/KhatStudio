import io
import re
from PIL import Image
import pytest
from werkzeug.middleware.dispatcher import DispatcherMiddleware
from werkzeug.test import Client
from werkzeug.wrappers import Response
from werkzeug.security import generate_password_hash
from astan import create_app,store

PASS='editor-test-password-2040'

@pytest.fixture
def cms(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'INITIAL_HASH',generate_password_hash(PASS))
    app=create_app({'TESTING':True,'ASTAN_DATA_DIR':str(tmp_path/'private'),'SESSION_COOKIE_SECURE':False})
    client=Client(app,Response)
    return app,client

def token(client,path='/admin/login/'):
    return re.search(r'name="csrf_token" value="([^"]+)"',client.get(path).text).group(1)

def login(client):
    response=client.post('/admin/login/',data={'username':'admin','password':PASS,'csrf_token':token(client)})
    assert response.status_code==302

def test_authentication_csrf_rate_limit_and_cookie_isolation(cms):
    app,c=cms
    assert c.get('/admin/').status_code==302
    assert c.post('/admin/settings/',data={'brand':'tampered'}).status_code==400
    page=c.get('/admin/login/')
    cookie=page.headers.get('Set-Cookie')
    assert 'HttpOnly' in cookie and 'SameSite=Lax' in cookie and 'Path=/' in cookie
    assert "form-action 'self'" in page.headers['Content-Security-Policy']
    for _ in range(8):
        response=c.post('/admin/login/',data={'username':'مدیر','password':'wrong','csrf_token':token(c)})
        assert response.status_code==401
    assert c.post('/admin/login/',data={'username':'admin','password':PASS,'csrf_token':token(c)}).status_code==429

def test_draft_publish_edit_escape_and_delete_lifecycle(cms):
    app,c=cms;login(c)
    path='/admin/content/article/new/'
    data=dict(csrf_token=token(c,path),slug='new-light',title='نور تازه <script>alert(1)</script>',image='hero',category='دسته تازه',intro='یک نگاه تازه به نور در معماری',position='-2',section_id='',section_title='نور صبح',section_body='پاراگراف اول.\nپاراگراف دوم.')
    assert c.post(path,data=data).status_code==302
    assert c.get('/journal/new-light/').status_code==404
    assert 'new-light' not in c.get('/journal/').text
    edit='/admin/content/article/new-light/'
    data.update(csrf_token=token(c,edit),published='1')
    assert c.post(edit,data=data).status_code==302
    response=c.get('/journal/new-light/')
    assert response.status_code==200 and '&lt;script&gt;' in response.text
    assert '<script>alert(1)</script>' not in response.text and 'پاراگراف دوم.' in response.text
    assert 'دسته تازه' in c.get('/journal/').text
    assert c.post(edit+'delete/',data={'csrf_token':token(c,edit),'confirm':'1'}).status_code==302
    assert c.get('/journal/new-light/').status_code==404

def test_settings_persist_and_existing_store_is_not_reseeded(cms):
    app,c=cms;login(c);path='/admin/settings/'
    data=dict(store.SETTINGS,brand='آستان تازه',hero_title='عنوان جدید',csrf_token=token(c,path))
    assert c.post(path,data=data).status_code==302
    assert 'عنوان جدید' in c.get('/').text
    with app.app_context():
        store.db().execute("DELETE FROM content WHERE kind='article' AND slug='beyond-the-blue'");store.db().commit()
    reopened=create_app({'TESTING':True,'ASTAN_DATA_DIR':app.config['ASTAN_DATA_DIR'],'SESSION_COOKIE_SECURE':False})
    with reopened.app_context():
        assert store.meta('settings')['brand']=='آستان تازه'
        assert store.get_item('article','beyond-the-blue',False) is None

def test_upload_reencoding_and_public_file_boundaries(cms):
    app,c=cms;login(c);path='/admin/media/'
    response=c.post(path,data={'csrf_token':token(c,path),'title':'مخرب','image':(io.BytesIO(b'<svg onload="alert(1)"></svg>'),'bad.svg')})
    assert response.status_code==200 and 'قابل خواندن نیست' in response.text
    original=io.BytesIO();Image.new('RGB',(800,500),'blue').save(original,'PNG');original.seek(0)
    assert c.post(path,data={'csrf_token':token(c,path),'title':'تصویر آزمون','image':(original,'test.png')}).status_code==302
    with app.app_context(): stem=store.images()[-1][0]
    response=c.get('/media/'+stem+'-640.webp')
    assert response.status_code==200 and Image.open(io.BytesIO(response.data)).size==(640,360)
    for name in ['session.key','content.sqlite3','../session.key','upload-abc-1600.webp']:
        assert c.get('/media/'+name).status_code==404

def test_password_change_revokes_other_admin_sessions(cms):
    app,c=cms;login(c)
    other=Client(c.application,Response);login(other)
    path='/admin/password/'
    assert c.post(path,data={'csrf_token':token(c,path),'current':PASS,'new':'next-test-password-2040','confirm':'next-test-password-2040'}).status_code==302
    assert c.get('/admin/').status_code==200
    assert other.get('/admin/').status_code==302

def test_landing_controls_and_empty_content_do_not_break_rendering(cms):
    app,c=cms
    html=c.get('/').text
    assert 'hero-lights' in html and 'stream-reverse' in html and 'role="tablist"' in html and 'footer-architecture' in html
    assert 'class="footer-word"' not in html
    with app.app_context():
        store.db().execute("UPDATE content SET published=0 WHERE kind IN ('project','feature','article')");store.db().commit()
    for path in ['/','/journal/','/projects/']:
        assert c.get(path).status_code==200

def test_all_editors_render_and_managed_page_changes_reach_public_route(cms):
    app,c=cms;login(c)
    paths=['/admin/','/admin/settings/','/admin/faqs/','/admin/media/','/admin/password/']
    for kind in ['project','article','service','feature','page']:
        paths.append('/admin/content/'+kind+'/')
        with app.app_context(): slug=store.items(kind,False)[0]['slug']
        paths.append('/admin/content/'+kind+'/'+slug+'/')
    paths += ['/admin/content/'+kind+'/new/' for kind in ['project','article','feature']]
    for path in paths:
        assert c.get(path).status_code==200,path
    edit='/admin/content/page/approach/'
    data=dict(csrf_token=token(c,edit),title='مسیر تازه همکاری',intro='یک فرایند روشن',body='شناخت نیازها\nاین متن باید در صفحه مسیر همکاری نمایش داده شود.',image='studio',position='0',published='1')
    assert c.post(edit,data=data).status_code==302
    assert 'مسیر تازه همکاری' in c.get('/approach/').text
