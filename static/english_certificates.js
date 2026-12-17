(() => {
  'use strict';
  const EXAMS='familyCenterEnglishExams_v1';
  const LEVEL_EXAMS={a2:'familyCenterEnglishA2Exam_v1',b1:'familyCenterEnglishB1Exam_v1',b2:'familyCenterEnglishB2Exam_v1',c1:'familyCenterEnglishC1Exam_v1',c2:'familyCenterEnglishC2Exam_v1'};
  const NAME='familyCenterEnglishCertificateName_v1';
  const $=id=>document.getElementById(id);
  const read=(key,fallback)=>{try{return JSON.parse(localStorage.getItem(key)||JSON.stringify(fallback));}catch(e){return fallback;}};
  const escapeHtml=value=>String(value).replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  function completed(level){
    const requirements={
      a0:[['familyCenterEnglishA0_v1',7],['familyCenterEnglishReading_v1',12],['familyCenterEnglishFoundationsA0_v1',10]],
      a1:[['familyCenterEnglishUnitsA1_v1',11],['familyCenterEnglishGrammarA1_v1',18],['familyCenterEnglishDialogsA1_v1',10]],
      a2:[['familyCenterEnglishA2_v1',37]],
      b1:[['familyCenterEnglishB1_v1',69]],
      b2:[['familyCenterEnglishB2_v1',54]],
      c1:[['familyCenterEnglishC1_v1',54]],
      c2:[['familyCenterEnglishC2_v1',54]]
    }[level]||[];
    return requirements.length>0&&requirements.every(([key,total])=>{
      const progress=read(key,{});
      if(key==='familyCenterEnglishA2_v1'){const required=[...Array.from({length:8},(_,i)=>'g'+i),...Array.from({length:18},(_,i)=>'v'+i),...Array.from({length:3},(_,i)=>'r'+i),...Array.from({length:3},(_,i)=>'d'+i),'writing0','writing1','open-reading','open-roleplay','listening'];return required.every(k=>progress.progress?.[k]?.done===true);}
      const items=key.startsWith('familyCenterEnglishB')||key.startsWith('familyCenterEnglishC')?Object.values(progress.progress||{}):Object.values(progress);
      return items.filter(x=>x&&x.done===true).length>=total;
    });
  }
  function best(level){
    if(!completed(level))return null;
    const passedResult=x=>x&&x.passed&&Number(x.percent)>=80;
    if(level==='a1'&&!best('a0'))return null;
    if(LEVEL_EXAMS[level]){const result=read(LEVEL_EXAMS[level],null);return passedResult(result)?result:null;}
    const list=read(EXAMS,{})[level]||[];
    const passed=list.filter(passedResult);
    return passed.sort((a,b)=>Number(b.percent)-Number(a.percent)||new Date(b.at)-new Date(a.at))[0]||null;
  }
  function dateLabel(value){
    const d=new Date(value);return Number.isNaN(d.getTime())?'':new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'long',year:'numeric'}).format(d);
  }
  function printCertificate(level,result,name){
    const titles={a0:'Основы английского языка · A0',a1:'Начальный уровень английского языка · A1',a2:'Элементарный уровень английского языка · A2',b1:'Средний уровень английского языка · B1',b2:'Продвинутый уровень английского языка · B2',c1:'Высокий уровень владения английским языком · C1',c2:'Профессиональное владение английским языком · C2'};const title=titles[level]||'Английский язык';
    const safeName=escapeHtml(name||'Участник курса');
    const doc='<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>Сертификат '+level.toUpperCase()+'</title><style>'+
      'body{font-family:Arial,sans-serif;margin:0;padding:35px;color:#172033;background:#fff}.paper{min-height:85vh;border:8px double #0d9488;padding:42px 30px;text-align:center;display:flex;flex-direction:column;justify-content:center;box-sizing:border-box}.brand{font-size:14px;letter-spacing:4px;color:#0d9488;font-weight:bold}.heading{font-size:38px;margin:26px 0 12px}.name{font-size:32px;font-weight:bold;border-bottom:1px solid #9ca3af;padding:12px 0;margin:20px auto;max-width:680px}.course{font-size:22px;line-height:1.5}.score{font-size:20px;margin:26px 0}.date{font-size:15px;color:#475569;margin-top:30px}.note{font-size:11px;color:#64748b;margin-top:45px}@media print{body{padding:0}.paper{min-height:96vh;page-break-inside:avoid}}</style></head><body><main class="paper"><div class="brand">FAMILY CENTER · ENGLISH COURSE</div><h1 class="heading">СЕРТИФИКАТ</h1><p>Настоящим подтверждается, что</p><div class="name">'+safeName+'</div><p class="course">успешно завершил(а) итоговую проверку<br><b>'+title+'</b></p><div class="score">Результат: <b>'+Number(result.percent)+'%</b> · '+Number(result.score)+' из '+Number(result.total)+'</div><div class="date">Дата успешной сдачи: '+escapeHtml(dateLabel(result.at))+'</div><div class="note">Внутренний учебный сертификат Family Center. Не является документом об образовании или подтверждением уровня по международной шкале.</div></main><script>window.onload=()=>window.print();<\/script></body></html>';
    const win=window.open('','_blank');if(!win){alert('Браузер заблокировал окно печати. Разреши всплывающие окна для этого сайта.');return;}
    win.document.open();win.document.write(doc);win.document.close();
  }
  function render(){
    const root=$('english-certificate-list');if(!root)return;
    const name=$('english-certificate-name')?.value||'';
    const levels=[{id:'a0',title:'Сертификат A0',desc:'Основы английского языка'},{id:'a1',title:'Сертификат A1',desc:'Начальный уровень английского'},{id:'a2',title:'Сертификат A2',desc:'Элементарный уровень · после 33 обязательных блоков и экзамена'},{id:'b1',title:'Сертификат B1',desc:'Средний уровень · после 69 блоков и экзамена'},{id:'b2',title:'Сертификат B2',desc:'Продвинутый уровень · после 44 блоков и экзамена'},{id:'c1',title:'Сертификат C1',desc:'Высокий уровень · после 44 блоков и экзамена'},{id:'c2',title:'Сертификат C2',desc:'Экспертный уровень · после 44 блоков и экзамена'}];
    root.innerHTML='';
    levels.forEach(item=>{
      const result=best(item.id),card=document.createElement('div');
      card.style.cssText='border:1px solid var(--border);border-radius:11px;padding:12px;display:grid;gap:6px;';
      const heading=document.createElement('b');heading.textContent='🏅 '+item.title;
      const desc=document.createElement('small');desc.style.color='var(--muted)';desc.textContent=item.desc;
      const status=document.createElement('div');status.style.fontSize='13px';status.textContent=result?'Сдано: '+result.percent+'% · '+dateLabel(result.at):'Пока не получен. Нужно сдать соответствующий экзамен минимум на 80%.';
      const button=document.createElement('button');button.type='button';button.className=result?'primary':'secondary';button.disabled=!result;
      button.textContent=result?'Открыть и распечатать':'Станет доступен после экзамена';
      button.addEventListener('click',()=>printCertificate(item.id,result,$('english-certificate-name')?.value.trim()||'Участник курса'));
      card.append(heading,desc,status,button);root.appendChild(card);
    });
  }
  const input=$('english-certificate-name');if(input){input.value=read(NAME,'');input.addEventListener('input',()=>{try{localStorage.setItem(NAME,input.value.slice(0,60));}catch(e){}});}
  $('english-certificate-name')?.addEventListener('change',render);
  window.addEventListener('family-english-progress',render);
  window.addEventListener('storage',render);
  document.addEventListener('DOMContentLoaded',render);render();
})();