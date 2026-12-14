(() => {
  'use strict';
  const lessons = [
    {title:'Урок 1. Буквы A–D',goal:'Узнать первые четыре буквы.',items:[['A','эй'],['B','би'],['C','си'],['D','ди']],note:'Название буквы и звук в слове — не одно и то же. Сегодня запоминаем названия букв.'},
    {title:'Урок 2. Буквы E–H',goal:'Научиться узнавать E, F, G, H.',items:[['E','и'],['F','эф'],['G','джи'],['H','эйч']],note:'E называется «и», H — «эйч». Русская запись только помогает запомнить звучание.'},
    {title:'Урок 3. Буквы I–M',goal:'Запомнить следующие пять букв.',items:[['I','ай'],['J','джей'],['K','кей'],['L','эл'],['M','эм']],note:'Не путай I («ай») и E («и»).'},
    {title:'Урок 4. Буквы N–R',goal:'Узнавать N, O, P, Q, R.',items:[['N','эн'],['O','оу'],['P','пи'],['Q','кью'],['R','ар']],note:'Q называется «кью». Слушай произношение несколько раз.'},
    {title:'Урок 5. Буквы S–V',goal:'Закрепить S, T, U, V.',items:[['S','эс'],['T','ти'],['U','ю'],['V','ви']],note:'S («эс») и C («си») звучат похоже — удели им внимание.'},
    {title:'Урок 6. Буквы W–Z',goal:'Выучить последние четыре буквы.',items:[['W','дабл-ю'],['X','экс'],['Y','уай'],['Z','зед / зи']],note:'Z произносится «зед» в британском варианте и «зи» в американском. Оба варианта верны.'},
    {title:'Урок 7. Весь алфавит',goal:'Повторить все 26 букв.',items:[['A','эй'],['B','би'],['C','си'],['D','ди'],['E','и'],['F','эф'],['G','джи'],['H','эйч'],['I','ай'],['J','джей'],['K','кей'],['L','эл'],['M','эм'],['N','эн'],['O','оу'],['P','пи'],['Q','кью'],['R','ар'],['S','эс'],['T','ти'],['U','ю'],['V','ви'],['W','дабл-ю'],['X','экс'],['Y','уай'],['Z','зед / зи']],note:'Это контрольный урок. После него перейдём к звукам букв, чтению и первым словам.'}
  ];
  const key='familyCenterEnglishA0_v1';
  let state={};
  try { state=JSON.parse(localStorage.getItem(key)||'{}')||{}; } catch(e) { state={}; }
  let active=0, quiz=[], qIndex=0, score=0, wrong=[];
  const el=id=>document.getElementById(id);
  function save(){try{localStorage.setItem(key,JSON.stringify(state));}catch(e){}}
  function speak(value){
    if(!('speechSynthesis' in window)){alert('На устройстве нет встроенного синтеза речи. Используй русскую подсказку.');return;}
    window.speechSynthesis.cancel();
    const u=new SpeechSynthesisUtterance(value);u.lang='en-US';u.rate=.78;
    const voice=window.speechSynthesis.getVoices().find(v=>/^en(-|_)/i.test(v.lang));
    if(voice)u.voice=voice;
    window.speechSynthesis.speak(u);
  }
  function render(){
    if(!el('course-lesson-list'))return;
    const done=lessons.filter((_,i)=>state[i]&&state[i].done).length,pct=Math.round(done/lessons.length*100);
    el('course-progress-label').textContent='Прогресс: '+done+' из '+lessons.length+' уроков';
    el('course-progress-pct').textContent=pct+'%';el('course-progress-bar').style.width=pct+'%';
    const list=el('course-lesson-list');list.innerHTML='';
    lessons.forEach((lesson,i)=>{
      const unlocked=i===0||lessons.slice(0,i).every((_,j)=>state[j]&&state[j].done);
      const completed=!!(state[i]&&state[i].done),b=document.createElement('button');
      b.type='button';b.className=completed?'success':'secondary';b.disabled=!unlocked;
      b.style.cssText='display:flex;justify-content:space-between;align-items:center;text-align:left;height:auto;min-height:54px;padding:10px 12px;gap:8px;';
      const left=document.createElement('span'),right=document.createElement('span');
      const strong=document.createElement('b');strong.textContent=(completed?'✓ ':unlocked?'▶ ':'🔒 ')+lesson.title;
      const small=document.createElement('small');small.style.cssText='display:block;opacity:.75;font-weight:400;margin-top:3px;';small.textContent=lesson.goal;
      left.append(strong,small);right.textContent=completed?'Пройден':unlocked?'Начать →':'Закрыт';
      b.append(left,right);b.addEventListener('click',()=>open(i));list.appendChild(b);
    });
  }
  function open(i){
    active=i;qIndex=0;score=0;wrong=[];
    el('course-stage').style.display='block';el('course-stage-title').textContent=lessons[i].title;
    const body=el('course-stage-content');body.innerHTML='';
    const intro=document.createElement('p');intro.textContent=lessons[i].goal+' '+lessons[i].note;body.appendChild(intro);
    lessons[i].items.forEach(([letter,hint])=>{
      const row=document.createElement('div');row.style.cssText='display:flex;align-items:center;justify-content:space-between;padding:9px;border-bottom:1px solid var(--border);gap:10px;';
      const label=document.createElement('div'),big=document.createElement('b'),small=document.createElement('div');
      big.style.fontSize='24px';big.textContent=letter+' '+letter.toLowerCase();small.style.cssText='font-size:12px;color:var(--muted);';small.textContent='Подсказка: '+hint;
      label.append(big,small);const sound=document.createElement('button');sound.type='button';sound.className='secondary small';sound.textContent='🔊 Слушать';sound.addEventListener('click',()=>speak(letter));
      row.append(label,sound);body.appendChild(row);
    });
    const actions=el('course-stage-actions');actions.innerHTML='';
    const practice=document.createElement('button');practice.type='button';practice.className='primary';practice.textContent='Начать игру и тест →';practice.addEventListener('click',startQuiz);actions.appendChild(practice);
    el('course-stage').scrollIntoView({behavior:'smooth',block:'start'});
  }
  function startQuiz(){
    quiz=lessons[active].items.slice().sort(()=>Math.random()-.5);qIndex=0;score=0;wrong=[];question();
  }
  function question(){
    const body=el('course-stage-content'),actions=el('course-stage-actions');
    if(qIndex>=quiz.length){
      const passed=score/quiz.length>=.75;body.innerHTML='';
      const result=document.createElement('div');result.style.cssText='text-align:center;padding:16px;';
      const title=document.createElement('h3');title.textContent=(passed?'🎉 ':'💪 ')+score+' из '+quiz.length+' верно';
      const msg=document.createElement('p');msg.textContent=passed?'Урок засчитан! Следующий урок открыт.':'Для зачёта нужно не менее 75%. Повтори буквы и попробуй снова.';
      result.append(title,msg);body.appendChild(result);actions.innerHTML='';
      if(passed){
        state[active]={done:true,score,wrong:wrong.slice(),at:new Date().toISOString()};save();render();
        const next=document.createElement('button');next.type='button';next.className='success';next.textContent=active===lessons.length-1?'Завершить блок алфавита':'Следующий урок →';
        next.addEventListener('click',()=>active<lessons.length-1?open(active+1):closeEnglishLesson());actions.appendChild(next);
      }else{
        const retry=document.createElement('button');retry.type='button';retry.className='secondary';retry.textContent='Повторить тест';retry.addEventListener('click',startQuiz);actions.appendChild(retry);
      }
      return;
    }
    const [answer,hint]=quiz[qIndex];body.innerHTML='';actions.innerHTML='';
    const count=document.createElement('div');count.style.cssText='font-size:12px;color:var(--muted);';count.textContent='Вопрос '+(qIndex+1)+' из '+quiz.length;
    const prompt=document.createElement('h3');prompt.style.cssText='font-size:26px;text-align:center;margin:12px 0;';prompt.textContent='Как называется буква '+answer+'?';
    const listen=document.createElement('button');listen.type='button';listen.className='secondary';listen.textContent='🔊 Прослушать букву';listen.addEventListener('click',()=>speak(answer));
    const box=document.createElement('div');box.style.cssText='display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:12px;';
    const choices=[hint];while(choices.length<Math.min(4,quiz.length)){const v=quiz[Math.floor(Math.random()*quiz.length)][1];if(!choices.includes(v))choices.push(v);}choices.sort(()=>Math.random()-.5);
    choices.forEach(option=>{
      const b=document.createElement('button');b.type='button';b.className='secondary';b.textContent=option;
      b.addEventListener('click',()=>{
        const ok=option===hint;if(ok)score++;else wrong.push(answer);
        box.querySelectorAll('button').forEach(x=>x.disabled=true);b.style.background=ok?'#16a34a':'#dc2626';b.style.color='white';
        const feedback=document.createElement('p');feedback.style.cssText='grid-column:1/-1;text-align:center;font-weight:700;';feedback.textContent=ok?'Верно!':'Правильный ответ: '+hint;box.appendChild(feedback);
        const next=document.createElement('button');next.type='button';next.className='primary';next.style.gridColumn='1/-1';next.textContent='Дальше';next.addEventListener('click',()=>{qIndex++;question();});box.appendChild(next);
      });box.appendChild(b);
    });
    body.append(count,prompt,listen,box);
  }
  window.closeEnglishLesson=()=>{el('course-stage').style.display='none';};
  if(el('course-close'))el('course-close').addEventListener('click',window.closeEnglishLesson);
  document.addEventListener('DOMContentLoaded',render);render();
})();

