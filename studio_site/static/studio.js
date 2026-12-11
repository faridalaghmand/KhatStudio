const stage = document.querySelector('.hero-stage');
if (stage) {
  const frames = [...stage.querySelectorAll('.hero-frame')];
  const control = stage.querySelector('.hero-motion');
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  const canObserveVisibility = 'IntersectionObserver' in window;
  let current = 0;
  let visible = !canObserveVisibility;
  let paused = false;
  let timer;

  function showFrame(index) {
    for (const frame of frames) frame.classList.remove('is-departing');
    frames[current].classList.replace('is-active', 'is-departing');
    frames[current].setAttribute('aria-hidden', 'true');
    frames[index].classList.add('is-active');
    frames[index].removeAttribute('aria-hidden');
    current = index;
  }

  function advanceFrame() {
    for (let step = 1; step < frames.length; step++) {
      const next = (current + step) % frames.length;
      if (frames[next].querySelector('img').naturalWidth) {
        showFrame(next);
        return;
      }
    }
  }

  function syncMotion() {
    const running = !reduced.matches && !paused && visible && !document.hidden;
    stage.toggleAttribute('data-motion', running);
    control.hidden = reduced.matches;
    if (running) {
      timer ??= setInterval(advanceFrame, 4500);
    } else {
      clearInterval(timer);
      timer = undefined;
    }
  }

  control.addEventListener('click', () => {
    paused = !paused;
    control.classList.toggle('is-paused', paused);
    control.setAttribute('aria-label', paused ? control.dataset.playLabel : control.dataset.pauseLabel);
    syncMotion();
  });
  reduced.addEventListener('change', syncMotion);
  document.addEventListener('visibilitychange', syncMotion);
  if (canObserveVisibility) {
    const visibility = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      syncMotion();
    });
    visibility.observe(stage);
  }
  syncMotion();
}

const motionElements = document.querySelectorAll('[data-work-motion]');
if (motionElements.length && 'IntersectionObserver' in window) {
  const landingMotion = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.classList.add('motion-seen');
      landingMotion.unobserve(entry.target);
    }
  }, {threshold: .24});
  for (const item of motionElements) landingMotion.observe(item);
}

const gallery = document.querySelector('.moving-gallery');
if (gallery) {
  const control = gallery.querySelector('.gallery-motion');
  const label = control.querySelector('[data-gallery-motion-label]');
  const motionPreference = window.matchMedia('(prefers-reduced-motion: reduce)');
  const syncMotion = () => {
    control.hidden = motionPreference.matches;
    gallery.classList.toggle('is-ready', !motionPreference.matches);
  };
  syncMotion();
  motionPreference.addEventListener('change', syncMotion);

  control.addEventListener('click', () => {
    const paused = gallery.classList.toggle('is-paused');
    label.textContent = paused ? control.dataset.playLabel : control.dataset.pauseLabel;
  });

  for (const row of gallery.querySelectorAll('.gallery-stream')) {
    row.addEventListener('focusout', (event) => {
      if (!row.contains(event.relatedTarget) && gallery.classList.contains('is-ready')) {
        row.scrollTo({left: 0, behavior: 'instant'});
      }
    });
  }

  if ('IntersectionObserver' in window) {
    const visibility = new IntersectionObserver(([entry]) => {
      gallery.classList.toggle('is-visible', entry.isIntersecting);
    });
    visibility.observe(gallery);
  } else {
    gallery.classList.add('is-visible');
  }
}

const palette = document.querySelector('.landing-palette');
if (palette) {
  const choices = [...palette.querySelectorAll('[data-material]')];
  const views = [...palette.querySelectorAll('[data-material-view]')];
  const notes = [...palette.querySelectorAll('[data-material-note]')];
  for (const choice of choices) {
    choice.addEventListener('click', () => {
      const key = choice.dataset.material;
      for (const button of choices) button.setAttribute('aria-pressed', String(button === choice));
      for (const view of views) {
        const active = view.dataset.materialView === key;
        view.classList.toggle('is-active', active);
        view.setAttribute('aria-hidden', String(!active));
      }
      for (const note of notes) note.hidden = note.dataset.materialNote !== key;
    });
  }
}

