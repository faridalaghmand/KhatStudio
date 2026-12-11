"""Shared content and editor for the public studio's multilingual FAQ."""
import json
from pathlib import Path

from flask import flash, redirect, render_template, request, url_for

from astan import store
from astan.content import FAQS as LEGACY_FAQS

FAQ_GROUPS = {'getting-started': 'شروع همکاری', 'services': 'خدمات طراحی', 'process': 'فرایند طراحی',
              'privacy': 'حریم خصوصی'}
EDITOR_LANGUAGES = {'fa': 'فارسی', 'en': 'English', 'fr': 'Français', 'it': 'Italiano'}
LEGACY_GROUPS = {'شروع همکاری': 'getting-started', 'طراحی': 'services', 'فرایند': 'process',
                 'حریم خصوصی': 'privacy'}
DEFAULT_FAQS = json.loads((Path(__file__).parent / 'content' / 'faq.json').read_text(encoding='utf-8'))
MAX_FAQS = 40


def read_faqs():
    records = store.meta('studio_faqs')
    if records is not None:
        return records
    legacy = store.meta('faqs')
    original = [list(record) for record in LEGACY_FAQS]
    if legacy is None or legacy == original:
        return DEFAULT_FAQS

    # Keep edited legacy entries and replace unchanged descriptions of the older studio site.
    entries = []
    retired = {LEGACY_FAQS[index][1] for index in (2, 5, 11)}
    for group, question, answer in legacy:
        if question in retired and [group, question, answer] in original:
            continue
        texts = next((item['texts'] for item in DEFAULT_FAQS if item['texts']['fa'] == [question, answer]),
                     {'fa': [question, answer]})
        entries.append({'group': LEGACY_GROUPS.get(group, 'services'), 'texts': texts})
    return entries


def localized_faqs(records, locale):
    groups = {group: [] for group in FAQ_GROUPS}
    for entry in records:
        texts = entry['texts']
        language = locale if locale in texts else 'fa'
        question, answer = texts[language]
        groups[entry['group']].append((question, answer, language))
    return {group: entries for group, entries in groups.items() if entries}


def manage_faqs():
    errors = {}
    if request.method == 'POST':
        groups = request.form.getlist('category')
        questions = {code: request.form.getlist(f'question_{code}') for code in EDITOR_LANGUAGES}
        answers = {code: request.form.getlist(f'answer_{code}') for code in EDITOR_LANGUAGES}
        columns = (*questions.values(), *answers.values())
        if len(groups) > MAX_FAQS or any(len(values) != len(groups) for values in columns):
            return render_template('studio_faqs.html', records=read_faqs(), titles=FAQ_GROUPS,
                                   languages=EDITOR_LANGUAGES, errors={},
                                   error='فرم معتبر نیست. حداکثر ۴۰ پرسش قابل ذخیره است.'), 400

        records = []
        for index, group in enumerate(groups):
            texts = {}
            for code in EDITOR_LANGUAGES:
                question, answer = questions[code][index].strip(), answers[code][index].strip()
                if question or answer:
                    texts[code] = [question, answer]
            if not texts:
                continue
            if 'fa' not in texts or any(not q or not a or len(q) > 300 or len(a) > 4000 for q, a in texts.values()):
                errors[len(records)] = 'پرسش و پاسخ فارسی و هر ترجمه واردشده را کامل کنید.'
            records.append({'group': group if group in FAQ_GROUPS else 'services', 'texts': texts})

        if not errors:
            store.set_meta('studio_faqs', records)
            flash('پرسش‌های رایج سایت ذخیره شدند.')
            return redirect(url_for('admin.faqs'), code=303)
    else:
        records = read_faqs()
    return render_template('studio_faqs.html', records=records, titles=FAQ_GROUPS, languages=EDITOR_LANGUAGES,
                           errors=errors, error='یکی از پرسش‌ها نیاز به اصلاح دارد.' if errors else ''), 422 if errors else 200
