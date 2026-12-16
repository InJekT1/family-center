(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  const read=k=>{try{return JSON.parse(localStorage.getItem(k)||'{}')||{};}catch(e){return {};}};
  const count=(obj,n,pred)=>Array.from({length:n},(_,i)=>i).filter(i=>pred(obj[i])).length;
  function stages(){
    const a=read('familyCenterEnglishA0_v1'),r=read('familyCenterEnglishReading_v1'),f=read('familyCenterEnglishFoundationsA0_v1'),u=read('familyCenterEnglishUnitsA1_v1'),g=read('familyCenterEnglishGrammarA1_v1'),d=read('familyCenterEnglishDialogsA1_v1');
    return [
      {title:'1. Алфавит',detail:'7 уроков • буквы и названия',done:count(a,7,x=>x&&x.done),total:7,target:'english-course'},
      {title:'2. Звуки и чтение',detail:'12 уроков • звуки, сочетания и чтение',done:count(r,12,x=>x&&x.done),total:12,target:'english-reading-course'},
      {title:'3. Первые фразы и общение A0',detail:'10 уроков • знакомство, вопросы и простые предложения',done:count(f,10,x=>x&&x.done),total:10,target:'english-foundations-a0'},
      {title:'4. Словарь A1',detail:'369 слов • 11 последовательных тем',done:count(u,11,x=>x&&x.done),total:11,target:'english-vocabulary-units'},
      {title:'5. Грамматика A1',detail:'12 уроков • предложения и вопросы',done:count(g,12,x=>x&&x.done),total:12,target:'english-grammar-a1'},
      {title:'6. Диалоги и аудирование',detail:'10 ситуаций • понимание речи',done:count(d,10,x=>x&&x.done),total:10,target:'english-dialogues-a1'},
      {title:'7. Письменная практика',detail:'4 навыка • фразы, конструктор, исправление и мини-тексты',done:['translate','build','fix'].filter(mode=>{const progress=read('familyCenterEnglishWriting_v1'),a0=progress.a0||{},a1=progress.a1||{};const attempts=mode==='translate'?(a0.modes?.translate?.attempts||a0.attempts||a1.modes?.translate?.attempts||a1.attempts||0):(a0.modes?.[mode]?.attempts||a1.modes?.[mode]?.attempts||0);return attempts>0;}).length+(read('familyCenterEnglishMicrotexts_v1').a0?.completed?.length||0)+(read('familyCenterEnglishMicrotexts_v1').a1?.completed?.length||0)>0?Math.min(1,['translate','build','fix'].filter(mode=>{const progress=read('familyCenterEnglishWriting_v1'),a0=progress.a0||{},a1=progress.a1||{};const attempts=mode==='translate'?(a0.modes?.translate?.attempts||a0.attempts||a1.modes?.translate?.attempts||a1.attempts||0):(a0.modes?.[mode]?.attempts||a1.modes?.[mode]?.attempts||0);return attempts>0;}).length):0,total:4,target:'english-microtexts'}
    ];
  }
  function render(){
    const list=$('english-path-list');if(!list)return;
    const items=stages(),total=items.reduce((s,x)=>s+x.total,0),done=items.reduce((s,x)=>s+x.done,0),pct=Math.round(done/total*100);
    $('english-path-overall').textContent='Общий прогресс: '+done+' из '+total+' шагов ('+pct+'%)';
    $('english-path-bar').style.width=pct+'%';list.innerHTML='';
    let nextFound=false;
    items.forEach(item=>{
      const complete=item.done===item.total,active=!complete&&!nextFound;if(active)nextFound=true;
      const row=document.createElement('button');row.type='button';row.className=complete?'success':'secondary';
      row.style.cssText='height:auto;min-height:54px;padding:9px 11px;text-align:left;display:flex;align-items:center;justify-content:space-between;gap:8px;';
      const left=document.createElement('span'),title=document.createElement('b'),detail=document.createElement('small'),right=document.createElement('span');
      title.textContent=(complete?'✓ ':active?'▶ ':'○ ')+item.title;detail.textContent=item.detail;detail.style.cssText='display:block;font-size:11px;opacity:.75;margin-top:3px;';
      left.append(title,detail);right.textContent=item.done+'/'+item.total;row.append(left,right);
      row.addEventListener('click',()=>{const target=$(item.target);if(target){const panel=target.closest('details');if(panel)panel.open=true;target.scrollIntoView({behavior:'smooth',block:'start'});}});
      list.appendChild(row);
    });
  }
  document.addEventListener('DOMContentLoaded',render);render();
  window.addEventListener('storage',render);
  window.addEventListener('family-english-progress',render);
})();
