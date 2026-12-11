import {normalize,matches,validateBrief,briefText} from './model.mjs';
const $=selector=>document.querySelector(selector),$$=selector=>[...document.querySelectorAll(selector)];
document.documentElement.dataset.enhanced='true';
let toastTimer;
function toast(message){const node=$('#toast');node.textContent=message;node.classList.add('is-visible');clearTimeout(toastTimer);toastTimer=setTimeout(()=>node.classList.remove('is-visible'),3500);}

const reduced=matchMedia('(prefers-reduced-motion: reduce)');
let motionPreference;
try{motionPreference=localStorage.getItem('astan:motion-off:v1');}catch{}
let motionOff=motionPreference===null||motionPreference===undefined?reduced.matches:motionPreference==='true';
function syncMotion(){document.body.classList.toggle('motion-off',motionOff);const control=$('#motion-control');control?.setAttribute('aria-pressed',String(motionOff));if(control)control.querySelector('span').textContent=motionOff?'ادامه جلوه‌های حرکتی':'توقف جلوه‌های حرکتی';if(motionOff)$('#hero-visual')?.style.setProperty('--hero-shift','0px');}
syncMotion();
$('#motion-control')?.addEventListener('click',()=>{motionOff=!motionOff;motionPreference=String(motionOff);syncMotion();try{localStorage.setItem('astan:motion-off:v1',String(motionOff));}catch{}});
reduced.addEventListener('change',event=>{if(motionPreference===null||motionPreference===undefined){motionOff=event.matches;syncMotion();}});
if('IntersectionObserver' in window){const observer=new IntersectionObserver(entries=>{for(const entry of entries)if(entry.isIntersecting){entry.target.classList.add('is-visible');observer.unobserve(entry.target);}},{threshold:.07});$$('.reveal').forEach(node=>observer.observe(node));}else $$('.reveal').forEach(node=>node.classList.add('is-visible'));

const menu=$('#menu-toggle'),nav=$('#mobile-nav');
function closeMenu(){if(nav){nav.hidden=true;menu.setAttribute('aria-expanded','false');menu.setAttribute('aria-label','باز کردن منو');}}
menu?.addEventListener('click',()=>{const open=nav.hidden;nav.hidden=!open;menu.setAttribute('aria-expanded',String(open));menu.setAttribute('aria-label',open?'بستن منو':'باز کردن منو');});
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&nav&&!nav.hidden){closeMenu();menu.focus();}});
nav?.addEventListener('click',event=>{if(event.target.closest('a'))closeMenu();});
window.addEventListener('resize',()=>{if(innerWidth>650)closeMenu();});

$$('[data-hero]').forEach(button=>button.addEventListener('click',()=>{
  $$('[data-hero]').forEach(node=>node.setAttribute('aria-pressed',String(node===button)));
  $$('[data-hero-image]').forEach(node=>{const active=node.dataset.heroImage===button.dataset.hero;node.classList.toggle('is-active',active);node.inert=!active;});
  $('#hero-caption').textContent=button.dataset.caption;
}));
let ticking=false;
function scrollEffects(){
  ticking=false;const hero=$('#hero-visual');
  if(hero&&!motionOff){const rect=hero.getBoundingClientRect();if(rect.bottom>0&&rect.top<innerHeight)hero.style.setProperty('--hero-shift',Math.max(-16,Math.min(16,-rect.top*.045))+'px');}
  const article=$('.article-body');if(article){const rect=article.getBoundingClientRect();const progress=Math.max(0,Math.min(1,(130-rect.top)/Math.max(1,rect.height-innerHeight*.45)));document.documentElement.style.setProperty('--reading',String(progress));}
}
window.addEventListener('scroll',()=>{if(!ticking){ticking=true;requestAnimationFrame(scrollEffects);}},{passive:true});scrollEffects();

const paletteDescriptions={lapis:'عمق لاجورد، گرمای گردو و سکوت سنگ روشن؛ یک گفت‌وگوی آرام میان سه ماده.',light:'سنگ روشن، سایه‌های نرم و سطح‌های آرام؛ پالتی برای فضاهایی که نور در آن‌ها نقش اصلی را دارد.',brick:'گرمای آجر، خنکای آب و آرامش سبز؛ بازخوانی کیفیت یک حیاط ایرانی در زبان امروز.'};
const paletteImages={lapis:'material',light:'hero',brick:'courtyard'};
let paletteRequest=0;
$$('[data-palette]').forEach(button=>button.addEventListener('click',async()=>{
  const key=button.dataset.palette;if(!paletteImages[key])return;
  $$('[data-palette]').forEach(node=>node.setAttribute('aria-pressed',String(node===button)));
  $('#palette-description').textContent=paletteDescriptions[key];
  const token=++paletteRequest,src=new URL('images/'+paletteImages[key]+'-1600.webp',import.meta.url).href;
  const image=new Image();image.src=src;
  try{await image.decode();if(token!==paletteRequest)return;const target=$('.palette-image');target.removeAttribute('srcset');target.src=src;target.alt=paletteDescriptions[key];}catch{toast('تصویر پالت بارگیری نشد. دوباره تلاش کنید.');}
}));
let serviceRequest=0;
$$('[data-service-image]').forEach(row=>{
  const update=async()=>{if(motionOff)return;const token=++serviceRequest;const image=new Image();image.src=row.dataset.serviceImage;try{await image.decode();if(token!==serviceRequest)return;const target=$('.service-preview');if(target){target.removeAttribute('srcset');target.src=image.src;target.alt=row.querySelector('h3').textContent;}}catch{}};
  row.addEventListener('pointerenter',update);row.addEventListener('focus',update);
});

