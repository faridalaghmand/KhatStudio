const thread = document.querySelector('[data-staff-thread]');

if (thread) {
  const log = thread.querySelector('[data-staff-log]');
  const state = thread.querySelector('[data-staff-state]');
  const syncStatus = thread.querySelector('[data-staff-sync]');
  const reply = thread.querySelector('#support-reply');
  const toggle = document.querySelector('[data-staff-toggle]');
  const moreLink = thread.querySelector('[data-staff-more]');
  const timeFormat = new Intl.DateTimeFormat('fa-IR', {
    dateStyle: 'short', timeStyle: 'short', timeZone: 'Asia/Tehran',
  });
  let cursor = Number(log.lastElementChild?.dataset.messageId) || 0;
  let syncing = false;
  let signedIn = true;

  function append(message) {
    if (message.id <= cursor) return;
    cursor = message.id;
    const item = document.createElement('article');
    item.className = 'support-staff-message support-staff-' + message.author;
    item.dataset.messageId = message.id;
    const meta = document.createElement('p');
    const author = document.createElement('strong');
    author.textContent = message.author === 'studio' ? 'تیم استودیو' : 'بازدیدکننده';
    const stamp = document.createElement('time');
    stamp.dateTime = message.created;
    stamp.textContent = timeFormat.format(new Date(message.created));
    const content = document.createElement('div');
    content.dir = 'auto';
    content.textContent = message.body;
    meta.append(author, stamp);
    item.append(meta, content);
    log.append(item);
  }

  async function sync() {
    if (syncing || document.hidden || !signedIn) return;
    syncing = true;
    try {
      let result;
      do {
        const response = await fetch(thread.dataset.feed + '?after=' + cursor, {
          cache: 'no-store', headers: {'Accept': 'application/json'},
        });
        if (response.redirected) {
          signedIn = false;
          syncStatus.textContent = 'نشست مدیریت پایان یافت. صفحه را تازه کنید و دوباره وارد شوید.';
          syncStatus.hidden = false;
          return;
        }
        if (!response.ok) throw new Error('Unable to load messages');
        result = await response.json();
        const nearEnd = log.scrollHeight - log.scrollTop - log.clientHeight < 64;
        for (const message of result.messages) append(message);
        if (nearEnd && result.messages.length) log.scrollTop = log.scrollHeight;
      } while (result.more);
      state.textContent = result.closed ? 'گفت‌وگو بسته است' : 'گفت‌وگو باز است';
      reply.hidden = result.closed;
      toggle.value = result.closed ? 'open' : 'closed';
      toggle.textContent = result.closed ? 'باز کردن گفت‌وگو' : 'بستن گفت‌وگو';
      if (moreLink) moreLink.hidden = true;
      syncStatus.hidden = true;
    } catch {
      syncStatus.textContent = 'دریافت پیام‌های تازه موقتاً قطع شده است.';
      syncStatus.hidden = false;
    } finally {
      syncing = false;
    }
  }

  log.scrollTop = log.scrollHeight;
  if (moreLink) void sync();
  document.addEventListener('visibilitychange', () => void sync());
  window.setInterval(() => void sync(), 8000);
}
