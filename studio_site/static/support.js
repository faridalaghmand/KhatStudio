const widget = document.querySelector('[data-support-widget]');

if (widget) {
  const panel = widget.querySelector('dialog');
  const launch = widget.querySelector('[data-support-launch]');
  const close = widget.querySelector('[data-support-close]');
  const indicator = widget.querySelector('[data-support-indicator]');
  const log = widget.querySelector('[data-support-log]');
  const scroll = widget.querySelector('[data-support-scroll]');
  const onboarding = widget.querySelector('[data-support-onboarding]');
  const history = widget.querySelector('[data-support-history]');
  const closed = widget.querySelector('[data-support-closed]');
  const start = widget.querySelector('[data-support-start]');
  const reply = widget.querySelector('[data-support-reply]');
  const error = widget.querySelector('[data-support-error-box]');
  const loading = widget.querySelector('[data-support-loading]');
  const retry = widget.querySelector('[data-support-retry]');
  const topics = [...widget.querySelectorAll('[data-topic]')];

  const base = widget.dataset.api;
  const storePrefix = 'khatstudio.support.';
  const locale = document.documentElement.lang || 'fa';
  const dateFormat = new Intl.DateTimeFormat(locale, {hour: 'numeric', minute: '2-digit'});
  let seen = Number(readSetting('seen')) || 0;
  let last = 0;
  let latestReply = 0;
  let csrf = '';
  let syncing = false;
  let sending = false;
  let hasThread = readSetting('started') === 'yes';
  const submissionIds = new WeakMap();

  function readSetting(key) {
    try {
      return sessionStorage.getItem(storePrefix + key);
    } catch {
      return null;
    }
  }

  function writeSetting(key, value) {
    try {
      sessionStorage.setItem(storePrefix + key, value);
    } catch {
      // A browser can block storage and still use the conversation during this visit.
    }
  }

  function showError(text = '', allowRetry = false) {
    error.textContent = text;
    error.hidden = !text;
    retry.hidden = !allowRetry;
  }

  function noteReplies() {
    if (panel.open && !document.hidden && latestReply > seen) {
      seen = latestReply;
      writeSetting('seen', String(seen));
    }
    indicator.hidden = latestReply <= seen;
  }

  function appendMessage(message) {
    if (message.id <= last) return false;
    last = message.id;
    if (message.author === 'studio') latestReply = message.id;

    const item = document.createElement('article');
    item.className = 'support-bubble support-message support-' + message.author;
    const meta = document.createElement('div');
    meta.className = 'support-message-meta';
    const author = document.createElement('strong');
    author.textContent = message.author === 'visitor' ? widget.dataset.visitorLabel : widget.dataset.studioLabel;
    const stamp = document.createElement('time');
    stamp.dateTime = message.created;
    stamp.textContent = dateFormat.format(new Date(message.created));
    const body = document.createElement('p');
    body.dir = 'auto';
    body.textContent = message.body;
    meta.append(author, stamp);
    item.append(meta, body);
    log.append(item);
    return true;
  }

  function update(result) {
    const atBottom = scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight < 80;
    const first = history.hidden && result.started;
    if (result.csrf) csrf = result.csrf;
    hasThread = result.started;
    writeSetting('started', hasThread ? 'yes' : 'no');
    onboarding.hidden = hasThread;
    history.hidden = !hasThread;
    reply.hidden = !hasThread;
    closed.hidden = !result.closed;

    if (!hasThread && last) {
      log.replaceChildren();
      last = 0;
      latestReply = 0;
    }

    let added = false;
    for (const message of result.messages) {
      if (appendMessage(message)) added = true;
    }
    if ((first || added) && (atBottom || first)) scroll.scrollTop = scroll.scrollHeight;
    noteReplies();
  }

  async function requestSession() {
    const response = await fetch(base + '/session/?after=' + last, {
      cache: 'no-store',
      headers: {'Accept': 'application/json'},
    });
    if (!response.ok) throw new Error('Unable to load chat');
    return response.json();
  }

  async function sync({showFailure = false} = {}) {
    if (syncing || sending) return;
    syncing = true;
    loading.hidden = Boolean(csrf);
    try {
      let result = await requestSession();
      update(result);
      while (result.more && panel.open) {
        result = await requestSession();
        update(result);
      }
      if (showFailure) showError();
    } catch {
      if (showFailure) showError(widget.dataset.error, true);
    } finally {
      loading.hidden = true;
      syncing = false;
    }
  }

  function openPanel() {
    panel.show();
    close.focus({preventScroll: true});
    launch.setAttribute('aria-expanded', 'true');
    noteReplies();
    if (hasThread) scroll.scrollTop = scroll.scrollHeight;
    void sync({showFailure: !csrf});
  }

  function closePanel() {
    panel.close();
    launch.setAttribute('aria-expanded', 'false');
    launch.focus();
  }

  launch.setAttribute('role', 'button');
  launch.setAttribute('aria-controls', panel.id);
  launch.setAttribute('aria-expanded', 'false');
  launch.addEventListener('click', event => {
    event.preventDefault();
    if (panel.open) closePanel();
    else openPanel();
  });
  launch.addEventListener('keydown', event => {
    if (event.key === ' ') {
      event.preventDefault();
      launch.click();
    }
  });
  close.addEventListener('click', closePanel);
  panel.addEventListener('cancel', event => {
    event.preventDefault();
    closePanel();
  });
  panel.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !event.defaultPrevented) {
      event.preventDefault();
      closePanel();
    }
  });
  retry.addEventListener('click', () => void sync({showFailure: true}));

  for (const topic of topics) {
    topic.addEventListener('click', () => {
      for (const option of topics) option.setAttribute('aria-pressed', String(option === topic));
      for (const guidance of widget.querySelectorAll('[data-support-guidance]')) {
        guidance.hidden = guidance.dataset.supportGuidance !== topic.dataset.topic;
      }
      start.elements.topic.value = topic.dataset.topic;
      submissionIds.delete(start);
      start.hidden = false;
      showError();
    });
  }

  function nonce(form) {
    if (!submissionIds.has(form)) {
      const value = Array.from(crypto.getRandomValues(new Uint8Array(16)),
        byte => byte.toString(16).padStart(2, '0')).join('');
      submissionIds.set(form, value);
    }
    return submissionIds.get(form);
  }

  async function send(event) {
    event.preventDefault();
    if (sending) return;
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form));
    data.nonce = nonce(form);
    sending = true;
    const button = form.querySelector('button[type=submit]');
    button.disabled = true;
    showError();
    try {
      if (!csrf) {
        update(await requestSession());
      }
      const submit = () => fetch(base + '/messages/?after=' + last, {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'Accept': 'application/json', 'X-CSRF-Token': csrf},
        body: JSON.stringify(data),
      });
      let response = await submit();
      if (response.status === 403) {
        update(await requestSession());
        response = await submit();
      }
      if (!response.ok) {
        const result = await response.json().catch(() => ({}));
        const messages = {details: widget.dataset.detailsError, rate: widget.dataset.rateError};
        showError(messages[result.error] || widget.dataset.error);
        return;
      }
      update(await response.json());
      submissionIds.delete(form);
      form.reset();
      scroll.scrollTop = scroll.scrollHeight;
      if (panel.open) reply.elements.message.focus({preventScroll: true});
    } catch {
      showError(widget.dataset.error);
    } finally {
      sending = false;
      button.disabled = false;
    }
  }

  for (const form of [start, reply]) {
    form.addEventListener('submit', send);
    form.addEventListener('input', () => submissionIds.delete(form));
  }
  document.addEventListener('visibilitychange', () => {
    if (!widget.hidden && !document.hidden && (panel.open || hasThread)) {
      noteReplies();
      void sync();
    }
  });

  window.setTimeout(() => {
    widget.hidden = false;
    if (!document.hidden && hasThread) void sync();
    window.setInterval(() => {
      if (!document.hidden && hasThread) void sync();
    }, 9000);
  }, 10000);
}
