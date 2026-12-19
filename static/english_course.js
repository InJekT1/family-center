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
  // Do not initialize vocabulary controls when the course panel is not rendered.
  if (!el('vocab-session')) return;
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
    {title:'Урок 5. Самые нужные слова',goal:'Выучить первые слова для простого общения.',note:'Не пытайся заучить всё сразу. Слушай слово, повторяй вслух и вспоминай перевод до выбора ответа.',items:[['hello','здравствуйте / привет','хэлоу'],['yes','да','йес'],['no','нет','ноу'],['please','пожалуйста','плиз'],['thanks','спасибо','сэнкс']]},
    {title:'Урок 6. Звуки th и wh',goal:'Научиться замечать частые сочетания th и wh.',note:'th произносится языком между зубами: в this звук звонкий, в three — глухой. wh в what звучит примерно как «у». Русская подсказка приблизительная.',items:[['three','три','сри'],['think','думать','синк'],['this','этот / это','зис'],['that','тот / то','зэт'],['what','что','уот']]},
    {title:'Урок 7. Волшебная немая e',goal:'Увидеть, как конечная e меняет гласную.',note:'В простых словах name, home, bike конечная e обычно не произносится, а гласная перед ней звучит как название буквы.',items:[['name','имя','нэйм'],['home','дом','хоум'],['bike','велосипед','байк'],['time','время','тайм'],['these','эти','зиз']]},
    {title:'Урок 8. Первые короткие предложения',goal:'Прочитать знакомые слова в простых предложениях.',note:'Читай не по одной букве, а небольшими смысловыми группами. I am… — «я…», I have… — «у меня есть…».',items:[['This is my bag.','Это моя сумка.','зис из май бэг'],['I have a cat.','У меня есть кошка.','ай хэв э кэт'],['The dog is big.','Собака большая.','зэ дог из биг'],['My name is Tom.','Меня зовут Том.','май нэйм из том'],['I am at home.','Я дома.','ай эм эт хоум']]},
    {title:'Урок 9. Сочетания ph, ck и ng',goal:'Узнать ещё три частых сочетания согласных.',note:'ph обычно звучит как /f/: phone. ck обычно передаёт /k/ после короткой гласной: duck. ng в конце слова часто звучит как один носовой звук: sing. Это частые модели, но не обещание, что все слова читаются одинаково.',items:[['phone','телефон','фоун'],['photo','фотография','фоутоу'],['duck','утка','дак'],['clock','часы','клок'],['sing','петь','синг']]},
    {title:'Урок 10. Сочетания гласных',goal:'Познакомиться с частыми парами ai, ay, ee, ea, oa и ow.',note:'В словах rain и day сочетания ai/ay часто дают долгий звук /eɪ/. В see — /iː/. В boat — /əʊ/. У ea и ow есть и другие варианты чтения: учим примеры вместе со звучанием, а не угадываем только по буквам.',items:[['rain','дождь','рэйн'],['day','день','дэй'],['see','видеть','си'],['team','команда','тим'],['boat','лодка','боут'],['snow','снег','сноу']]},
    {title:'Урок 11. Буква r меняет гласную',goal:'Узнать частые сочетания ar, or, er, ir и ur.',note:'Когда после гласной стоит r, звук меняется: car, fork, her, bird, turn. В разных вариантах английского произношение может немного отличаться. Слушай слово целиком и запоминай пример.',items:[['car','машина','кар'],['farm','ферма','фарм'],['fork','вилка','форк'],['short','короткий','шорт'],['bird','птица','бёрд'],['turn','поворачивать','тёрн']]},
    {title:'Урок 12. Ударение и чтение новых слов',goal:'Научиться разбивать слово на части и читать его по знакомым моделям.',note:'В длинных словах один слог обычно звучит заметнее остальных. Начинай с частей слова, найди знакомые сочетания букв, затем произнеси слово целиком. Английское написание не всегда позволяет точно угадать звук: новые слова проверяй по аудио или словарю.',items:[['sunset','закат','сансэт'],['rabbit','кролик','рэбит'],['window','окно','уиндоу'],['market','рынок','маркит'],['computer','компьютер','кэмпьютэр'],['important','важный','импортэнт']]}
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
    ["hello","привет","хэлоу","Базовые слова"],
    ["goodbye","до свидания","гудбай","Базовые слова"],
    ["please","пожалуйста","плиз","Базовые слова"],
    ["thank you","спасибо","сэнк ю","Базовые слова"],
    ["yes","да","йес","Базовые слова"],
    ["no","нет","ноу","Базовые слова"],
    ["sorry","извини(те)","сори","Базовые слова"],
    ["help","помощь / помогите","хэлп","Базовые слова"],
    ["water","вода","уотэр","Базовые слова"],
    ["food","еда","фуд","Базовые слова"],
    ["home","дом","хоум","Базовые слова"],
    ["family","семья","фэмили","Базовые слова"],
    ["mother","мама","мазэр","Базовые слова"],
    ["father","папа","фазэр","Базовые слова"],
    ["child","ребёнок","чайлд","Базовые слова"],
    ["friend","друг","фрэнд","Базовые слова"],
    ["good","хороший","гуд","Базовые слова"],
    ["bad","плохой","бэд","Базовые слова"],
    ["big","большой","биг","Базовые слова"],
    ["small","маленький","смол","Базовые слова"],
    ["I","я","ай","Базовые слова"],
    ["you","ты / вы","ю","Базовые слова"],
    ["we","мы","уи","Базовые слова"],
    ["they","они","зэй","Базовые слова"],
    ["want","хотеть","уонт","Базовые слова"],
    ["need","нуждаться / нужно","нид","Базовые слова"],
    ["have","иметь","хэв","Базовые слова"],
    ["go","идти / ехать","гоу","Базовые слова"],
    ["come","приходить","кам","Базовые слова"],
    ["love","любить","лав","Базовые слова"],
    ["wife","жена","уайф","Семья"],
    ["husband","муж","хазбэнд","Семья"],
    ["daughter","дочь","дотэр","Семья"],
    ["son","сын","сан","Семья"],
    ["sister","сестра","систэр","Семья"],
    ["brother","брат","бразэр","Семья"],
    ["parents","родители","пэрэнтс","Семья"],
    ["grandmother","бабушка","грэндмазэр","Семья"],
    ["grandfather","дедушка","грэндфазэр","Семья"],
    ["baby","малыш","бэйби","Семья"],
    ["people","люди","пипл","Семья"],
    ["name","имя","нэйм","Семья"],
    ["house","дом (здание)","хаус","Дом"],
    ["room","комната","рум","Дом"],
    ["kitchen","кухня","китчин","Дом"],
    ["bedroom","спальня","бэдрум","Дом"],
    ["bathroom","ванная","басрум","Дом"],
    ["door","дверь","дор","Дом"],
    ["window","окно","уиндоу","Дом"],
    ["table","стол","тэйбл","Дом"],
    ["chair","стул","чэа","Дом"],
    ["bed","кровать","бэд","Дом"],
    ["sofa","диван","соуфа","Дом"],
    ["key","ключ","ки","Дом"],
    ["work","работа","уорк","Работа"],
    ["job","работа / должность","джоб","Работа"],
    ["office","офис","офис","Работа"],
    ["boss","начальник","бос","Работа"],
    ["colleague","коллега","колиг","Работа"],
    ["meeting","встреча","митинг","Работа"],
    ["computer","компьютер","компьютэр","Работа"],
    ["email","электронное письмо","имэйл","Работа"],
    ["phone","телефон","фоун","Работа"],
    ["break","перерыв","брэйк","Работа"],
    ["busy","занятой","бизи","Работа"],
    ["free","свободный","фри","Работа"],
    ["shop","магазин","шоп","Покупки"],
    ["store","магазин","стор","Покупки"],
    ["buy","покупать","бай","Покупки"],
    ["pay","платить","пэй","Покупки"],
    ["price","цена","прайс","Покупки"],
    ["money","деньги","мани","Покупки"],
    ["cash","наличные","кэш","Покупки"],
    ["card","карта","кард","Покупки"],
    ["cheap","дешёвый","чип","Покупки"],
    ["expensive","дорогой","икспэнсив","Покупки"],
    ["size","размер","сайз","Покупки"],
    ["receipt","чек","рисит","Покупки"],
    ["bread","хлеб","брэд","Еда"],
    ["milk","молоко","милк","Еда"],
    ["cheese","сыр","чиз","Еда"],
    ["egg","яйцо","эг","Еда"],
    ["meat","мясо","мит","Еда"],
    ["fish","рыба","фиш","Еда"],
    ["chicken","курица","чикэн","Еда"],
    ["rice","рис","райс","Еда"],
    ["apple","яблоко","эпл","Еда"],
    ["banana","банан","бэнана","Еда"],
    ["breakfast","завтрак","брэкфэст","Еда"],
    ["dinner","ужин","динэр","Еда"],
    ["one","один","уан","Числа"],
    ["two","два","ту","Числа"],
    ["three","три","сри","Числа"],
    ["four","четыре","фор","Числа"],
    ["five","пять","файв","Числа"],
    ["six","шесть","сикс","Числа"],
    ["seven","семь","сэвэн","Числа"],
    ["eight","восемь","эйт","Числа"],
    ["nine","девять","найн","Числа"],
    ["ten","десять","тэн","Числа"],
    ["twenty","двадцать","туэнти","Числа"],
    ["hundred","сто","хандрид","Числа"],
    ["today","сегодня","тудэй","Даты и время"],
    ["tomorrow","завтра","тумороу","Даты и время"],
    ["yesterday","вчера","йэстэрдэй","Даты и время"],
    ["morning","утро","морнинг","Даты и время"],
    ["afternoon","день (после полудня)","афтэрнун","Даты и время"],
    ["evening","вечер","ивнинг","Даты и время"],
    ["night","ночь","найт","Даты и время"],
    ["time","время","тайм","Даты и время"],
    ["hour","час","ауэр","Даты и время"],
    ["minute","минута","минит","Даты и время"],
    ["Monday","понедельник","мандэй","Даты и время"],
    ["Sunday","воскресенье","сандэй","Даты и время"],
    ["wake up","просыпаться","уэйк ап","Каждый день"],
    ["get up","вставать","гэт ап","Каждый день"],
    ["wash","мыть","уош","Каждый день"],
    ["eat","есть","ит","Каждый день"],
    ["drink","пить","дринк","Каждый день"],

    ["write","писать","райт","Каждый день"],

    ["walk","гулять / ходить","уок","Каждый день"],
    ["clean","убирать / чистый","клин","Каждый день"],



    ["kindergarten","детский сад","киндэргартэн","Места и транспорт"],
    ["hospital","больница","хоспитл","Места и транспорт"],


    ["city","город","сити","Места и транспорт"],

    ["car","машина","кар","Места и транспорт"],


    ["left","налево / левый","лэфт","Места и транспорт"],
    ["right","направо / правый","райт","Места и транспорт"],




    ["hot","жаркий / горячий","хот","Описание и общение"],




    ["important","важный","импортэнт","Описание и общение"],
    ["where","где / куда","уэа","Описание и общение"],
    ["when","когда","уэн","Описание и общение"],










    ["forty","сорок","форти","Числа"],
    ["fifty","пятьдесят","фифти","Числа"],
    ["sixty","шестьдесят","сиксти","Числа"],
    ["seventy","семьдесят","сэвэнти","Числа"],
    ["eighty","восемьдесят","эйти","Числа"],
    ["ninety","девяносто","найнти","Числа"],
    ["thousand","тысяча","саузэнд","Числа"],








    ["April","апрель","эйприл","Даты и время"],
    ["May","май","мэй","Даты и время"],
    ["June","июнь","джун","Даты и время"],
    ["July","июль","джулай","Даты и время"],
    ["August","август","огэст","Даты и время"],
    ["September","сентябрь","сэптэмбэр","Даты и время"],
    ["October","октябрь","октоубэр","Даты и время"],
    ["November","ноябрь","ноувэмбэр","Даты и время"],
    ["December","декабрь","дисэмбэр","Даты и время"],
    ["date","дата / число","дэйт","Даты и время"],
    ["year","год","йир","Даты и время"],
    ["week","неделя","уик","Даты и время"],
    ["weekend","выходные","уикэнд","Даты и время"],
    ["excuse me","извините","икскьюз ми","Базовые слова"],
    ["welcome","добро пожаловать / пожалуйста (в ответ)","уэлкам","Базовые слова"],
    ["aunt","тётя","ант","Семья"],
    ["uncle","дядя","анкэл","Семья"],
    ["cousin","двоюродный брат / сестра","казэн","Семья"],
    ["grandparents","бабушка и дедушка","грэндпэрэнтс","Семья"],
    ["children","дети","чилдрэн","Семья"],
    ["married","женат / замужем","мэрид","Семья"],
    ["relative","родственник","рэлэтив","Семья"],
    ["floor","пол / этаж","флор","Дом"],
    ["wall","стена","уол","Дом"],
    ["lamp","лампа","лэмп","Дом"],
    ["fridge","холодильник","фридж","Дом"],
    ["mirror","зеркало","мирэр","Дом"],
    ["garden","сад","гардэн","Дом"],

    ["manager","менеджер / управляющий","мэниджэр","Работа"],
    ["customer","клиент","кастомэр","Работа"],
    ["start","начинать","старт","Работа"],
    ["finish","заканчивать","финиш","Работа"],
    ["early","рано","ёрли","Работа"],
    ["late","поздно / опоздавший","лэйт","Работа"],
    ["schedule","расписание","скэдьюл","Работа"],
    ["supermarket","супермаркет","супэрмаркэт","Покупки"],
    ["basket","корзина","баскит","Покупки"],
    ["bottle","бутылка","ботл","Покупки"],
    ["kilo","килограмм","килоу","Покупки"],
    ["try","пробовать / примерять","трай","Покупки"],
    ["change","сдача / мелочь","чейндж","Покупки"],
    ["open","открытый / открыто","оупэн","Покупки"],
    ["tea","чай","ти","Еда"],
    ["coffee","кофе","кофи","Еда"],
    ["juice","сок","джус","Еда"],
    ["potato","картофель","потэйтоу","Еда"],
    ["tomato","помидор","томэйтоу","Еда"],
    ["soup","суп","суп","Еда"],
    ["fruit","фрукты","фрут","Еда"],
    ["eleven","одиннадцать","илэвэн","Числа"],
    ["twelve","двенадцать","туэлв","Числа"],
    ["Tuesday","вторник","тьюздэй","Даты и время"],
    ["Wednesday","среда","уэнздэй","Даты и время"],
    ["sleep","спать","слип","Каждый день"],
    ["cook","готовить","кук","Каждый день"],
    ["read","читать","рид","Каждый день"],
    ["drive","водить машину","драйв","Каждый день"],

    ["play","играть","плэй","Каждый день"],
    ["listen","слушать","лисн","Каждый день"],
    ["street","улица","стрит","Места и транспорт"],
    ["road","дорога","роуд","Места и транспорт"],
    ["station","станция / вокзал","стэйшн","Места и транспорт"],
    ["airport","аэропорт","эапорт","Места и транспорт"],
    ["train","поезд","трэйн","Места и транспорт"],
    ["bus","автобус","бас","Места и транспорт"],
    ["ticket","билет","тикит","Места и транспорт"],
    ["happy","счастливый","хэпи","Описание и общение"],
    ["tired","уставший","тайэрд","Описание и общение"],
    ["hungry","голодный","хангри","Описание и общение"],
    ["thirsty","хотящий пить","сёрсти","Описание и общение"],
    ["easy","лёгкий","изи","Описание и общение"],
    ["difficult","трудный","дификэлт","Описание и общение"],
    ["slow","медленный","слоу","Описание и общение"],
    ["fast","быстрый","фаст","Описание и общение"],
    ["ceiling","потолок","силинг","Дом"],
    ["stairs","лестница","стэрз","Дом"],
    ["thirteen","тринадцать","сёртин","Числа"],
    ["fourteen","четырнадцать","фортин","Числа"],
    ["fifteen","пятнадцать","фифтин","Числа"],
    ["thirty","тридцать","сёрти","Числа"],
    ["Thursday","четверг","сёрздэй","Даты и время"],
    ["Friday","пятница","фрайдэй","Даты и время"],
    ["Saturday","суббота","сэтэрдэй","Даты и время"],
    ["run","бегать","ран","Каждый день"],
    ["swim","плавать","суим","Каждый день"],
    ["watch","смотреть","уотч","Каждый день"],
    ["hotel","отель","хоутэл","Места и транспорт"],

    ["bank","банк","бэнк","Места и транспорт"],
    ["park","парк","парк","Места и транспорт"],
    ["school","школа","скул","Места и транспорт"],
    ["beautiful","красивый","бьютифул","Описание и общение"],
    ["cold","холодный","коулд","Описание и общение"],
    ["sixteen","шестнадцать","сикстин","Числа"],
    ["seventeen","семнадцать","сэвэнтин","Числа"],
    ["eighteen","восемнадцать","эйтин","Числа"],
    ["nineteen","девятнадцать","найнтин","Числа"],
    ["January","январь","джэньюэри","Даты и время"],
    ["February","февраль","фэбруэри","Даты и время"],
    ["March","март","марч","Даты и время"],
    ["museum","музей","мьюзиэм","Места и транспорт"],
    ["restaurant","ресторан","рэстэронт","Места и транспорт"],
    ["pharmacy","аптека","фармэси","Места и транспорт"],
    ["young","молодой","янг","Описание и общение"],
    ["old","старый","оулд","Описание и общение"],
    ["study","учиться","стади","Каждый день"],
    ["travel","путешествовать","трэвэл","Каждый день"],
    ["library","библиотека","лайбрэри","Места и транспорт"],
    ["cinema","кинотеатр","синэма","Места и транспорт"],
    ["strong","сильный","стронг","Описание и общение"],
    ["weak","слабый","уик","Описание и общение"],
    ["warm","тёплый","уорм","Описание и общение"],

    ["man","мужчина","мэн","Семья"],
    ["woman","женщина","вумэн","Семья"],
    ["together","вместе","тугэзэр","Семья"],
    ["nephew","племянник","нэфью","Семья"],
    ["niece","племянница","нис","Семья"],
    ["adult","взрослый","эдалт","Семья"],
    ["roof","крыша","руф","Дом"],
    ["balcony","балкон","бэлкони","Дом"],
    ["light","свет; лампа","лайт","Дом"],
    ["cupboard","шкаф","кабэрд","Дом"],
    ["shower","душ","шауэр","Дом"],
    ["towel","полотенце","тауэл","Дом"],
    ["blanket","одеяло","блэнкит","Дом"],
    ["shelf","полка","шэлф","Дом"],
    ["drawer","выдвижной ящик","дроэр","Дом"],
    ["pillow","подушка","пилоу","Дом"],
    ["curtain","занавеска","кёртэн","Дом"],
    ["sink","раковина","синк","Дом"],
    ["oven","духовка","авэн","Дом"],
    ["worker","работник","уоркэр","Работа"],
    ["team","команда","тим","Работа"],
    ["task","задача","таск","Работа"],
    ["plan","план","плэн","Работа"],
    ["answer","ответ; отвечать","ансэр","Работа"],
    ["question","вопрос","квэстчэн","Работа"],
    ["problem","проблема","проблэм","Работа"],
    ["ready","готовый","рэди","Работа"],
    ["salary","зарплата","сэлэри","Работа"],
    ["document","документ","докьюмэнт","Работа"],
    ["report","отчёт","рипорт","Работа"],
    ["cashier","кассир","кэшир","Покупки"],
    ["discount","скидка","дискаунт","Покупки"],
    ["sale","распродажа","сэйл","Покупки"],
    ["wallet","кошелёк","уолит","Покупки"],
    ["weight","вес","уэйт","Покупки"],
    ["fresh","свежий","фрэш","Покупки"],
    ["market","рынок","маркит","Покупки"],
    ["list","список","лист","Покупки"],
    ["total","итого; общий","тоутэл","Покупки"],
    ["piece","штука; кусок","пис","Покупки"],
    ["closed","закрытый","клоузд","Покупки"],
    ["available","доступный; в наличии","эвэйлэбл","Покупки"],
    ["onion","лук","аньэн","Еда"],
    ["carrot","морковь","кэрэт","Еда"],
    ["pot","кастрюля","пот","Еда"],
    ["salad","салат","сэлэд","Еда"],
    ["butter","сливочное масло","батэр","Еда"],
    ["sugar","сахар","шугэр","Еда"],
    ["salt","соль","солт","Еда"],
    ["delicious","вкусный","дилишэс","Еда"],
    ["beef","говядина","биф","Еда"],
    ["pork","свинина","порк","Еда"],
    ["flour","мука","флауэр","Еда"],
    ["honey","мёд","хани","Еда"],
    ["pepper","перец","пэпэр","Еда"],
    ["cucumber","огурец","кьюкамбэр","Еда"],
    ["grape","виноград","грэйп","Еда"],
    ["strawberry","клубника","стробэри","Еда"],
    ["pasta","макароны","паста","Еда"],
    ["meal","приём пищи","мил","Еда"],
    ["twenty-one","двадцать один","туэнти уан","Числа"],
    ["thirty-one","тридцать один","сёрти уан","Числа"],
    ["first","первый","фёрст","Числа"],
    ["second","второй; секунда","сэкэнд","Числа"],
    ["zero","ноль","зиро","Числа"],
    ["half","половина","хаф","Числа"],
    ["month","месяц","манс","Даты и время"],
    ["calendar","календарь","кэлиндэр","Даты и время"],
    ["now","сейчас","нау","Даты и время"],
    ["soon","скоро","сун","Даты и время"],
    ["make","делать; создавать","мэйк","Каждый день"],
    ["take","брать","тэйк","Каждый день"],
    ["give","давать","гив","Каждый день"],
    ["bring","приносить","бринг","Каждый день"],
    ["speak","говорить","спик","Каждый день"],
    ["learn","учить; изучать","лёрн","Каждый день"],
    ["remember","помнить","римэмбэр","Каждый день"],
    ["forget","забывать","фэргэт","Каждый день"],
    ["wait","ждать","уэйт","Каждый день"],
    ["carry","нести","кэри","Каждый день"],
    ["choose","выбирать","чуз","Каждый день"],
    ["find","находить","файнд","Каждый день"],
    ["leave","уходить; оставлять","лив","Каждый день"],
    ["meet","встречать(ся)","мит","Каждый день"],
    ["move","двигаться; переезжать","мув","Каждый день"],
    ["show","показывать","шоу","Каждый день"],
    ["use","использовать","юз","Каждый день"],
    ["visit","посещать","визит","Каждый день"],
    ["corner","угол","корнэр","Места и транспорт"],
    ["crossing","переход","кросинг","Места и транспорт"],
    ["bridge","мост","бридж","Места и транспорт"],
    ["traffic","дорожное движение","трэфик","Места и транспорт"],
    ["subway","метро","мэтроу","Места и транспорт"],
    ["entrance","вход","энтрэнс","Места и транспорт"],
    ["exit","выход","эгзит","Места и транспорт"],
    ["address","адрес","эдрэс","Места и транспорт"],
    ["trip","поездка","трип","Места и транспорт"],
    ["journey","путешествие; путь","джёрни","Места и транспорт"],
    ["near","рядом; близко","ниэр","Места и транспорт"],
    ["far","далеко","фар","Места и транспорт"],
    ["between","между","битуин","Места и транспорт"],
    ["behind","позади","бихайнд","Места и транспорт"],
    ["sad","грустный","сэд","Описание и общение"],
    ["angry","сердитый","энгри","Описание и общение"],
    ["afraid","испуганный","эфрэйд","Описание и общение"],
    ["nice","приятный; милый","найс","Описание и общение"],
    ["kind","добрый","кайнд","Описание и общение"],
    ["different","разный; другой","дифрэнт","Описание и общение"],
    ["same","тот же; одинаковый","сэйм","Описание и общение"],
    ["dirty","грязный","дёрти","Описание и общение"],
    ["excited","взволнованный","иксайтэд","Описание и общение"],
    ["worried","обеспокоенный","уэрид","Описание и общение"],
    ["bored","скучающий","борд","Описание и общение"],
    ["comfortable","удобный","камфтэбл","Описание и общение"],
    ["careful","осторожный","кэафул","Описание и общение"],
    ["safe","безопасный","сэйф","Описание и общение"],
    ["dangerous","опасный","дэйнджэрэс","Описание и общение"],
    ["quiet","тихий","куайэт","Описание и общение"],
    ["noisy","шумный","нойзи","Описание и общение"],
    ...(window.FamilyEnglishA1Expansion||[]),
  ];
  const key='familyCenterEnglishVocab_v1';
  let progress={};
  try {progress=JSON.parse(localStorage.getItem(key)||'{}')||{};} catch(e) {progress={};}
  let current=null, selectedCategory='Все темы',reviewMode='due';
  const deferred=new Set();
  const el=id=>document.getElementById(id);
  // The vocabulary widget is optional on pages and in reduced interface modes.
  if (!el('vocab-session') || !el('vocab-due-count') || !el('vocab-learned-count')) return;
  // Spaced-repetition dates must follow the learner's local calendar,
  // not UTC (toISOString can shift the date around local midnight).
  const localDate=(date=new Date())=>{
    const year=date.getFullYear();
    const month=String(date.getMonth()+1).padStart(2,'0');
    const day=String(date.getDate()).padStart(2,'0');
    return year+'-'+month+'-'+day;
  };
  const today=()=>localDate();
  const addDays=(n)=>{const d=new Date();d.setHours(12,0,0,0);d.setDate(d.getDate()+n);return localDate(d);};
  function save(){try{localStorage.setItem(key,JSON.stringify(progress));}catch(e){}}
  function speak(word){
    if(!('speechSynthesis' in window)){alert('На устройстве недоступно аудио. Используй подсказку и повторяй вслух.');return;}
    window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(word);u.lang='en-US';u.rate=.8;
    const voice=window.speechSynthesis.getVoices().find(v=>/^en(-|_)/i.test(v.lang));if(voice)u.voice=voice;
    window.speechSynthesis.speak(u);
  }
  function entry(i){return progress[i]||{step:0,due:today(),seen:0};}
  function categoryOf(i){return words[i][3]||'Базовые слова';}
  function dueIndices(){return words.map((_,i)=>i).filter(i=>(selectedCategory==='Все темы'||categoryOf(i)===selectedCategory)&&(reviewMode==='difficult'?((entry(i).mistakes||0)>0):entry(i).due<=today())&&!deferred.has(i)).sort((a,b)=>reviewMode==='difficult'?((entry(b).mistakes||0)-(entry(a).mistakes||0)):0);}
  function updateStats(){
    const due=dueIndices().length,scope=words.map((_,i)=>i).filter(i=>selectedCategory==='Все темы'||categoryOf(i)===selectedCategory),learned=scope.filter(i=>entry(i).step>=2).length,difficult=scope.filter(i=>(entry(i).mistakes||0)>0).length;
    el('vocab-due-count').textContent=(reviewMode==='difficult'?'Трудных слов: ':'К повторению: ')+due;
    const mode=el('vocab-review-mode');if(mode)mode.textContent=reviewMode==='difficult'?'Показать обычное повторение':'Повторить трудные слова ('+difficult+')';
    el('vocab-learned-count').textContent='Выучено: '+learned+' / '+scope.length;
    const label=el('vocab-category-label');if(label)label.textContent=selectedCategory==='Все темы'?'Все тематические группы':selectedCategory;
  }
  function showEmpty(){
    current=null;el('vocab-session-status').textContent=reviewMode==='difficult'?'Трудных слов пока нет. Отличная работа!':'На сегодня всё! Отличная работа.';
    el('vocab-word').textContent='🎉';el('vocab-hint').textContent='Возвращайся завтра — появятся новые карточки.';
    el('vocab-translation').style.display='none';el('vocab-actions').innerHTML='';
    const b=document.createElement('button');b.type='button';b.className='secondary';b.textContent=reviewMode==='difficult'?'Вернуться к обычному повторению':'Обновить карточки';b.addEventListener('click',()=>{if(reviewMode==='difficult'){reviewMode='due';deferred.clear();}else{deferred.clear();}next();});el('vocab-actions').appendChild(b);
  }
  function next(){
    updateStats();const due=dueIndices();
    if(!due.length){showEmpty();return;}
    current=due[0];const [word,,hint]=words[current],p=entry(current);
    el('vocab-session-status').textContent=(reviewMode==='difficult'?'Трудное слово • ошибок: '+(p.mistakes||0):'Карточка '+(words.length-due.length+1))+' • повторений: '+(p.seen||0);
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
      window.FamilyEnglishStats?.record({type:'vocabulary-card',title:words[current][0],score:known?1:0,total:1,passed:known});
      if(known){p.mistakes=Math.max(0,(p.mistakes||0)-1);p.step=Math.min((p.step||0)+1,5);const intervals=[0,1,3,7,14,30];p.due=addDays(intervals[p.step]);}
      else{p.mistakes=(p.mistakes||0)+1;p.step=0;p.due=addDays(0);deferred.add(current);}
      progress[current]=p;save();next();
    });
    el('vocab-actions').appendChild(b);
  }
  if(el('vocab-category'))el('vocab-category').addEventListener('change',e=>{selectedCategory=e.target.value;deferred.clear();next();});
  if(el('vocab-review-mode'))el('vocab-review-mode').addEventListener('click',()=>{reviewMode=reviewMode==='difficult'?'due':'difficult';deferred.clear();next();});
  if(el('vocab-audio'))el('vocab-audio').addEventListener('click',()=>{if(current!==null)speak(words[current][0]);});
  if(el('vocab-reveal'))el('vocab-reveal').addEventListener('click',()=>{if(current!==null){el('vocab-translation').style.display='block';el('vocab-actions').innerHTML='';addRating('🔁 Повторить',false);addRating('✓ Знаю',true);}});
  document.addEventListener('DOMContentLoaded',()=>{words.forEach((_,i)=>{if(!progress[i])progress[i]={step:0,due:today(),seen:0};});save();next();});
  if(el('vocab-session')){words.forEach((_,i)=>{if(!progress[i])progress[i]={step:0,due:today(),seen:0};});save();next();}
  window.FamilyEnglishVocabulary={words:words.map((w,index)=>({word:w[0],translation:w[1],hint:w[2],category:w[3],index,canonicalId:window.FamilyEnglishWordRegistry?.identity(w[0],w[1])||''})),getProgress:()=>({...progress}),getDueCount:()=>window.FamilyEnglishSRS?.dueCount('a1')??dueIndices().length,getLearnedCount:()=>window.FamilyEnglishSRS?.stats('a1').learned??words.filter((_,index)=>entry(index).step>=2).length,markKnown:(index,known)=>{const p=entry(index);p.seen=(p.seen||0)+1;if(known){p.mistakes=Math.max(0,(p.mistakes||0)-1);p.step=Math.min((p.step||0)+1,5);const intervals=[0,1,3,7,14,30];p.due=addDays(intervals[p.step]);}else{p.mistakes=(p.mistakes||0)+1;p.step=0;p.due=addDays(0);}progress[index]=p;save();window.dispatchEvent(new CustomEvent('family-english-progress'));},getDifficultWords:()=>words.map((w,index)=>({...{word:w[0],translation:w[1],hint:w[2],category:w[3],index},mistakes:entry(index).mistakes||0})).filter(w=>w.mistakes>0).sort((a,b)=>b.mistakes-a.mistakes)};
})();
