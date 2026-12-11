"""Private support conversations shared by the public site and studio workspace."""

from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from hmac import compare_digest, new
import re
import secrets
import sqlite3
from time import time

from flask import (
    Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for,
)

from astan.admin import protected
from . import valid_contact


public = Blueprint('support', __name__, url_prefix='/support-chat')
TOPICS = {
    'project': 'مشاوره پروژه',
    'services': 'خدمات طراحی',
    'other': 'پرسش دیگر',
}
HISTORY_BATCH = 100


@contextmanager
def connection(*, write=False):
    database = sqlite3.connect(current_app.config['SUPPORT_DATABASE'])
    database.row_factory = sqlite3.Row
    try:
        database.execute('PRAGMA foreign_keys = ON')
        if write:
            database.execute('BEGIN IMMEDIATE')
        yield database
        if write:
            database.commit()
    finally:
        database.close()


def install(app, cms, data_directory):
    database_path = data_directory / 'support.sqlite3'
    for instance in (app, cms):
        instance.config.update(SUPPORT_DATABASE=database_path, SUPPORT_CHAT_ENABLED=True)
    with app.app_context(), connection() as database:
        database.executescript('''
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY,
                visitor TEXT NOT NULL UNIQUE,
                network_key TEXT NOT NULL,
                name TEXT NOT NULL,
                contact TEXT NOT NULL,
                topic TEXT NOT NULL,
                opened INTEGER NOT NULL,
                updated INTEGER NOT NULL,
                closed INTEGER NOT NULL DEFAULT 0,
                staff_read INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY,
                conversation_id INTEGER NOT NULL REFERENCES conversations(id),
                author TEXT NOT NULL CHECK(author IN ('visitor', 'studio')),
                body TEXT NOT NULL,
                created INTEGER NOT NULL,
                nonce TEXT NOT NULL,
                UNIQUE(conversation_id, author, nonce)
            );
            CREATE INDEX IF NOT EXISTS messages_conversation ON messages(conversation_id, id);
            CREATE INDEX IF NOT EXISTS conversations_network ON conversations(network_key, opened);
            CREATE INDEX IF NOT EXISTS conversations_inbox ON conversations(closed, updated DESC, id DESC);
        ''')
    app.register_blueprint(public)
    cms.add_url_rule('/admin/support/', 'admin.support_inbox', inbox)
    cms.add_url_rule('/admin/support/<int:conversation_id>/', 'admin.support_thread', thread)
    cms.add_url_rule('/admin/support/<int:conversation_id>/reply/', 'admin.support_reply', reply, methods=['POST'])
    cms.add_url_rule('/admin/support/<int:conversation_id>/status/', 'admin.support_status', status, methods=['POST'])
    cms.add_url_rule('/admin/support/<int:conversation_id>/messages/', 'admin.support_messages', staff_messages)