// Этап 2: первые звуки, чтение и базовые слова. Хранится отдельно от алфавита.
(() => {
  'use strict';
  const lessons = [
    {title:'Урок 1. Пять гласных звуков',goal:'Услышать короткие звуки a, e, i, o, u.',note:'В коротких простых словах гласная часто звучит не так, как называется в алфавите. Слушай целое слово.',items:[['cat','кот','кэт'],['pen','ручка','пэн'],['sit','сидеть','сит'],['hot','горячий','хот'],['sun','солнце','сан']]},
    {title:'Урок 2. Первые согласные',goal:'Познакомиться со звуками m, s, t, p, n.',note:'Старайся произносить согласный звук коротко, не добавляя после него лишнюю гласную.',items:[['man','мужчина','мэн'],['map','карта','мэп'],['sit','сидеть','сит'],['top','верх','топ'],['net','сеть','нэт']]},
    {title:'Урок 3. Складываем короткие слова',goal:'Прочитать простые слова из трёх букв.',note:'Попробуй соединять звуки плавно: c-a-t → cat. Не называй буквы по алфавиту.',items:[['cat','кот','кэт'],['dog','собака','дог'],['bed','кровать','бэд'],['cup','чашка','кап'],['box','коробка','бокс']]},
    {title:'Урок 4. Сочетания sh и ch',goal:'Узнать два частых сочетания согласных.',note:'sh — примерно мягкое «ш», ch — примерно «ч». Это сочетания букв, которые часто дают один звук.',items:[['ship','корабль','шип'],['shop','магазин','шоп'],['fish','рыба','фиш'],['chair','стул','чэа(р)'],['cheese','сыр','чиз']]},
    {title:'Урок 5. Самые нужные слова',goal:'Выучить первые слова для простого общения.',note:'Не пытайся заучить всё сразу. Слушай слово, повторяй вслух и вспоминай перевод до выбора ответа.',items:[['hello','здравствуйте / привет','хэлоу'],['yes','да','йес'],['no','нет','ноу'],['please','пожалуйста','плиз'],['thanks','спасибо','сэнкс']]}
  ];
  const key='familyCenterEnglishReading_v1';
  let state={};
  try { state=JSON.parse(localStorage.getItem(key)||'{}')||{}; } catch(e) { state={}; }
  let active=0, index=0, score=0;
  const el=id=>document.getElementById(id);
  function save(){try{localStorage.setItem(key,JSON.stringify(state));}catch(e){}}
  function speak(word){
    if(!('speechSynthesis' in window)){alert('На устройстве недоступно аудио. Используй подсказку и повторяй вслух.');return;}
    window.speechSynthesis.cancel();
    const u=new SpeechSynthesisUtterance(word);u.lang='en-US';u.rate=.78;
    const voice=window.speechSynthesis.getVoices().find(v=>/^en(-|_)/i.test(v.lang));
    if(voice)u.voice=voice;
    window.speechSynthesis.speak(u);
  }
  function alphabetDone(){
    try {const a=JSON.parse(localStorage.getItem('familyCenterEnglishA0_v1')||'{}');return lessonsAlphabetCount(a)>=7;}catch(e){return false;}
  }
  function lessonsAlphabetCount(a){return Object.keys(a||{}).filter(k=>/^\d+$/.test(k)&&a[k]&&a[k].done).length;}
  function render(){
    const list=el('reading-lesson-list');if(!list)return;
    const done=lessons.filter((_,i)=>state[i]&&state[i].done).length,pct=Math.round(done/lessons.length*100);
    el('reading-progress-label').textContent='Прогресс: '+done+' из '+lessons.length+' уроков';
    el('reading-progress-pct').textContent=pct+'%';el('reading-progress-bar').style.width=pct+'%';
    list.innerHTML='';
    const unlockedAll=alphabetDone();
    if(!unlockedAll){const msg=document.createElement('p');msg.textContent='Сначала пройди 7 уроков алфавита выше. После этого этот этап откроется автоматически.';msg.style.color='var(--muted)';list.appendChild(msg);}
    lessons.forEach((lesson,i)=>{
      const unlocked=unlockedAll&&(i===0||lessons.slice(0,i).every((_,j)=>state[j]&&state[j].done));
      const completed=!!(state[i]&&state[i].done),b=document.createElement('button');
      b.type='button';b.className=completed?'success':'secondary';b.disabled=!unlocked;
      b.style.cssText='display:flex;justify-content:space-between;align-items:center;text-align:left;height:auto;min-height:54px;padding:10px 12px;gap:8px;';
      const left=document.createElement('span'),right=document.createElement('span'),strong=document.createElement('b'),small=document.createElement('small');
      strong.textContent=(completed?'✓ ':unlocked?'▶ ':'🔒 ')+lesson.title;
      small.style.cssText='display:block;opacity:.75;font-weight:400;margin-top:3px;';small.textContent=lesson.goal;
      left.append(strong,small);right.textContent=completed?'Пройден':unlocked?'Начать →':'Закрыт';b.append(left,right);
      b.addEventListener('click',()=>open(i));list.appendChild(b);
    });
  }
  function open(i){
    active=i;el('reading-stage').style.display='block';el('reading-stage-title').textContent=lessons[i].title;
    const body=el('reading-stage-content'),actions=el('reading-stage-actions');body.innerHTML='';actions.innerHTML='';
    const intro=document.createElement('p');intro.textContent=lessons[i].goal+' '+lessons[i].note;body.appendChild(intro);
    lessons[i].items.forEach(([word,translation,hint])=>{
      const row=document.createElement('div');row.style.cssText='display:flex;align-items:center;justify-content:space-between;padding:9px;border-bottom:1px solid var(--border);gap:10px;';
      const info=document.createElement('div'),wordEl=document.createElement('b'),meaning=document.createElement('div');
      wordEl.style.fontSize='21px';wordEl.textContent=word;meaning.style.cssText='font-size:12px;color:var(--muted);';meaning.textContent=translation+' • подсказка: '+hint;
      info.append(wordEl,meaning);const audio=document.createElement('button');audio.type='button';audio.className='secondary small';audio.textContent='🔊 Слушать';audio.addEventListener('click',()=>speak(word));row.append(info,audio);body.appendChild(row);
    });
    const start=document.createElement('button');start.type='button';start.className='primary';start.textContent='Начать проверку →';start.addEventListener('click',()=>{index=0;score=0;question();});actions.appendChild(start);
    el('reading-stage').scrollIntoView({behavior:'smooth',block:'start'});
  }
  function question(){
    const body=el('reading-stage-content'),actions=el('reading-stage-actions'),items=lessons[active].items;
    body.innerHTML='';actions.innerHTML='';
    if(index>=items.length){
      const passed=score/items.length>=.8,title=document.createElement('h3'),msg=document.createElement('p');
      title.textContent=(passed?'🎉 ':'💪 ')+score+' из '+items.length+' верно';
      msg.textContent=passed?'Отлично! Урок пройден, следующий открыт.':'Нужно не менее 4 правильных ответов из 5. Повтори слова и попробуй ещё раз.';
      body.append(title,msg);
      if(passed){state[active]={done:true,score,at:new Date().toISOString()};save();render();}
      const b=document.createElement('button');b.type='button';b.className=passed?'success':'secondary';
      b.textContent=passed?(active===lessons.length-1?'Завершить этап':'Следующий урок →'):'Повторить тест';
      b.addEventListener('click',()=>passed?(active<lessons.length-1?open(active+1):el('reading-stage').style.display='none'):(index=0,score=0,question()));
      actions.appendChild(b);return;
    }
    const [word,translation,hint]=items[index],count=document.createElement('div'),prompt=document.createElement('h3'),audio=document.createElement('button'),options=document.createElement('div');
    count.style.cssText='font-size:12px;color:var(--muted);';count.textContent='Вопрос '+(index+1)+' из '+items.length;
    prompt.style.cssText='font-size:28px;text-align:center;margin:12px 0;';prompt.textContent=word;
    audio.type='button';audio.className='secondary';audio.textContent='🔊 Прослушать слово';audio.addEventListener('click',()=>speak(word));
    options.style.cssText='display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:12px;';
    const choices=[translation];while(choices.length<4){const candidate=lessons.flatMap(x=>x.items).map(x=>x[1])[Math.floor(Math.random()*lessons.flatMap(x=>x.items).length)];if(!choices.includes(candidate))choices.push(candidate);}
    choices.sort(()=>Math.random()-.5);
    choices.forEach(choice=>{
      const b=document.createElement('button');b.type='button';b.className='secondary';b.textContent=choice;
      b.addEventListener('click',()=>{
        const ok=choice===translation;if(ok)score++;
        options.querySelectorAll('button').forEach(x=>x.disabled=true);b.style.background=ok?'#16a34a':'#dc2626';b.style.color='white';
        const feedback=document.createElement('p');feedback.style.cssText='grid-column:1/-1;text-align:center;font-weight:700;';feedback.textContent=ok?'Верно!':'Правильный ответ: '+translation;options.appendChild(feedback);
        const next=document.createElement('button');next.type='button';next.className='primary';next.style.gridColumn='1/-1';next.textContent='Дальше';next.addEventListener('click',()=>{index++;question();});options.appendChild(next);
      });options.appendChild(b);
    });
    body.append(count,prompt,audio,options);
  }
  if(el('reading-close'))el('reading-close').addEventListener('click',()=>el('reading-stage').style.display='none');
  document.addEventListener('DOMContentLoaded',render);render();
})();

