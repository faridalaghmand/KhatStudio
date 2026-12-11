import ast
import os
import pytest
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit

from werkzeug.middleware.dispatcher import DispatcherMiddleware
from werkzeug.test import Client
from werkzeug.wrappers import Response
from astan import create_app
from astan.content import PROJECTS, SERVICES, ARTICLES
from astan.collections import PAGES as EXTRA_PAGES, ARTICLES as EXTRA_ARTICLES

ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(autouse=True)
def isolated_content(monkeypatch,tmp_path):
    monkeypatch.setenv('ARCHITECTURE_DATA_DIR',str(tmp_path/'astan'))


def client():
    return Client(create_app(),Response)


def pages():
    return ['/']+['/'+name+'/' for name in ['projects','services','journal','about','approach','faq','contact','privacy','search']]+['/projects/'+p['slug']+'/' for p in PROJECTS]+['/services/'+s['slug']+'/' for s in SERVICES]+['/journal/'+a['slug']+'/' for a in ARTICLES+EXTRA_ARTICLES]+[p['path'] for p in EXTRA_PAGES]


class Links(HTMLParser):
    def __init__(self):
        super().__init__();self.urls=set();self.images=[]

    def handle_starttag(self,tag,attrs):
        values=dict(attrs)
        for name in ['href','src','data-lightbox','data-service-image']:
            value=values.get(name,'')
            if value.startswith('/'):
                self.urls.add(value.split('#')[0])
        if tag=='img':
            self.images.append(values)


def test_all_pages_local_assets_and_internal_links_are_available():
    browser=client();parser=Links()
    for path in pages():
        response=browser.get(path)
        assert response.status_code==200,path
        assert '<html lang="fa" dir="rtl">' in response.text
        assert response.text.count('<h1')==1,path
        assert response.headers['Cache-Control']=='no-store'
        assert response.headers['X-Robots-Tag']=='noindex, follow'
        parser.feed(response.text)
    assert len(pages())==50
    for path in parser.urls:
        response=browser.get(path)
        assert response.status_code==200,path
        if urlsplit(path).path.endswith('.mjs'):
            assert 'javascript' in response.content_type
    assert all(image.get('alt') for image in parser.images)


def test_no_missing_detail_falls_back_to_a_successful_landing_page():
    browser=client()
    for path in ['/projects/missing/','/journal/missing/','/services/missing/','/not-a-page']:
        assert browser.get(path).status_code==404,path
    for path in ['/contact/','/projects/','/']:
        assert browser.post(path,data={'name':'not-transmitted'}).status_code==405
    response=browser.get('/contact/?service=interiors')
    assert 'value="interiors" checked' in response.text
    assert browser.get('/contact/?service=%3Cscript%3E').status_code==200


def test_source_and_security_policy_keep_the_app_local_and_isolated(monkeypatch):
    monkeypatch.setenv('ARCHITECTURE_ENV','production')
    from wsgi import application
    assert application.name=='astan'
    response=client().get('/')
    policy=response.headers['Content-Security-Policy']
    assert "script-src 'self'" in policy and "form-action 'none'" in policy and "frame-ancestors 'none'" in policy
    assert 'unsafe-inline' not in policy


def test_article_navigation_targets_are_real_and_reading_content_is_substantial():
    browser=client()
    for article in ARTICLES:
        response=browser.get('/journal/'+article['slug']+'/')
        assert len(article['sections'])>=4
        assert sum(len(body.split()) for _,_,body in article['sections'])>300
        for section,_,_ in article['sections']:
            assert f'href="#{section}"' in response.text and f'id="{section}"' in response.text
