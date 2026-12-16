(() => {
  'use strict';
  const API=window.FamilyEnglishVocabulary;
  const $=id=>document.getElementById(id);
  const KEY='familyCenterEnglishUnitsA1_v1';
  const categories=['Базовые слова','Семья','Дом','Работа','Покупки','Еда','Числа','Даты и время','Каждый день','Места и транспорт','Описание и общение'];
  let state={};try{state=JSON.parse(localStorage.getItem(KEY)||'{}')||{};}catch(e){state={};}
  let active=0,cardIndex=0,chunkStart=0,quiz=[],quizIndex=0,score=0,phase='cards',revealed=false;
  const CHUNK_SIZE=8;
  const words=()=>API?API.words:[];
  const groupWords=i=>words().filter(w=>w.category===categories[i]);
  const sessionWords=()=>groupWords(active).slice(chunkStart,chunkStart+CHUNK_SIZE);
  const read=k=>{try{return JSON.parse(localStorage.getItem(k)||'{}')||{};}catch(e){return {}; }};
  const readingDone=()=>{const p=read('familyCenterEnglishReading_v1');return Array.from({length:12},(_,i)=>p[i]&&p[i].done).every(Boolean);};
  const allDone=()=>categories.every((_,i)=>state[i]&&state[i].done);
  const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(state));}catch(e){}window.dispatchEvent(new CustomEvent('family-english-progress'));};
  const speak=value=>{if(!('speechSynthesis'in window))return;window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(value);u.lang='en-US';u.rate=.8;const v=speechSynthesis.getVoices().find(x=>/^en(-|_)/i.test(x.lang));if(v)u.voice=v;speechSynthesis.speak(u);};
  function render(){
    const list=$('english-units-list');if(!list)return;
    const done=categories.filter((_,i)=>state[i]&&state[i].done).length;
    $('english-units-progress').textContent='Темы пройдены: '+done+' из '+categories.length;
    $('english-units-bar').style.width=Math.round(done/categories.length*100)+'%';
    $('english-units-lock').textContent=readingDone()?'Темы открываются по порядку. Сначала изучаем слова, затем проверяем их в коротком тесте.':'Сначала заверши 12 уроков этапа «Звуки и чтение». После этого тематические уроки откроются.';
    list.innerHTML='';
    categories.forEach((name,i)=>{
      const complete=!!(state[i]&&state[i].done);
      const unlocked=readingDone()&&(i===0||categories.slice(0,i).every((_,n)=>state[n]&&state[n].done));
      const b=document.createElement('button');b.type='button';b.className=complete?'success':'secondary';b.disabled=!unlocked;
      b.style.cssText='height:auto;min-height:48px;padding:10px;text-align:left;display:flex;justify-content:space-between;align-items:center;gap:8px;';
      const left=document.createElement('span'),right=document.createElement('small');
      left.textContent=(complete?'✓ ':unlocked?'▶ ':'🔒 ')+(i+1)+'. '+name;
      const offset=state[i]&&state[i].offset||0;
      right.textContent=complete?'Пройдено':unlocked?(offset?Math.min(offset,groupWords(i).length)+'/'+groupWords(i).length+' слов':'Начать • '+groupWords(i).length+' слов'):'Закрыто';
      b.append(left,right);b.addEventListener('click',()=>open(i));list.appendChild(b);
    });
  }
  function open(i){
    active=i;cardIndex=0;chunkStart=state[i]&&state[i].offset||0;phase='cards';revealed=false;
    $('english-units-stage').style.display='block';
    $('english-units-title').textContent=categories[i];
    showCard();$('english-units-stage').scrollIntoView({behavior:'smooth',block:'start'});
  }
  function showCard(){
    const group=sessionWords(),w=group[cardIndex];
    $('english-units-status').textContent='Слова '+(cardIndex+1)+' из '+group.length;
    $('english-units-word').textContent=w.word;$('english-units-hint').textContent='['+w.hint+']';
    $('english-units-translation').textContent=w.translation;$('english-units-translation').style.display='none';
    $('english-units-actions').innerHTML='';
    $('english-units-audio').onclick=()=>speak(w.word);
    const reveal=document.createElement('button');reveal.type='button';reveal.className='primary';reveal.textContent='Показать перевод';
    reveal.onclick=()=>{if(revealed)return;revealed=true;$('english-units-translation').style.display='block';$('english-units-actions').innerHTML='';rating('🔁 Повторить',false);rating('✓ Знаю',true);};
    $('english-units-actions').appendChild(reveal);
  }
  function rating(label,known){
    const b=document.createElement('button');b.type='button';b.className=known?'success':'secondary';b.textContent=label;
    b.onclick=()=>{const w=sessionWords()[cardIndex];API.markKnown(w.index,known);cardIndex++;revealed=false;if(cardIndex>=sessionWords().length)startQuiz();else showCard();};
    $('english-units-actions').appendChild(b);
  }
  function startQuiz(){
    phase='quiz';
    const currentChunk=sessionWords();
    quiz=currentChunk.slice();
    // Keep every vocabulary checkpoint meaningful: a short final chunk is
    // tested together with words from the immediately preceding chunk.
    if(quiz.length<5&&chunkStart>0){
      const reviewCount=Math.min(5-quiz.length,chunkStart);
      quiz=groupWords(active).slice(chunkStart-reviewCount,chunkStart).concat(quiz);
    }
    quiz=quiz.sort(()=>Math.random()-.5).slice(0,5);
    quizIndex=0;score=0;question();
  }
  function question(){
    const body=$('english-units-actions');body.innerHTML='';
    if(quizIndex>=quiz.length){finish();return;}
    const current=quiz[quizIndex];$('english-units-status').textContent='Проверка: вопрос '+(quizIndex+1)+' из '+quiz.length;
    $('english-units-word').textContent=current.word;$('english-units-hint').textContent='Выбери правильный перевод';$('english-units-translation').style.display='none';
    const options=[current.translation];
    groupWords(active).filter(x=>x.index!==current.index).sort(()=>Math.random()-.5).forEach(x=>{if(options.length<Math.min(4,quiz.length+1)&&!options.includes(x.translation))options.push(x.translation);});
    options.sort(()=>Math.random()-.5);
    options.forEach(value=>{const b=document.createElement('button');b.type='button';b.className='secondary';b.textContent=value;b.onclick=()=>{const ok=value===current.translation;if(ok)score++;Array.from(body.querySelectorAll('button')).forEach(x=>x.disabled=true);b.style.background=ok?'#16a34a':'#dc2626';b.style.color='white';const feedback=document.createElement('p');feedback.textContent=ok?'Верно!':'Правильный ответ: '+current.translation;body.appendChild(feedback);const next=document.createElement('button');next.type='button';next.className='primary';next.textContent='Дальше';next.onclick=()=>{quizIndex++;question();};body.appendChild(next);};body.appendChild(b);});
    $('english-units-audio').onclick=()=>speak(current.word);
  }
  function finish(){
    const passed=score>=Math.ceil(quiz.length*.8);
    window.FamilyEnglishStats?.record({type:'vocabulary-test',title:categories[active],score,total:quiz.length,passed});
    $('english-units-status').textContent='Результат теста';
    $('english-units-word').textContent=score+' из '+quiz.length;
    $('english-units-hint').textContent=passed?'Тема зачтена! Следующая тема открыта.':'Нужно не менее 80%. Повтори слова и попробуй ещё раз.';
    $('english-units-translation').style.display='none';$('english-units-actions').innerHTML='';
    const b=document.createElement('button');b.type='button';b.className=passed?'success':'secondary';b.textContent=passed?(active===categories.length-1?'Завершить словарь A1':'Следующая тема →'):'Повторить тест';
    b.onclick=()=>{if(passed){const nextOffset=chunkStart+sessionWords().length;const complete=nextOffset>=groupWords(active).length;state[active]=complete?{done:true,score,completedAt:new Date().toISOString()}:{done:false,offset:nextOffset};save();render();if(complete){if(active<categories.length-1)open(active+1);else{$('english-units-stage').style.display='none';}}else{open(active);}}else{startQuiz();}};
    $('english-units-actions').appendChild(b);
  }
  $('english-units-close')?.addEventListener('click',()=>{$('english-units-stage').style.display='none';});
  document.addEventListener('DOMContentLoaded',render);render();
  window.addEventListener('storage',render);window.addEventListener('family-english-progress',render);
  window.FamilyEnglishUnits={allDone,completed:()=>categories.filter((_,i)=>state[i]&&state[i].done).length,total:categories.length};
})();