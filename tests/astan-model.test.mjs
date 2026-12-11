import test from 'node:test';
import assert from 'node:assert/strict';
import {normalize,matches,validateBrief,briefText} from '../astan/static/model.mjs';

test('Persian search tolerates Arabic characters, diacritics and half spaces',()=>{
  assert.equal(normalize(' كاشيِ لاجوردي '),'کاشی لاجوردی');
  assert.equal(matches({category:'مسکونی',search:'خانه‌ای با کاشی لاجوردی'},'مسکونی','كاشي لاجوردي'),true);
  assert.equal(matches({category:'ویلا',search:'کاشی لاجوردی'},'مسکونی','لاجوردی'),false);
});

test('brief validation requires useful content and informed local-only consent',()=>{
  const invalid=validateBrief({name:'الف',message:'کوتاه',area:'-1'});
  assert.deepEqual(invalid.errors.map(error=>error.field),['message','area','consent']);
  const valid=validateBrief({name:'مهمان نمونه',service:'interiors',message:'بازچیدمان یک خانه روشن با رنگ آبی و حفظ پنجره‌ها',consent:'on',area:'240',city:'تهران',stage:'existing'});
  assert.equal(valid.errors.length,0);assert.equal(valid.data.service,'interiors');assert.equal(valid.data.area,'240');
  assert.ok(briefText(valid.data).includes('به استودیو ارسال نشده است.'));assert.ok(briefText(valid.data).includes('طراحی داخلی'));
});

test('tampered or oversized drafts normalize to bounded known fields',()=>{
  const result=validateBrief({name:'x'.repeat(100),city:'x'.repeat(100),message:'x'.repeat(3000),keep:'x'.repeat(2000),service:'<script>',stage:'javascript:',consent:'true',other:'discard'});
  assert.equal(result.data.name.length,80);assert.equal(result.data.message.length,2500);assert.equal(result.data.keep.length,1000);assert.equal(result.data.city.length,80);
  assert.equal(result.data.service,'architecture');assert.equal(result.data.stage,'idea');assert.equal(result.data.other,undefined);assert.equal(result.data.consent,false);
  assert.equal(validateBrief({name:'مهمان',message:'این متن برای یک پروژه نمونه است',area:'Infinity',consent:true}).errors[0].field,'area');
});