// Этап 3: ежедневный словарь с интервальным повторением.
(() => {
  'use strict';
  const words = [
    ['hello','привет','хэлоу'],['goodbye','до свидания','гудбай'],['please','пожалуйста','плиз'],
    ['thank you','спасибо','сэнк ю'],['yes','да','йес'],['no','нет','ноу'],
    ['sorry','извини(те)','сори'],['help','помощь / помогите','хэлп'],['water','вода','уотэр'],
    ['food','еда','фуд'],['home','дом','хоум'],['family','семья','фэмили'],
    ['mother','мама','мазэр'],['father','папа','фазэр'],['child','ребёнок','чайлд'],
    ['friend','друг','фрэнд'],['good','хороший','гуд'],['bad','плохой','бэд'],
    ['big','большой','биг'],['small','маленький','смол'],['I','я','ай'],
    ['you','ты / вы','ю'],['we','мы','уи'],['they','они','зэй'],
    ['want','хотеть','уонт'],['need','нуждаться / нужно','нид'],['have','иметь','хэв'],
    ['go','идти / ехать','гоу'],['come','приходить','кам'],['love','любить','лав']
  ];
  const key='familyCenterEnglishVocab_v1';
  let progress={};
  try {progress=JSON.parse(localStorage.getItem(key)||'{}')||{};} catch(e) {progress={};}
  let current=null;
  const deferred=new Set();
  const el=id=>document.getElementById(id);
  const today=()=>new Date().toISOString().slice(0,10);
  const addDays=(n)=>{const d=new Date();d.setHours(12,0,0,0);d.setDate(d.getDate()+n);return d.toISOString().slice(0,10);};
  function save(){try{localStorage.setItem(key,JSON.stringify(progress));}catch(e){}}
  function speak(word){
    if(!('speechSynthesis' in window)){alert('На устройстве недоступно аудио. Используй подсказку и повторяй вслух.');return;}
    window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(word);u.lang='en-US';u.rate=.8;
    const voice=window.speechSynthesis.getVoices().find(v=>/^en(-|_)/i.test(v.lang));if(voice)u.voice=voice;
    window.speechSynthesis.speak(u);
  }
  function entry(i){return progress[i]||{step:0,due:today(),seen:0};}
  function dueIndices(){return words.map((_,i)=>i).filter(i=>entry(i).due<=today()&&!deferred.has(i));}
  function updateStats(){
    const due=dueIndices().length,learned=words.filter((_,i)=>entry(i).step>=2).length;
    el('vocab-due-count').textContent='К повторению: '+due;
    el('vocab-learned-count').textContent='Выучено: '+learned+' / '+words.length;
  }
  function showEmpty(){
    current=null;el('vocab-session-status').textContent='На сегодня всё! Отличная работа.';
    el('vocab-word').textContent='🎉';el('vocab-hint').textContent='Возвращайся завтра — появятся новые карточки.';
    el('vocab-translation').style.display='none';el('vocab-actions').innerHTML='';
    const b=document.createElement('button');b.type='button';b.className='secondary';b.textContent='Начать сначала';b.addEventListener('click',()=>{words.forEach((_,i)=>{if(!progress[i])progress[i]={step:0,due:today(),seen:0};});save();next();});el('vocab-actions').appendChild(b);
  }
  function next(){
    updateStats();const due=dueIndices();
    if(!due.length){showEmpty();return;}
    current=due[0];const [word,,hint]=words[current],p=entry(current);
    el('vocab-session-status').textContent='Карточка '+(words.length-due.length+1)+' • повторений: '+p.seen;
    el('vocab-word').textContent=word;el('vocab-hint').textContent='['+hint+']';
    el('vocab-translation').textContent=words[current][1];el('vocab-translation').style.display='none';
    el('vocab-actions').innerHTML='';
    const reveal=document.createElement('button');reveal.type='button';reveal.className='primary';reveal.textContent='Показать перевод';
    reveal.addEventListener('click',()=>{el('vocab-translation').style.display='block';el('vocab-actions').innerHTML='';addRating('🔁 Повторить',false);addRating('✓ Знаю',true);});
    el('vocab-actions').appendChild(reveal);
  }
  function addRating(label,known){
    const b=document.createElement('button');b.type='button';b.className=known?'success':'secondary';b.textContent=label;
    b.addEventListener('click',()=>{
      if(current===null)return;
      const p=entry(current);p.seen=(p.seen||0)+1;
      if(known){p.step=Math.min((p.step||0)+1,5);const intervals=[0,1,3,7,14,30];p.due=addDays(intervals[p.step]);}
      else{p.step=0;p.due=addDays(0);deferred.add(current);}
      progress[current]=p;save();next();
    });
    el('vocab-actions').appendChild(b);
  }
  if(el('vocab-audio'))el('vocab-audio').addEventListener('click',()=>{if(current!==null)speak(words[current][0]);});
  if(el('vocab-reveal'))el('vocab-reveal').addEventListener('click',()=>{if(current!==null){el('vocab-translation').style.display='block';el('vocab-actions').innerHTML='';addRating('🔁 Повторить',false);addRating('✓ Знаю',true);}});
  document.addEventListener('DOMContentLoaded',()=>{words.forEach((_,i)=>{if(!progress[i])progress[i]={step:0,due:today(),seen:0};});save();next();});
  if(el('vocab-session')){words.forEach((_,i)=>{if(!progress[i])progress[i]={step:0,due:today(),seen:0};});save();next();}
})();
