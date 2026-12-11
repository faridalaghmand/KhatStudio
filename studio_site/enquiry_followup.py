"""Default copy and editor fields for the consultation receipt."""

FOLLOWUP_FIELDS = (
    ('reply_from', 'چه کسی پاسخ می‌دهد؟', 120),
    ('reply_window', 'زمان پاسخ‌گویی', 120),
    ('next_step', 'بعد از ثبت درخواست چه می‌شود؟', 400),
    ('preparation', 'برای گفت‌وگوی اول چه آماده کنند؟', 400),
)

FOLLOWUP_DEFAULTS = {
    'fa': {
        'reply_from': 'تیم استودیو خط',
        'next_step': 'خلاصهٔ پروژه را بررسی می‌کنیم و از همان راهی که ثبت کردید با شما تماس می‌گیریم.',
        'preparation': 'سه اولویت پروژه را یادداشت کنید. اگر عکس یا نقشه‌ای از فضا دارید، آن را هم آماده کنید.',
    },
    'en': {
        'reply_from': 'The Khat Studio team',
        'next_step': 'We’ll review your brief and follow up using the contact details you provided.',
        'preparation': 'Note your top three priorities and gather any photos or plans you have.',
    },
    'fr': {
        'reply_from': 'L’équipe du studio Khat',
        'next_step': 'Nous examinerons votre projet et vous recontacterons aux coordonnées indiquées.',
        'preparation': 'Notez vos trois priorités et rassemblez les photos ou plans dont vous disposez.',
    },
    'it': {
        'reply_from': 'Il team dello studio Khat',
        'next_step': 'Esamineremo il progetto e ti ricontatteremo ai recapiti indicati.',
        'preparation': 'Annota le tue tre priorità e raccogli le foto o le planimetrie che hai a disposizione.',
    },
}

REPLY_WINDOW_EXAMPLES = {
    'fa': 'نمونه: تا دو روز کاری',
    'en': 'Example: within two business days',
    'fr': 'Exemple : sous deux jours ouvrés',
    'it': 'Esempio: entro due giorni lavorativi',
}
