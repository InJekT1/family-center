(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  const read=k=>{try{return JSON.parse(localStorage.getItem(k)||'{}')||{};}catch(e){return {};}};
  const count=(obj,n,pred)=>Array.from({length:n},(_,i)=>i).filter(i=>pred(obj[i])).length;
  function stages(){
    const a=read('familyCenterEnglishA0_v1'),r=read('familyCenterEnglishReading_v1'),f=read('familyCenterEnglishFoundationsA0_v1'),u=read('familyCenterEnglishUnitsA1_v1'),g=read('familyCenterEnglishGrammarA1_v1'),d=read('familyCenterEnglishDialogsA1_v1');
    const registry=window.FamilyEnglishWordRegistry,a1Words=registry?.uniqueCount('a1')||0,a2Words=registry?.uniqueCount('a2')||0,b1Words=registry?.uniqueCount('b1')||0,b2Words=registry?.uniqueCount('b2')||0,c1Words=registry?.uniqueCount('c1')||0,c2Words=registry?.uniqueCount('c2')||0;
    const exams=read('familyCenterEnglishExams_v1');
    const examPassed=items=>Array.isArray(items)&&items.some(x=>x&&x.passed&&Number(x.percent)>=80);
    const b1=read('familyCenterEnglishB1_v1').progress||{};
    return [
      {title:'1. Алфавит',detail:'7 уроков • буквы и названия',done:count(a,7,x=>x&&x.done),total:7,target:'english-course'},
      {title:'2. Звуки и чтение',detail:'12 уроков • звуки, сочетания и чтение',done:count(r,12,x=>x&&x.done),total:12,target:'english-reading-course'},
      {title:'3. Первые фразы и общение A0',detail:'10 уроков • знакомство, вопросы и простые предложения',done:count(f,10,x=>x&&x.done),total:10,target:'english-foundations-a0'},
      {title:'4. Итоговый экзамен A0',detail:'Контроль основ • зачёт от 80%',done:examPassed(exams.a0)?1:0,total:1,target:'english-exam-levels'},
      {title:'5. Словарь A1',detail:'Словарь A1 • '+a1Words+' уникальных единиц • цель 700',done:count(u,11,x=>x&&x.done),total:11,target:'english-vocabulary-units'},
      {title:'6. Грамматика A1',detail:'18 уроков • базовые времена, вопросы и отрицания',done:count(g,18,x=>x&&x.done),total:18,target:'english-grammar-a1'},
      {title:'7. Диалоги и аудирование',detail:'10 ситуаций • понимание речи',done:count(d,10,x=>x&&x.done),total:10,target:'english-dialogues-a1'},
      {title:'8. Итоговый экзамен A1',detail:'Проверка словаря, грамматики, чтения и диалогов • от 80%',done:examPassed(exams.a1)?1:0,total:1,target:'english-exam-levels'},
      {title:'9. Письменная практика',detail:'5 практик • перевод, конструктор, исправление, мини-тексты и связки',done:(()=>{const progress=read('familyCenterEnglishWriting_v1'),a0=progress.a0||{},a1=progress.a1||{},micro=read('familyCenterEnglishMicrotexts_v1');const modes=['translate','build','fix'].filter(mode=>{const attempts=mode==='translate'?(a0.modes?.translate?.attempts||a0.attempts||a1.modes?.translate?.attempts||a1.attempts||0):(a0.modes?.[mode]?.attempts||a1.modes?.[mode]?.attempts||0);return attempts>0;}).length;const textDone=(micro.a0?.completed?.length||0)+(micro.a1?.completed?.length||0);const connectorDone=(read('familyCenterEnglishConnectors_v1').a0?.attempts||0)+(read('familyCenterEnglishConnectors_v1').a1?.attempts||0);return modes+(textDone>0?1:0)+(connectorDone>0?1:0);})(),total:5,target:'english-connectors'},
      {title:'10. Уровень A2',detail:'37 обязательных блоков · '+a2Words+' уникальных слов и выражений · накопительная цель 1 200',done:(()=>{const a=read('familyCenterEnglishA2_v1').progress||{};const keys=[...Array.from({length:8},(_,i)=>'g'+i),...Array.from({length:18},(_,i)=>'v'+i),...Array.from({length:3},(_,i)=>'r'+i),...Array.from({length:3},(_,i)=>'d'+i),'writing0','writing1','open-reading','open-roleplay','listening'];return keys.filter(k=>a[k]?.done===true).length;})(),total:37,target:'english-a2'},
      {title:'11. Уровень B1',detail:'69 блоков · '+b1Words+' новых уникальных единиц · накопительная цель 2 000',done:Object.keys(b1).filter(k=>b1[k]?.done).length,total:69,target:'english-b1'},
      {title:'12. Уровень B2',detail:'54 блока · '+b2Words+' новых уникальных единиц · накопительная цель 4 000',done:(()=>{const b2=read('familyCenterEnglishB2_v1').progress||{};return Object.keys(b2).filter(k=>b2[k]?.done).length;})(),total:54,target:'english-b2'},
      {title:'13. Уровень C1',detail:'54 блока · '+c1Words+' новых уникальных единиц · накопительная цель 6 000',done:(()=>{const c1=read('familyCenterEnglishC1_v1').progress||{};return Object.keys(c1).filter(k=>c1[k]?.done).length;})(),total:54,target:'english-c1'},
      {title:'14. Уровень C2',detail:'54 блока · '+c2Words+' новых уникальных единиц · накопительная цель 8 000',done:(()=>{const c2=read('familyCenterEnglishC2_v1').progress||{};return Object.keys(c2).filter(k=>c2[k]?.done).length;})(),total:54,target:'english-c2'}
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
