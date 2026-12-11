import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from astan import create_app

def test_parent_environment_does_not_select_storage_or_cookie_mode(tmp_path,monkeypatch):
    monkeypatch.setenv('APP_ENV','production')
    monkeypatch.setenv('ASTAN_DATA_DIR',str(tmp_path/'parent-private'))
    monkeypatch.setenv('ARCHITECTURE_DATA_DIR',str(tmp_path/'independent-private'))
    monkeypatch.delenv('ARCHITECTURE_ENV',raising=False)
    app=create_app({'TESTING':True})
    assert app.config['ASTAN_DATA_DIR']==(tmp_path/'independent-private').resolve()
    assert not (tmp_path/'parent-private').exists()
    assert app.config['SESSION_COOKIE_SECURE'] is False
    assert app.config['SESSION_COOKIE_PATH']=='/'
    assert app.config['SESSION_COOKIE_NAME']=='architecture_admin_v1'

def test_project_can_be_relocated_and_imported_from_another_working_directory(tmp_path):
    source=Path(__file__).resolve().parents[1]
    relocated=tmp_path/'relocated-project';relocated.mkdir()
    shutil.copytree(source/'astan',relocated/'astan',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copy2(source/'wsgi.py',relocated/'wsgi.py')
    working=tmp_path/'unrelated-folder';working.mkdir()
    code="""import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from wsgi import application
import astan
client=application.test_client()
home=client.get('/')
print(json.dumps(dict(module=astan.__file__,data=str(application.config['ASTAN_DATA_DIR']),home=home.status_code,admin=client.get('/admin/').headers['Location'],old_prefix=client.get('/astan/').status_code,font='/static/fonts/peyda-vf.woff2' in home.text)))
"""
    environment={k:v for k,v in os.environ.items() if not k.startswith('ARCHITECTURE_') and k not in ['PYTHONPATH','ASTAN_DATA_DIR','APP_ENV']}
    result=subprocess.run([sys.executable,'-c',code,str(relocated)],cwd=working,env=environment,capture_output=True,text=True,check=True)
    values=json.loads(result.stdout)
    assert Path(values['module']).is_relative_to(relocated)
    assert Path(values['data'])==relocated/'instance'
    assert values['home']==200 and values['admin']=='/admin/login/' and values['old_prefix']==404 and values['font']
    assert (relocated/'instance/session.key').is_file()
    assert not (working/'instance').exists()
