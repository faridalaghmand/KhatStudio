document.querySelectorAll('[data-image-select]').forEach(select=>select.addEventListener('change',()=>{const image=select.parentElement.querySelector('.image-preview');if(image)image.src=select.selectedOptions[0].dataset.preview;}));
function addBlock(button,template,target,max){document.querySelector(button)?.addEventListener('click',()=>{const container=document.querySelector(target);if(container.children.length>=max)return;const fragment=document.querySelector(template).content.cloneNode(true);container.append(fragment);container.lastElementChild.querySelector('input:not([type=hidden])')?.focus();});}
addBlock('#add-section','#section-template','#section-fields',12);addBlock('#add-faq','#faq-template','#faq-fields',40);
document.querySelector('#faq-fields')?.addEventListener('click', event => {
  const button = event.target.closest('[data-remove-faq]');
  if (!button) return;
  button.closest('.section-field').remove();
  document.querySelector('#add-faq').focus();
});
document.querySelector('#section-fields')?.addEventListener('click',event=>{const button=event.target.closest('button');if(!button)return;const block=button.closest('.section-field');if(button.matches('.remove-section'))block.remove();if(button.matches('.move-section')){if(button.dataset.direction==='up'&&block.previousElementSibling)block.previousElementSibling.before(block);if(button.dataset.direction==='down'&&block.nextElementSibling)block.nextElementSibling.after(block);}document.querySelector('[data-dirty-form]')?.dispatchEvent(new Event('input'));});
const sidebarToggle=document.querySelector('#admin-menu-toggle');const shade=document.querySelector('.sidebar-shade');
function closeSidebar(){document.body.classList.remove('nav-open');sidebarToggle?.setAttribute('aria-expanded','false');if(shade)shade.hidden=true;}
sidebarToggle?.addEventListener('click',()=>{const open=document.body.classList.toggle('nav-open');sidebarToggle.setAttribute('aria-expanded',String(open));if(shade)shade.hidden=!open;});
document.querySelector('.sidebar-shade')?.addEventListener('click',closeSidebar);
const command=document.querySelector('#command-dialog');
document.querySelector('#command-trigger')?.addEventListener('click',()=>command?.showModal());
document.querySelector('#close-command')?.addEventListener('click',()=>command?.close());
command?.addEventListener('click',event=>{if(event.target===command)command.close();});
document.addEventListener('keydown',event=>{if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='k'){event.preventDefault();if(command?.open)command.close();else command?.showModal();}if(event.key==='Escape')closeSidebar();});
const selected=[...document.querySelectorAll('input[name="selected"]')];
const selectAll=document.querySelector('#select-all');
function selectionCount(){const count=selected.filter(box=>box.checked).length;const label=document.querySelector('#selected-count');if(label)label.textContent=new Intl.NumberFormat('fa').format(count)+' مورد انتخاب شده';if(selectAll){selectAll.checked=count===selected.length&&count>0;selectAll.indeterminate=count>0&&count<selected.length;}}
selectAll?.addEventListener('change',()=>{selected.forEach(box=>{box.checked=selectAll.checked;});selectionCount();});selected.forEach(box=>box.addEventListener('change',selectionCount));
const dirtyForm=document.querySelector('[data-dirty-form]');let dirty=false;
dirtyForm?.addEventListener('input',()=>{dirty=true;const state=document.querySelector('#dirty-state');if(state){state.textContent='تغییرات ذخیره نشده';state.classList.add('is-dirty');}});
dirtyForm?.addEventListener('submit',()=>{dirty=false;});
window.addEventListener('beforeunload',event=>{if(dirty){event.preventDefault();event.returnValue='';}});
for(const [inputId,previewId] of [['seo-title','seo-preview-title'],['seo-description','seo-preview-description']])document.getElementById(inputId)?.addEventListener('input',event=>{document.getElementById(previewId).textContent=event.target.value;});