def timestamp(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat()


def message_page(database, conversation, after):
    if conversation is None:
        return {'started': False, 'closed': False, 'messages': [], 'more': False}
    rows = database.execute(
        'SELECT id, author, body, created FROM messages WHERE conversation_id = ? AND id > ? '
        'ORDER BY id LIMIT ?',
        (conversation['id'], after, HISTORY_BATCH + 1),
    ).fetchall()
    return {
        'started': True,
        'closed': bool(conversation['closed']),
        'messages': [dict(row, created=timestamp(row['created'])) for row in rows[:HISTORY_BATCH]],
        'more': len(rows) > HISTORY_BATCH,
    }


def visitor_conversation(database):
    return database.execute('SELECT * FROM conversations WHERE visitor = ?', (session.get('support_visitor'),)).fetchone()


def cursor():
    return min(max(0, request.args.get('after', 0, type=int)), 2**63 - 1)


@public.after_request
def private_response(response):
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Robots-Tag'] = 'noindex, nofollow'
    return response


@public.get('/session/')
def visitor_session():
    if 'support_visitor' not in session:
        session['support_visitor'] = secrets.token_urlsafe(32)
    if 'support_csrf' not in session:
        session['support_csrf'] = secrets.token_urlsafe(32)
    with connection() as database:
        return dict(message_page(database, visitor_conversation(database), cursor()), csrf=session['support_csrf'])


@public.post('/messages/')
def visitor_message():
    csrf = session.get('support_csrf', '')
    sent = request.headers.get('X-CSRF-Token', '')
    if not csrf or not session.get('support_visitor') or not compare_digest(csrf.encode(), sent.encode()):
        return {'error': 'session'}, 403
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return {'error': 'input'}, 422

    body = field(payload, 'message')
    nonce = field(payload, 'nonce')
    if not 1 <= len(body) <= 1000 or not re.fullmatch(r'[a-f0-9]{32}', nonce):
        return {'error': 'input'}, 422

    now = int(time())
    with connection(write=True) as database:
        conversation = visitor_conversation(database)
        if conversation is None:
            name, contact, topic = (field(payload, value) for value in ('name', 'contact', 'topic'))
            if not (2 <= len(name) <= 100 and len(contact) <= 160 and valid_contact(contact) and topic in TOPICS):
                return {'error': 'details'}, 422
            network_key = new(
                current_app.secret_key, (request.remote_addr or 'unknown').encode(), sha256,
            ).hexdigest()
            starts = database.execute(
                'SELECT COUNT(*) FROM conversations WHERE network_key = ? AND opened >= ?',
                (network_key, now - 3600),
            ).fetchone()[0]
            if starts >= 20:
                return {'error': 'rate'}, 429
            conversation_id = database.execute(
                'INSERT INTO conversations (visitor, network_key, name, contact, topic, opened, updated) '
                'VALUES (?, ?, ?, ?, ?, ?, ?)',
                (session['support_visitor'], network_key, name, contact, topic, now, now),
            ).lastrowid
        else:
            conversation_id = conversation['id']
            duplicate = database.execute(
                "SELECT 1 FROM messages WHERE conversation_id = ? AND author = 'visitor' AND nonce = ?",
                (conversation_id, nonce),
            ).fetchone()
            if duplicate:
                return message_page(database, conversation, cursor())
            recent = database.execute(
                "SELECT COUNT(*) FROM messages WHERE conversation_id = ? AND author = 'visitor' AND created >= ?",
                (conversation_id, now - 60),
            ).fetchone()[0]
            if recent >= 15:
                return {'error': 'rate'}, 429

        database.execute(
            "INSERT INTO messages (conversation_id, author, body, created, nonce) VALUES (?, 'visitor', ?, ?, ?)",
            (conversation_id, body, now, nonce),
        )
        database.execute('UPDATE conversations SET updated = ?, closed = 0 WHERE id = ?', (now, conversation_id))
        return message_page(database, visitor_conversation(database), cursor())


def field(payload, key):
    value = payload.get(key)
    return value.strip() if isinstance(value, str) else ''


def staff_conversation(database, conversation_id):
    conversation = database.execute('SELECT * FROM conversations WHERE id = ?', (conversation_id,)).fetchone()
    if conversation is None:
        abort(404)
    return conversation


def mark_read(database, conversation, result):
    last = max((message['id'] for message in result['messages'] if message['author'] == 'visitor'), default=0)
    if last > conversation['staff_read']:
        database.execute('UPDATE conversations SET staff_read = MAX(staff_read, ?) WHERE id = ?', (last, conversation['id']))
        database.commit()


@protected
def inbox():
    selected = request.args.get('status', 'open')
    if selected not in ('open', 'closed'):
        selected = 'open'
    page = min(max(request.args.get('page', 1, type=int), 1), 100_000)
    with connection() as database:
        rows = database.execute(
            """SELECT c.id, c.name, c.topic, c.updated, m.body AS latest,
                EXISTS(SELECT 1 FROM messages v WHERE v.conversation_id = c.id
                    AND v.author = 'visitor' AND v.id > c.staff_read) AS unread
            FROM conversations c
            JOIN messages m ON m.id = (SELECT MAX(id) FROM messages WHERE conversation_id = c.id)
            WHERE c.closed = ?
            ORDER BY unread DESC, c.updated DESC, c.id DESC LIMIT 31 OFFSET ?""",
            (int(selected == 'closed'), (page - 1) * 30),
        ).fetchall()
    return render_template(
        'support_inbox.html', chats=rows[:30], selected=selected, topics=TOPICS,
        page=page, has_next=len(rows) > 30, timestamp=timestamp,
    )


@protected
def thread(conversation_id):
    with connection() as database:
        conversation = staff_conversation(database, conversation_id)
        result = message_page(database, conversation, cursor())
        # Without JavaScript the page still offers links for the rest of the transcript.
        mark_read(database, conversation, result)
    return render_template(
        'support_thread.html', chat=conversation, topics=TOPICS, messages=result['messages'],
        more=result['more'], timestamp=timestamp, reply_nonce=secrets.token_hex(16),
    )


@protected
def staff_messages(conversation_id):
    with connection() as database:
        conversation = staff_conversation(database, conversation_id)
        result = message_page(database, conversation, cursor())
        mark_read(database, conversation, result)
    return result, {'Cache-Control': 'no-store'}


@protected
def reply(conversation_id):
    body = field(request.form, 'message')
    nonce = field(request.form, 'nonce')
    if not 1 <= len(body) <= 1000 or not re.fullmatch(r'[a-f0-9]{32}', nonce):
        flash('پیام باید بین ۱ تا ۱۰۰۰ نویسه باشد.')
    else:
        with connection(write=True) as database:
            conversation = staff_conversation(database, conversation_id)
            if conversation['closed']:
                flash('برای پاسخ دادن، ابتدا گفت‌وگو را باز کنید.')
            else:
                now = int(time())
                inserted = database.execute(
                    """INSERT INTO messages (conversation_id, author, body, created, nonce)
                    VALUES (?, 'studio', ?, ?, ?) ON CONFLICT(conversation_id, author, nonce) DO NOTHING""",
                    (conversation_id, body, now, nonce),
                )
                if inserted.rowcount:
                    database.execute('UPDATE conversations SET updated = ? WHERE id = ?', (now, conversation_id))
    return redirect(url_for('admin.support_thread', conversation_id=conversation_id, _anchor='support-reply'), code=303)


@protected
def status(conversation_id):
    action = request.form.get('status')
    if action not in ('open', 'closed'):
        abort(400)
    with connection(write=True) as database:
        staff_conversation(database, conversation_id)
        database.execute('UPDATE conversations SET closed = ? WHERE id = ?', (int(action == 'closed'), conversation_id))
    return redirect(url_for('admin.support_thread', conversation_id=conversation_id), code=303)
