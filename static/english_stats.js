(() => {
  'use strict';
  const EVENTS='familyCenterEnglishStats_v1';
  const HISTORY='familyCenterEnglishDailyHistory_v1';
  const read=k=>{try{return JSON.parse(localStorage.getItem(k)||'{}')||{};}catch(e){return {};}};
  const write=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v));}catch(e){}};
  const localDate=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
  function record(event){
    const events=read(EVENTS);const list=Array.isArray(events)?events:[];
    list.push({type:String(event.type||'activity'),title:String(event.title||'Задание').slice(0,100),score:Number(event.score)||0,total:Number(event.total)||0,passed:!!event.passed,at:new Date().toISOString()});
    write(EVENTS,list.slice(-500));render();
  }
  function render(){
    const root=document.getElementById('english-weekly-report');if(!root)return;
    const history=read(HISTORY),events=read(EVENTS),now=new Date(),days=[];
    for(let i=6;i>=0;i--){const d=new Date(now);d.setHours(12,0,0,0);d.setDate(d.getDate()-i);const key=localDate(d);days.push({key,label:['Вс','Пн','Вт','Ср','Чт','Пт','Сб'][d.getDay()],minutes:Number(history[key]?.minutes)||0});}
    const minutes=days.reduce((n,x)=>n+x.minutes,0),active=days.filter(x=>x.minutes>0).length;
    const since=new Date(now);since.setHours(0,0,0,0);since.setDate(since.getDate()-6);
    const week=(Array.isArray(events)?events:[]).filter(e=>e&&e.at&&new Date(e.at)>=since&&new Date(e.at)<=now);
    const tests=week.filter(e=>/-(test)$/.test(e.type)&&e.total>0);
    const cards=week.filter(e=>e.type==='vocabulary-card').length;
    const accuracy=tests.length?Math.round(tests.reduce((n,e)=>n+Math.max(0,Math.min(e.score,e.total))/e.total,0)/tests.length*100):null;
    const $=id=>document.getElementById(id);
    $('english-week-minutes').textContent=minutes;
    $('english-week-days').textContent=active+' / 7';
    $('english-week-tests').textContent=tests.length;
    $('english-week-accuracy').textContent=accuracy===null?'—':accuracy+'%';
    $('english-week-cards').textContent=cards;
    const bars=$('english-week-bars');bars.innerHTML='';
    const max=Math.max(20,...days.map(x=>x.minutes));
    days.forEach(day=>{
      const col=document.createElement('div');col.style.cssText='display:flex;flex-direction:column;align-items:center;gap:4px;min-width:0;';
      const value=document.createElement('small');value.textContent=day.minutes?day.minutes+'м':'—';value.style.cssText='font-size:10px;color:var(--muted);';
      const track=document.createElement('div');track.style.cssText='height:62px;width:100%;display:flex;align-items:flex-end;background:var(--border);border-radius:5px;overflow:hidden;';
      const fill=document.createElement('div');fill.style.cssText='width:100%;height:'+Math.round(day.minutes/max*100)+'%;min-height:'+(day.minutes?3:0)+'px;background:#0d9488;border-radius:5px;';
      track.appendChild(fill);const label=document.createElement('small');label.textContent=day.label;label.style.cssText='font-size:10px;color:var(--muted);';
      col.append(value,track,label);bars.appendChild(col);
    });
    let feedback='Начни с первого занятия: после отметки заданий здесь появится история за неделю.';
    if(minutes>0){feedback='Ты занимался '+minutes+' минут за неделю и практиковался в '+active+' '+(active===1?'день':active<5?'дня':'дней')+'. ';
      if(minutes>=100)feedback+='Отличный темп — продолжай регулярно!';
      else feedback+='Попробуй постепенно приблизиться к 20 минутам в день.';}
    if(tests.length)feedback+=' Средний результат тестов — '+accuracy+'% ('+tests.length+' попыток).';
    const registry=window.FamilyEnglishWordRegistry;
    if(registry){
      const levels=['a1','a2','b1','b2','c1','c2'];
      const vocabulary=levels.map(level=>level.toUpperCase()+' '+registry.uniqueCount(level)+' / '+registry.targets[level]).join(' · ');
      feedback+=' Уникальные учебные единицы по уровням: '+vocabulary+'. Всего без повторного зачёта между уровнями: '+registry.cumulativeCount('c2')+'.';
    }
    $('english-week-feedback').textContent=feedback;
  }
  window.FamilyEnglishStats={record,refresh:render};
  document.addEventListener('DOMContentLoaded',render);
  window.addEventListener('family-english-progress',render);
  window.addEventListener('storage',render);
  render();
})();
