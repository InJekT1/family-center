(() => {
  'use strict';
  const lessons = [
    {title:'1. Личные местоимения',goal:'Кто выполняет действие?',theory:'В английском обычно нельзя опускать подлежащее. I — я, you — ты/вы, he — он, she — она, it — оно/это, we — мы, they — они.',examples:[['I am Alex.','Я Алекс.'],['She is happy.','Она счастлива.'],['They are here.','Они здесь.']],audio:'I, you, he, she, it, we, they',questions:[
      ['Как сказать «мы»?',['we','they','you'],'we','We = мы.'],
      ['Какое местоимение подходит для «она»?',['he','she','it'],'she','She = она.'],
      ['Как сказать «они»?',['they','we','he'],'they','They = они.'],
      ['Какое местоимение обычно используют для предмета или животного, если пол не важен?',['it','he','we'],'it','It часто используется для предметов и животных.'],
      ['Как сказать «я»?',['I','you','they'],'I','I всегда пишется с большой буквы.']]},
    {title:'2. Глагол to be: am / is / are',goal:'Сказать, кто ты и где находишься.',theory:'To be — быть. I am; he/she/it is; you/we/they are. В русском настоящем времени «есть» часто не произносится, но в английском глагол нужен.',examples:[['I am tired.','Я устал.'],['He is at home.','Он дома.'],['We are ready.','Мы готовы.']],audio:'I am ready. She is at home. They are happy.',questions:[
      ['I ___ happy.',['am','is','are'],'am','С I используем am.'],
      ['She ___ my sister.',['am','is','are'],'is','С he/she/it используем is.'],
      ['You ___ welcome.',['am','is','are'],'are','С you используем are.'],
      ['They ___ at school.',['is','are','am'],'are','С they используем are.'],
      ['It ___ cold.',['are','am','is'],'is','С it используем is.']]},
    {title:'3. Отрицания и вопросы с to be',goal:'Сказать «не» и задать простой вопрос.',theory:'Отрицание: am not / is not (isn’t) / are not (aren’t). Вопрос: поставь am/is/are перед подлежащим. Короткий ответ: Yes, I am. / No, he isn’t.',examples:[['I am not busy.','Я не занят.'],['Is she at home?','Она дома?'],['Are they ready?','Они готовы?']],audio:'Are you ready? Is he your brother? I am not busy.',questions:[
      ['Выбери отрицание: «Он не дома».',['He is not at home.','He not is at home.','He are not at home.'],'He is not at home.','Not ставится после am/is/are.'],
      ['Как спросить «Ты готов?»',['Are you ready?','You are ready?','Is you ready?'],'Are you ready?','Вопрос начинается с Are.'],
      ['Краткая форма are not:',['aren’t','isn’t','amn’t'],'aren’t','Are not сокращается до aren’t.'],
      ['Правильный короткий ответ: Are they here? — Да.',['Yes, they are.','Yes, they is.','Yes, are they.'],'Yes, they are.','В коротком ответе сохраняем подлежащее и to be.'],
      ['Как сказать «Я не опоздал»?',['I am not late.','I not am late.','I is not late.'],'I am not late.','С I используется am not.']]},
    {title:'4. Have / has',goal:'Говорить, что у тебя есть.',theory:'Have = иметь. I/you/we/they have; he/she/it has. В разговорной речи часто говорят I have a car — «У меня есть машина».',examples:[['I have a dog.','У меня есть собака.'],['She has a brother.','У неё есть брат.'],['They have two children.','У них двое детей.']],audio:'I have a family. He has a car. We have time.',questions:[
      ['I ___ a phone.',['have','has','am'],'have','С I используем have.'],
      ['He ___ a sister.',['have','has','are'],'has','С he используем has.'],
      ['They ___ a house.',['has','have','is'],'have','С they используем have.'],
      ['My daughter ___ a toy.',['have','has','are'],'has','My daughter = she, поэтому has.'],
      ['We ___ time.',['has','have','is'],'have','С we используем have.']]},
    {title:'5. Present Simple: привычки',goal:'Рассказать о повседневных действиях.',theory:'Present Simple — регулярные действия и факты. I/you/we/they + глагол: I work. He/she/it + глагол с -s/-es: She works. Не путай с to be.',examples:[['I work every day.','Я работаю каждый день.'],['She likes tea.','Она любит чай.'],['They play football.','Они играют в футбол.']],audio:'I work. She works. They live here.',questions:[
      ['I ___ in Moscow.',['live','lives','living'],'live','С I глагол без окончания -s.'],
      ['He ___ coffee.',['like','likes','liking'],'likes','С he добавляем -s.'],
      ['They ___ English.',['study','studies','studys'],'study','С they используем начальную форму.'],
      ['My son ___ every day.',['play','plays','playing'],'plays','My son = he, добавляем -s.'],
      ['We ___ at home.',['work','works','working'],'work','С we — начальная форма.']]},
    {title:'6. Present Simple: do / does',goal:'Строить вопросы и отрицания.',theory:'Вопрос: Do I/you/we/they + глагол? Does he/she/it + глагол? Отрицание: don’t / doesn’t + глагол. После does/doesn’t у основного глагола нет -s.',examples:[['Do you work?','Ты работаешь?'],['She doesn’t drive.','Она не водит машину.'],['Does he live here?','Он живёт здесь?']],audio:'Do you like tea? Does she work? He does not drive.',questions:[
      ['___ you speak English?',['Do','Does','Are'],'Do','С you вопрос начинается с Do.'],
      ['___ she work here?',['Do','Does','Is'],'Does','С she используем Does.'],
      ['He ___ like milk.',['doesn’t','don’t','isn’t'],'doesn’t','С he — doesn’t.'],
      ['После doesn’t глагол:',['без -s','с -s','в форме -ing'],'без -s','Правильно: He doesn’t work.'],
      ['Как сказать «Они не живут здесь»?',['They don’t live here.','They doesn’t live here.','They not live here.'],'They don’t live here.','С they используем don’t.']]},
    {title:'7. Артикли и множественное число',goal:'Говорить об одном и нескольких предметах.',theory:'A ставим перед исчисляемым словом в единственном числе, если следующий звук согласный: a book. An — если следующий звук гласный: an apple. The — когда предмет конкретный/известный. Обычно множественное число образуется добавлением -s.',examples:[['a book','книга (какая-то)'],['an apple','яблоко (какое-то)'],['the car','эта/конкретная машина'],['two books','две книги']],audio:'A book. An apple. The car. Two books.',questions:[
      ['___ apple',['a','an','the'],'an','Apple начинается с гласного звука.'],
      ['___ book',['a','an','are'],'a','Book начинается с согласного звука.'],
      ['Как образовать множественное число от cat?',['cats','cates','caties'],'cats','Обычно добавляем -s.'],
      ['Когда чаще всего нужен the?',['Когда предмет конкретный','Перед каждым существительным','Только во множественном числе'],'Когда предмет конкретный','The указывает на конкретный/известный предмет.'],
      ['Выбери верно:',['two cars','two car','two a cars'],'two cars','После two существительное обычно во множественном числе.']]},
    {title:'8. Вопросительные слова и порядок слов',goal:'Задавать первые вопросы.',theory:'What — что/какой; where — где; who — кто; when — когда; why — почему; how — как. Частая схема: вопросительное слово + do/does или am/is/are + подлежащее + остальная часть.',examples:[['Where do you live?','Где ты живёшь?'],['What is your name?','Как тебя зовут?'],['When does he work?','Когда он работает?']],audio:'What is your name? Where do you live? How are you?',questions:[
      ['Как спросить «Где ты живёшь?»',['Where do you live?','What do you live?','Where you do live?'],'Where do you live?','Where + do + you + live.'],
      ['What означает:',['что / какой','где','когда'],'что / какой','What = что или какой.'],
      ['Who означает:',['кто','почему','как'],'кто','Who = кто.'],
      ['Как спросить «Как дела?»',['How are you?','Where are you?','What are you?'],'How are you?','How = как.'],
      ['Выбери правильный порядок: «Когда она работает?»',['When does she work?','When she does work?','When do she works?'],'When does she work?','Does стоит перед подлежащим, основной глагол без -s.']]}
  ];
  const KEY='familyCenterEnglishGrammarA1_v1';
  const $=id=>document.getElementById(id);
  let progress={};
  try{progress=JSON.parse(localStorage.getItem(KEY)||'{}')||{};}catch(e){progress={};}
  let active=0,questionIndex=0,correct=0,answered=false,resultShown=false;
  function save(){try{localStorage.setItem(KEY,JSON.stringify(progress));}catch(e){}window.dispatchEvent(new CustomEvent('family-english-progress'));}
  function speak(text){
    if(!('speechSynthesis' in window)){alert('На устройстве недоступно озвучивание. Используй русскую подсказку.');return;}
    window.speechSynthesis.cancel();
    const u=new SpeechSynthesisUtterance(text);u.lang='en-US';u.rate=.82;
    const voice=window.speechSynthesis.getVoices().find(v=>/^en(-|_)/i.test(v.lang));if(voice)u.voice=voice;
    window.speechSynthesis.speak(u);
  }
  function vocabularyDone(){try{const p=JSON.parse(localStorage.getItem('familyCenterEnglishUnitsA1_v1')||'{}')||{};return Array.from({length:11},(_,i)=>p[i]&&p[i].done).every(Boolean);}catch(e){return false;}}
  function render(){
    if(!$('grammar-list'))return;
    const vocabReady=vocabularyDone();
    const done=lessons.filter((_,i)=>progress[i]&&progress[i].done).length;
    $('grammar-progress').textContent='Прогресс: '+done+' из '+lessons.length+' уроков';
    $('grammar-percent').textContent=Math.round(done/lessons.length*100)+'%';
    $('grammar-bar').style.width=Math.round(done/lessons.length*100)+'%';
    const list=$('grammar-list');list.innerHTML='';
    const lockNote=document.getElementById('grammar-lock-note');if(lockNote)lockNote.style.display=vocabReady?'none':'block';
    lessons.forEach((lesson,i)=>{
      const unlocked=vocabReady&&(i===0||lessons.slice(0,i).every((_,n)=>progress[n]&&progress[n].done));
      const done=!!(progress[i]&&progress[i].done),b=document.createElement('button');
      b.type='button';b.className=done?'success':'secondary';b.disabled=!unlocked;
      b.style.cssText='height:auto;min-height:52px;padding:10px;text-align:left;display:flex;justify-content:space-between;align-items:center;gap:8px;';
      const label=document.createElement('span');label.textContent=(done?'✓ ':unlocked?'▶ ':'🔒 ')+lesson.title;
      const status=document.createElement('small');status.textContent=done?'Пройден':unlocked?'Начать →':'Закрыт';
      b.append(label,status);b.addEventListener('click',()=>open(i));list.appendChild(b);
    });
  }
  const grammarWordGroups=[
    ['Базовые слова','Описание и общение'],
    ['Семья','Места и транспорт'],
    ['Семья','Дом'],
    ['Семья','Дом','Работа'],
    ['Работа','Каждый день','Еда'],
    ['Работа','Покупки','Места и транспорт'],
    ['Дом','Еда','Покупки'],
    ['Даты и время','Места и транспорт','Описание и общение']
  ];
  function renderLessonVocabulary(index){
    const box=$('grammar-vocabulary');if(!box)return;box.innerHTML='';
    const api=window.FamilyEnglishVocabulary,all=api&&Array.isArray(api.words)?api.words:[];
    const groups=grammarWordGroups[index]||[];
    const chosen=all.filter(w=>groups.includes(w.category)).slice(0,8);
    const heading=document.createElement('b');heading.textContent='Лексика для этого правила';box.appendChild(heading);
    const list=document.createElement('div');list.style.cssText='display:grid;grid-template-columns:repeat(auto-fit,minmax(125px,1fr));gap:7px;margin-top:8px;';
    chosen.forEach(w=>{
      const item=document.createElement('div');item.style.cssText='border:1px solid var(--border);border-radius:9px;padding:8px;display:flex;justify-content:space-between;align-items:center;gap:5px;';
      const label=document.createElement('span'),en=document.createElement('b'),ru=document.createElement('small');
      en.textContent=w.word;ru.textContent=w.translation;ru.style.cssText='display:block;color:var(--muted);font-size:11px;';
      label.append(en,ru);const audio=document.createElement('button');audio.type='button';audio.className='secondary small';audio.textContent='🔊';audio.addEventListener('click',()=>speak(w.word));
      item.append(label,audio);list.appendChild(item);
    });
    box.appendChild(list);
  }
  function open(i){
    active=i;questionIndex=0;correct=0;answered=false;resultShown=false;
    $('grammar-stage').style.display='block';
    $('grammar-stage-title').textContent=lessons[i].title;
    $('grammar-theory').textContent=lessons[i].theory;
    renderLessonVocabulary(i);
    const examples=$('grammar-examples');examples.innerHTML='';
    lessons[i].examples.forEach(pair=>{
      const row=document.createElement('div');row.style.cssText='padding:9px 0;border-bottom:1px solid var(--border);display:flex;justify-content:space-between;gap:10px;align-items:center;';
      const t=document.createElement('span');const strong=document.createElement('b');strong.textContent=pair[0];const small=document.createElement('small');small.style.cssText='display:block;color:var(--muted);';small.textContent=pair[1];t.append(strong,small);
      const audio=document.createElement('button');audio.type='button';audio.className='secondary small';audio.textContent='🔊';audio.addEventListener('click',()=>speak(pair[0]));
      row.append(t,audio);examples.appendChild(row);
    });
    $('grammar-audio').onclick=()=>speak(lessons[i].audio);
    $('grammar-quiz').style.display='block';showQuestion();
    $('grammar-stage').scrollIntoView({behavior:'smooth',block:'start'});
  }
  function showQuestion(){
    const q=lessons[active].questions[questionIndex];answered=false;
    $('grammar-qcount').textContent='Вопрос '+(questionIndex+1)+' из 5';
    $('grammar-question').textContent=q[0];$('grammar-feedback').textContent='';
    const opts=$('grammar-options');opts.innerHTML='';
    q[1].forEach(option=>{
      const b=document.createElement('button');b.type='button';b.className='secondary';b.style.cssText='height:auto;min-height:44px;text-align:left;padding:10px;';
      b.textContent=option;b.addEventListener('click',()=>answer(option,b));opts.appendChild(b);
    });
    $('grammar-next').style.display='none';
  }
  function answer(option,button){
    if(answered)return;answered=true;
    const q=lessons[active].questions[questionIndex],ok=option===q[2];
    if(ok)correct++;
    Array.from($('grammar-options').children).forEach(b=>{b.disabled=true;if(b.textContent===q[2]){b.style.background='#16a34a';b.style.color='#fff';}});
    if(!ok){button.style.background='#dc2626';button.style.color='#fff';}
    $('grammar-feedback').textContent=(ok?'✓ Верно. ':'✗ Правильный ответ: '+q[2]+'. ')+q[3];
    $('grammar-next').style.display='block';
  }
  function finish(){
    resultShown=true;
    const passed=correct>=4;
    window.FamilyEnglishStats?.record({type:'grammar-test',title:lessons[active].title,score:correct,total:5,passed});
    $('grammar-question').textContent='Результат: '+correct+' из 5';
    $('grammar-options').innerHTML='';
    $('grammar-feedback').textContent=passed?'Урок зачтён! Открыт следующий урок.':'Пока не хватает правильных ответов. Нужно 4 из 5 — повтори объяснение и попробуй ещё раз.';
    $('grammar-next').textContent=passed?(active===lessons.length-1?'Завершить курс A1':'К списку уроков'):'Повторить тест';
    $('grammar-next').style.display='block';
    if(passed){progress[active]={done:true,score:correct,completedAt:new Date().toISOString()};save();render();}
  }
  function next(){
    if(questionIndex===4){finish();return;}
    questionIndex++;showQuestion();
  }
  document.addEventListener('DOMContentLoaded',render);
  if($('grammar-list')){
    render();
    $('grammar-next').addEventListener('click',()=>{
      // A failed attempt also sets resultShown; handle its retry action first.
      if($('grammar-next').textContent==='Повторить тест'){questionIndex=0;correct=0;resultShown=false;showQuestion();return;}
      if(resultShown){$('grammar-quiz').style.display='none';$('grammar-stage').style.display='none';return;}
      if(questionIndex===4){finish();return;}
      next();
    });
    $('grammar-close').addEventListener('click',()=>{$('grammar-stage').style.display='none';});
  }
})();