const serviceSwitcher = document.querySelector('[data-services-switcher]');
if (serviceSwitcher) {
  const tablist = serviceSwitcher.querySelector('[role=tablist]');
  const tabs = [...tablist.querySelectorAll('[role=tab]')];
  const panels = tabs.map(tab => document.getElementById(tab.getAttribute('aria-controls')));

  const desktop = window.matchMedia('(min-width: 761px)');
  const setOrientation = () => tablist.setAttribute('aria-orientation', desktop.matches ? 'vertical' : 'horizontal');
  setOrientation();
  desktop.addEventListener('change', setOrientation);

  function selectTab(index, animate = true) {
    for (const [i, tab] of tabs.entries()) {
      const selected = index === i;
      tab.setAttribute('aria-selected', String(selected));
      tab.tabIndex = selected ? 0 : -1;
      panels[i].hidden = !selected;
      panels[i].classList.toggle('is-switching', selected && animate);
    }
  }

  selectTab(0, false);
  tablist.hidden = false;
  for (const [index, tab] of tabs.entries()) {
    tab.addEventListener('click', () => selectTab(index));
    tab.addEventListener('keydown', event => {
      const direction = getComputedStyle(tablist).direction === 'rtl' ? -1 : 1;
      const offsets = tablist.getAttribute('aria-orientation') === 'vertical'
        ? {ArrowDown:1, ArrowUp:-1}
        : {ArrowRight:direction, ArrowLeft:-direction};

      let next;
      if (event.key in offsets) next = (index + offsets[event.key] + tabs.length) % tabs.length;
      else if (event.key === 'Home') next = 0;
      else if (event.key === 'End') next = tabs.length - 1;
      else return;

      event.preventDefault();
      selectTab(next);
      tabs[next].focus();
    });
  }
}

const journalToc = document.querySelector('[data-journal-toc]');
if (journalToc) {
  const compact = window.matchMedia('(max-width: 860px)');
  const links = journalToc.querySelectorAll('nav a');
  const fitToc = () => { journalToc.open = !compact.matches; };
  const markSection = () => {
    for (const link of links) {
      if (link.hash === location.hash) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
  };
  fitToc();
  markSection();
  compact.addEventListener('change', fitToc);
  window.addEventListener('hashchange', markSection);
  journalToc.querySelector('nav').addEventListener('click', (event) => {
    if (compact.matches && event.target.closest('a')) journalToc.open = false;
  });
}

const copyArticle = document.querySelector('[data-journal-copy]');
if (copyArticle && navigator.clipboard) {
  const status = document.querySelector('[data-journal-copy-status]');
  copyArticle.hidden = false;
  copyArticle.addEventListener('click', async () => {
    const url = new URL(location.href);
    url.hash = '';
    status.textContent = '';
    try {
      await navigator.clipboard.writeText(url.href);
      status.textContent = copyArticle.dataset.copied;
    } catch {
      status.textContent = copyArticle.dataset.copyError;
    }
  });
}

const projectGallery = document.querySelector('.project-gallery-dialog');
if (projectGallery && typeof projectGallery.showModal === 'function') {
  const project = projectGallery.closest('.portfolio-detail');
  const fallback = project.querySelector('#project-gallery');
  const photos = [...fallback.querySelectorAll('figure')];
  const showAll = project.querySelector('.project-photos-all');
  const stage = projectGallery.querySelector('.project-gallery-stage');
  const image = stage.querySelector('img');
  const count = projectGallery.querySelector('[data-project-gallery-count]');
  const caption = projectGallery.querySelector('[data-project-gallery-caption]');
  const number = new Intl.NumberFormat(document.documentElement.lang);
  const rtl = getComputedStyle(projectGallery).direction === 'rtl';
  let index = 0;
  let launcher = showAll;
  let touchStart;

  function showPhoto(next) {
    index = (next + photos.length) % photos.length;
    const photo = photos[index];
    image.alt = photo.querySelector('img').alt;
    image.src = photo.querySelector('a').href;
    count.textContent = `${number.format(index + 1)} / ${number.format(photos.length)}`;
    caption.textContent = photo.querySelector('figcaption').textContent;
  }

  function openGallery(next, trigger) {
    showPhoto(next);
    if (projectGallery.open) return;
    launcher = trigger;
    projectGallery.showModal();
  }

  for (const trigger of project.querySelectorAll('[data-project-photo]')) {
    trigger.setAttribute('aria-haspopup', 'dialog');
    trigger.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      openGallery(Number(trigger.dataset.projectPhoto), trigger);
    });
  }

  for (const button of projectGallery.querySelectorAll('[data-gallery-step]')) {
    button.hidden = photos.length < 2;
    button.addEventListener('click', () => showPhoto(index + Number(button.dataset.galleryStep)));
  }

  projectGallery.addEventListener('keydown', event => {
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
    event.preventDefault();
    showPhoto(index + ((event.key === 'ArrowRight') !== rtl ? 1 : -1));
  });
  projectGallery.addEventListener('close', () => launcher.focus({preventScroll: true}));
  stage.addEventListener('touchstart', event => {
    touchStart = event.touches.length === 1 ? event.touches[0] : null;
  }, {passive: true});
  stage.addEventListener('touchend', event => {
    if (!touchStart || event.touches.length) return;
    const touch = event.changedTouches[0];
    const dx = touch.clientX - touchStart.clientX;
    const dy = touch.clientY - touchStart.clientY;
    touchStart = null;
    if (Math.abs(dx) > 44 && Math.abs(dx) > Math.abs(dy) * 1.4) {
      showPhoto(index + ((dx > 0) === rtl ? 1 : -1));
    }
  }, {passive: true});

  function openGalleryHash() {
    const target = location.hash.slice(1);
    const photoIndex = photos.findIndex(photo => photo.id === target);
    if (target === fallback.id || photoIndex !== -1) openGallery(Math.max(photoIndex, 0), showAll);
  }

  fallback.hidden = true;
  openGalleryHash();
  window.addEventListener('hashchange', openGalleryHash);
}

