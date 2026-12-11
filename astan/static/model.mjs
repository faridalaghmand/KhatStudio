export const SERVICES=['architecture','interiors','renewal','consultation'];
export function normalize(value){return String(value??'').normalize('NFKC').replace(/ي/g,'ی').replace(/ك/g,'ک').replace(/[\u064B-\u065F\u0670]/g,'').replace(/[\u200c\u200d]/g,' ').replace(/\s+/g,' ').trim().toLowerCase();}
export function matches(item,category,query){return (category==='همه'||item.category===category)&&normalize(item.search).includes(normalize(query));}
const text=(value,max)=>typeof value==='string'?value.replace(/\u0000/g,'').trim().slice(0,max):'';
export function validateBrief(raw){
  const data={service:SERVICES.includes(raw.service)?raw.service:'architecture',name:text(raw.name,80),city:text(raw.city,80),area:text(String(raw.area??''),12),stage:['idea','existing','land','exploring'].includes(raw.stage)?raw.stage:'idea',message:text(raw.message,2500),keep:text(raw.keep,1000),consent:raw.consent===true||raw.consent==='on'};
  const errors=[];
  if(data.name.length<2)errors.push({field:'name',message:'لطفاً نام خود را با دست‌کم دو نویسه بنویسید.'});
  if(data.message.length<15)errors.push({field:'message',message:'کمی بیشتر از خواسته‌تان بگویید؛ دست‌کم ۱۵ نویسه.'});
  if(data.area&&(!/^\d+(\.\d+)?$/.test(data.area)||Number(data.area)<1||Number(data.area)>100000))errors.push({field:'area',message:'مساحت را به صورت عددی بین ۱ و ۱۰۰۰۰۰ وارد کنید.'});
  if(!data.consent)errors.push({field:'consent',message:'برای ذخیره، توضیح پیش‌نویس شخصی را تأیید کنید.'});
  return {data,errors};
}
export function briefText(data,brand='استدیو معماری خط'){
  const services={architecture:'طراحی معماری',interiors:'طراحی داخلی',renewal:'بازآفرینی فضا',consultation:'مطالعه و مشاوره'};
  const stages={idea:'در حد یک ایده',existing:'فضا یا بنای موجود',land:'زمین مشخص',exploring:'در حال بررسی'};
  return [`${brand} | خلاصه اولیه پروژه`,'پیش‌نویس شخصی؛ به استودیو ارسال نشده است.','',`نام: ${data.name}`,`مسیر مورد نظر: ${services[data.service]}`,`شهر: ${data.city||'تعیین نشده'}`,`مساحت تقریبی: ${data.area?data.area+' مترمربع':'تعیین نشده'}`,`وضعیت: ${stages[data.stage]}`,'','خواسته‌ها:',data.message,'','چیزی که دوست دارم حفظ شود:',data.keep||'—'].join('\n');
}
