import json
import re
import sqlite3
from datetime import datetime,timedelta,timezone
from pathlib import Path
import pytest
from werkzeug.middleware.dispatcher import DispatcherMiddleware
from werkzeug.test import Client
from werkzeug.wrappers import Response
from werkzeug.security import generate_password_hash
from astan import create_app,store
from astan.collections import PAGES,ARTICLES

@pytest.fixture
def workspace(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'INITIAL_HASH',generate_password_hash('workspace-test-password'))
    app=create_app({'TESTING':True,'ASTAN_DATA_DIR':tmp_path/'private','SESSION_COOKIE_SECURE':False})
    c=Client(app,Response)
    page=c.get('/admin/login/')
    csrf=re.search(r'name="csrf_token" value="([^"]+)"',page.text).group(1)
    assert c.post('/admin/login/',data=dict(username='admin',password='workspace-test-password',csrf_token=csrf)).status_code==302
    csrf=re.search(r'name="csrf_token" value="([^"]+)"',c.get('/admin/').text).group(1)
    return app,c,csrf

def test_collections_and_entire_workspace_render(workspace):
    app,c,csrf=workspace
    paths=[item['path'] for item in PAGES]+['/journal/'+item['slug']+'/' for item in ARTICLES]+['/search/']
    for path in paths:
        response=c.get(path)
        assert response.status_code==200,path
        assert response.text.count('<h1')==1,path
        assert 'peyda-vf.woff2' in response.text,path
    for path in ['','search/?q=نور','tasks/','calendar/','taxonomy/','seo/','activity/','revisions/','trash/','system/','media/hero/','content/page/?p=2','content/page/materials/']:
        assert c.get('/admin/'+path).status_code==200,path
    assert c.get('/resources/project-checklist.txt').headers['Content-Disposition'].startswith('attachment')
    assert 'نور' in c.get('/search/?q=نور').text

def test_schedule_revision_trash_and_private_preview(workspace):
    app,c,csrf=workspace
    with app.app_context():
        original=store.get_item('article','the-depth-of-a-window',False)
        future=(datetime.now(timezone.utc)+timedelta(days=2)).isoformat()
        changed=dict(original,title='A private scheduled article')
        store.save_item('article',original['slug'],changed,True,0,future)
        assert store.get_item('article',original['slug']) is None
        revision=store.db().execute('SELECT id FROM revisions ORDER BY id DESC LIMIT 1').fetchone()[0]
    path='/journal/'+original['slug']+'/'
    assert c.get(path).status_code==404
    assert 'A private scheduled article' not in c.get('/search/?q=private').text
    assert 'A private scheduled article' in c.get('/admin/preview/article/'+original['slug']+'/').text
    visitor=Client(c.application,Response)
    assert visitor.get('/admin/preview/article/'+original['slug']+'/').status_code==302
    assert c.post(f'/admin/revisions/{revision}/restore/',data=dict(csrf_token=csrf)).status_code==302
    with app.app_context():
        restored=store.get_item('article',original['slug'],False)
        assert restored['title']==original['title'] and restored['status']=='draft'
        store.trash_item('article',original['slug'])
        assert store.get_item('article',original['slug'],False) is None
    assert c.get('/admin/revisions/').status_code==200
    assert c.post('/admin/trash/article/'+original['slug']+'/restore/',data=dict(csrf_token=csrf)).status_code==302
    with app.app_context(): assert store.get_item('article',original['slug'],False)['status']=='draft'
    assert c.get(path).status_code==404

def test_editorial_operations_and_export_secrets(workspace):
    app,c,csrf=workspace
    assert c.post('/admin/tasks/',data=dict(csrf_token=csrf,title='Select the courtyard photographs',state='doing',due='2027-01-15')).status_code==302
    assert 'Select the courtyard photographs' in c.get('/admin/tasks/').text
    assert c.post('/admin/media/hero/',data=dict(csrf_token=csrf,title='Studio courtyard',alt='Sunlit architectural courtyard',caption='A study of light')).status_code==302
    assert 'Sunlit architectural courtyard' in c.get('/').text
    assert c.post('/admin/content/article/bulk/',data=dict(csrf_token=csrf,selected=['the-depth-of-a-window','three-materials-one-room'],action='draft')).status_code==302
    assert c.get('/journal/three-materials-one-room/').status_code==404
    old_category=ARTICLES[0]['category']
    assert c.post('/admin/taxonomy/',data=dict(csrf_token=csrf,old=old_category,new='New editorial category')).status_code==302
    with app.app_context():
        assert store.get_item('article',ARTICLES[0]['slug'],False)['category']=='New editorial category'
        secret=store.meta('password_hash')
    exported=c.get('/admin/export/')
    data=json.loads(exported.data)
    assert data['format']=='astan-editorial-v1' and len(data['content'])>40
    assert secret not in exported.text and 'password_hash' not in exported.text and 'session.key' not in exported.text
    assert c.post('/admin/tasks/',data=dict(title='CSRF')).status_code==400

@pytest.mark.parametrize('preview_columns',[False,True])
def test_upgrade_preserves_original_schema_and_owner_state(tmp_path,preview_columns):
    root=tmp_path/'legacy';root.mkdir()
    connection=sqlite3.connect(root/'content.sqlite3')
    connection.executescript('CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);CREATE TABLE content(kind TEXT NOT NULL,slug TEXT NOT NULL,payload TEXT NOT NULL,published INTEGER NOT NULL,position INTEGER NOT NULL,updated TEXT NOT NULL,PRIMARY KEY(kind,slug));')
    for key,value in [('seeded',True),('password_hash','owner-password-hash'),('auth_version',9),('settings',dict(brand='Owner studio'))]:
        connection.execute('INSERT INTO meta VALUES(?,?)',(key,json.dumps(value)))
    connection.execute('INSERT INTO content VALUES(?,?,?,?,?,?)',('article','owner-article',json.dumps(dict(title='Owner content',image='hero')),0,0,store.now()))
    if preview_columns:
        for column,definition in [('publish_at','TEXT'),('deleted_at','TEXT'),('archived','INTEGER DEFAULT 0')]: connection.execute('ALTER TABLE content ADD COLUMN '+column+' '+definition)
    connection.commit();connection.close()
    app=create_app({'TESTING':True,'ASTAN_DATA_DIR':root})
    with app.app_context():
        assert store.meta('password_hash')=='owner-password-hash' and store.meta('auth_version')==9
        assert store.meta('settings')['brand']=='Owner studio'
        assert store.get_item('article','owner-article',False)['title']=='Owner content'
        assert len(store.db().execute('PRAGMA table_info(content)').fetchall())==(9 if preview_columns else 6)
        item=store.get_item('article','owner-article',False)
        future=(datetime.now(timezone.utc)+timedelta(days=3)).isoformat()
        store.save_item('article','owner-article',item,True,0,future)
        assert store.get_item('article','owner-article',False)['status']=='scheduled'
        assert store.get_item('article','owner-article') is None
        store.db().execute("DELETE FROM content WHERE slug='materials'");store.db().commit()
    reopened=create_app({'TESTING':True,'ASTAN_DATA_DIR':root})
    with reopened.app_context():
        assert store.get_item('page','materials',False) is None
        # The preceding release can still write its original six-column records.
        if not preview_columns:
            store.db().execute('INSERT INTO content VALUES(?,?,?,?,?,?)',('page','legacy-write','{}',0,0,store.now()));store.db().commit()