$$('[data-catalog]').forEach(catalog=>{
  const buttons=[...catalog.querySelectorAll('[data-filter]')],input=catalog.querySelector('[data-search-input]');
  const items=[...catalog.querySelectorAll('article[data-category]')],status=catalog.querySelector('[data-filter-status]'),empty=catalog.querySelector('[data-empty]');
  const params=new URLSearchParams(location.search);let category=buttons.some(b=>b.dataset.filter===params.get('category'))?params.get('category'):'همه';input.value=(params.get('q')||'').slice(0,100);
  function apply(updateURL=true){let count=0;for(const item of items){const show=matches({category:item.dataset.category,search:item.dataset.search},category,input.value);item.hidden=!show;if(show)count++;}buttons.forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.filter===category)));status.textContent=new Intl.NumberFormat('fa-IR').format(count)+(catalog.classList.contains('journal-catalog')?' یادداشت برای خواندن':' مطالعه برای کشف کردن');empty.hidden=count!==0;
    if(updateURL){const url=new URL(location.href);if(input.value.trim())url.searchParams.set('q',input.value.trim().slice(0,100));else url.searchParams.delete('q');if(category!=='همه')url.searchParams.set('category',category);else url.searchParams.delete('category');history.replaceState(null,'',url);}
  }
  buttons.forEach(button=>button.addEventListener('click',()=>{category=button.dataset.filter;apply();}));input.addEventListener('input',()=>apply());catalog.querySelector('[data-clear-filters]')?.addEventListener('click',()=>{category='همه';input.value='';apply();input.focus();});
  window.addEventListener('popstate',()=>{const params=new URLSearchParams(location.search);input.value=params.get('q')||'';category=buttons.some(b=>b.dataset.filter===params.get('category'))?params.get('category'):'همه';apply(false);});apply(false);
});

const lightbox=$('#lightbox');
$$('[data-lightbox]').forEach(button=>button.addEventListener('click',()=>{const image=$('#lightbox-image');image.src=button.dataset.lightbox;image.alt=button.dataset.caption;$('#lightbox-caption').textContent=button.dataset.caption;lightbox.showModal();}));
lightbox?.querySelector('.lightbox-close')?.addEventListener('click',()=>lightbox.close());lightbox?.addEventListener('click',event=>{if(event.target===lightbox)lightbox.close();});

if($('.article-toc')&&'IntersectionObserver' in window){const sections=$$('.article-section');const observer=new IntersectionObserver(entries=>{for(const entry of entries)if(entry.isIntersecting){$$('.article-toc nav>a').forEach(link=>{const active=link.hash==='#'+entry.target.id;link.classList.toggle('is-active',active);if(active)link.setAttribute('aria-current','location');else link.removeAttribute('aria-current');});}},{rootMargin:'-130px 0px -55% 0px',threshold:0});sections.forEach(section=>observer.observe(section));}
$('#copy-article')?.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(location.href.split('#')[0]);toast('لینک یادداشت کپی شد.');}catch{toast('کپی خودکار ممکن نشد؛ نشانی صفحه را از نوار مرورگر بردارید.');}});