const consultation = document.querySelector('#consultation');
if (consultation && typeof consultation.showModal === 'function') {
  for (const trigger of document.querySelectorAll('[data-consultation-open]')) {
    trigger.addEventListener('click', () => consultation.showModal());
    trigger.hidden = false;
  }
  for (const fallback of document.querySelectorAll('[data-consultation-fallback]')) fallback.hidden = true;

  consultation.addEventListener('click', (event) => {
    if (event.target === consultation) consultation.close();
  });
}

for (const panel of document.querySelectorAll('[data-enquiry-panel]')) {
  const form = panel.querySelector('[data-consultation-form]');
  const formTitle = panel.querySelector('[data-consultation-form-title]');
  const success = panel.querySelector('[data-consultation-success]');
  const alert = form.querySelector('.form-alert');
  const validationError = alert.textContent;
  const submit = form.querySelector('[type=submit]');
  const fields = [...form.querySelectorAll('[required]')];

  function showErrors(errors) {
    for (const field of fields) {
      const message = document.getElementById(field.id + '-error');
      message.textContent = errors[field.name] || '';
      message.hidden = !message.textContent;
      if (message.hidden) {
        field.removeAttribute('aria-invalid');
        field.removeAttribute('aria-describedby');
      } else {
        field.setAttribute('aria-invalid', 'true');
        field.setAttribute('aria-describedby', message.id);
      }
    }
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (submit.disabled) return;
    showErrors({});
    alert.hidden = true;
    submit.disabled = true;
    form.setAttribute('aria-busy', 'true');
    try {
      const response = await fetch(form.action, {
        method: 'POST', headers: {Accept: 'application/json'}, body: new FormData(form),
      });
      if (!response.ok && response.status !== 422) throw new Error('Consultation submission failed');
      const result = await response.json();
      if (response.status === 422) {
        showErrors(result.errors);
        alert.textContent = validationError;
        alert.hidden = false;
        form.querySelector('[aria-invalid=true]')?.focus();
      } else {
        form.reset();
        form.elements.namedItem('submission').defaultValue = result.submission;
        success.querySelector('[data-consultation-reference]').textContent = result.reference;
        form.hidden = true;
        if (formTitle) formTitle.hidden = true;
        success.hidden = false;
        success.querySelector('h3').focus();
      }
    } catch {
      alert.textContent = form.dataset.submissionError;
      alert.hidden = false;
    } finally {
      submit.disabled = false;
      form.removeAttribute('aria-busy');
    }
  });

  success.querySelector('[data-consultation-reset]').addEventListener('click', () => {
    success.hidden = true;
    if (formTitle) formTitle.hidden = false;
    form.hidden = false;
    fields[0].focus();
  });
}

for (const link of document.querySelectorAll('[data-language-link]')) {
  link.addEventListener('click', () => {
    const target = new URL(link.href);
    target.hash = location.hash;
    link.href = target.href;
  });
}

const languageSwitch = document.querySelector('.language-switch');
if (languageSwitch) {
  document.addEventListener('click', (event) => {
    if (languageSwitch.open && !languageSwitch.contains(event.target)) languageSwitch.open = false;
  });
  languageSwitch.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && languageSwitch.open) {
      event.preventDefault();
      languageSwitch.open = false;
      languageSwitch.querySelector('summary').focus();
    }
  });
}