const form=$('#brief-form'),storageKey='astan:brief:v1';
if(form){
  const feedback=$('#brief-status');
  function formData(){return Object.fromEntries(new FormData(form));}
  function fill(data){for(const key of ['name','city','area','stage','message','keep'])if(form.elements.namedItem(key)&&data[key]!==undefined)form.elements.namedItem(key).value=data[key];if(!new URLSearchParams(location.search).has('service')){const radio=form.querySelector('input[name="service"][value="'+data.service+'"]');if(radio)radio.checked=true;}form.elements.namedItem('consent').checked=data.consent===true;}
  function validated(){const {data,errors}=validateBrief(formData());if(errors.length){feedback.classList.add('is-error');feedback.textContent=errors[0].message;const field=form.elements.namedItem(errors[0].field);field?.focus();return null;}feedback.classList.remove('is-error');return data;}
  try{const raw=localStorage.getItem(storageKey);if(raw){const result=validateBrief(JSON.parse(raw));if(!result.errors.length){fill(result.data);feedback.textContent='پیش‌نویس ذخیره‌شده شما آماده ادامه دادن است.';}}}catch{feedback.textContent='مرورگر اجازه خواندن پیش‌نویس را نمی‌دهد؛ می‌توانید فایل خلاصه را دریافت کنید.';}
  form.addEventListener('submit',event=>{event.preventDefault();const data=validated();if(!data)return;try{localStorage.setItem(storageKey,JSON.stringify(data));feedback.textContent='پیش‌نویس در این مرورگر ذخیره شد؛ چیزی ارسال نشده است.';}catch{feedback.classList.add('is-error');feedback.textContent='ذخیره در مرورگر ممکن نشد. برای نگهداری اطلاعات، فایل خلاصه را دریافت کنید.';}});
  $('#download-brief').addEventListener('click',()=>{const data=validated();if(!data)return;const blob=new Blob(['\ufeff'+briefText(data,form.dataset.brand)],{type:'text/plain;charset=utf-8'});const url=URL.createObjectURL(blob);const link=document.createElement('a');link.href=url;link.download='astan-project-brief.txt';link.click();setTimeout(()=>URL.revokeObjectURL(url),2000);feedback.textContent='فایل خلاصه پروژه آماده شد. اشتراک‌گذاری آن در اختیار شماست.';});
  $('#clear-brief').addEventListener('click',()=>{try{localStorage.removeItem(storageKey);form.reset();feedback.classList.remove('is-error');feedback.textContent='پیش‌نویس از این مرورگر پاک شد.';}catch{feedback.classList.add('is-error');feedback.textContent='پاک کردن پیش‌نویس ممکن نشد؛ تنظیمات مرورگر را بررسی کنید.';}});
}

// Opposing image streams pause on hover, keyboard focus, off-screen and motion preference.
const movingGallery=$('.moving-gallery');
$('#gallery-motion')?.addEventListener('click',()=>{const paused=movingGallery.classList.toggle('gallery-paused');$('#gallery-motion').setAttribute('aria-pressed',String(paused));$('#gallery-motion').textContent=paused?'ادامه حرکت گالری':'توقف حرکت گالری';});
if('IntersectionObserver' in window){const streamObserver=new IntersectionObserver(entries=>entries.forEach(entry=>entry.target.classList.toggle('stream-in-view',entry.isIntersecting)),{rootMargin:'100px'});$$('[data-stream]').forEach(node=>streamObserver.observe(node));}else $$('[data-stream]').forEach(node=>node.classList.add('stream-in-view'));
const featureTabs=$$('.feature-tabs [role=tab]'),featurePanels=$$('.feature-panel'),featureArea=$('.feature-stories');
let featureIndex=0,featurePaused=false,featureVisible=false,featureHover=false;
function featureSelect(index,focus=false){if(!featureTabs.length)return;featureIndex=(index+featureTabs.length)%featureTabs.length;featureTabs.forEach((tab,i)=>{tab.setAttribute('aria-selected',String(i===featureIndex));tab.tabIndex=i===featureIndex?0:-1;featurePanels[i].hidden=i!==featureIndex;featurePanels[i].classList.toggle('is-active',i===featureIndex);});if(focus)featureTabs[featureIndex].focus();}
function pauseFeatures(paused){featurePaused=paused;const control=$('#feature-motion');control?.setAttribute('aria-pressed',String(paused));if(control)control.textContent=paused?'ادامه تغییر خودکار':'توقف تغییر خودکار';}
featureTabs.forEach((tab,index)=>{tab.addEventListener('click',()=>{featureSelect(index);pauseFeatures(true);});tab.addEventListener('keydown',event=>{let next;if(event.key==='ArrowLeft')next=featureIndex+1;if(event.key==='ArrowRight')next=featureIndex-1;if(event.key==='Home')next=0;if(event.key==='End')next=featureTabs.length-1;if(next!==undefined){event.preventDefault();featureSelect(next,true);pauseFeatures(true);}});});
$('#feature-motion')?.addEventListener('click',()=>pauseFeatures(!featurePaused));
featureArea?.addEventListener('pointerenter',()=>{featureHover=true;});featureArea?.addEventListener('pointerleave',()=>{featureHover=false;});
if(featureArea&&'IntersectionObserver' in window)new IntersectionObserver(entries=>{featureVisible=entries[0].isIntersecting;},{threshold:.25}).observe(featureArea);else featureVisible=true;
if(featureTabs.length>1)setInterval(()=>{if(featureVisible&&!featurePaused&&!featureHover&&!document.hidden&&!document.body.classList.contains('motion-off')&&!featureArea.contains(document.activeElement))featureSelect(featureIndex+1);},8000);
const exploreMenu=document.querySelector('.explore-menu');
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&exploreMenu?.open){exploreMenu.open=false;exploreMenu.querySelector('summary').focus();}});
document.addEventListener('click',event=>{if(exploreMenu?.open&&!exploreMenu.contains(event.target))exploreMenu.open=false;});
