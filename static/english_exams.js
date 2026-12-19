(() => {
  'use strict';
  const KEY='familyCenterEnglishExams_v1';
  const $=id=>document.getElementById(id);
  const read=k=>{try{return JSON.parse(localStorage.getItem(k)||'{}')||{};}catch(e){return {};}};
  const shuffle=items=>{const out=items.slice();for(let i=out.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[out[i],out[j]]=[out[j],out[i]];}return out;};
  const save=s=>{try{localStorage.setItem(KEY,JSON.stringify(s));}catch(e){}};
  const countDone=(key,total)=>{const p=read(key);let n=0;for(let i=0;i<total;i++)if(p[i]&&p[i].done)n++;return n===total;};
  const bank={
    a0:[
      ['Алфавит','Какая буква идёт сразу после C?',['A','B','D','E'],'D','Порядок: A, B, C, D.'],
      ['Алфавит','Какая буква стоит перед M?',['L','N','K','O'],'L','Перед M стоит L.'],
      ['Звуки и чтение','Как обычно читается сочетание sh в слове shop?',['ш','ч','с','х'],'ш','Sh обычно передаёт звук «ш».'],
      ['Звуки и чтение','Какое слово начинается со звука /b/?',['book','cat','sun','fish'],'book','Book начинается со звука /b/.'],
      ['Звуки и чтение','Выбери слово со звуком /æ/ как в cat.',['bag','home','five','blue'],'bag','В bag короткий звук /æ/.'],
      ['Словарь','Что означает слово hello?',['привет','пока','спасибо','пожалуйста'],'привет','Hello — привет или здравствуйте.'],
      ['Словарь','Как переводится family?',['семья','друг','дом','работа'],'семья','Family — семья.'],
      ['Словарь','Что означает water?',['вода','молоко','хлеб','чай'],'вода','Water — вода.'],
      ['Словарь','Как сказать «дом»?',['house','school','shop','car'],'house','House — дом.'],
      ['Простые фразы','Выбери правильный перевод I am Alex.',['Я Алекс.','Ты Алекс.','Он Алекс.','Мы Алекс.'],'Я Алекс.','I — я, am — форма глагола to be.'],
      ['Простые фразы','Как сказать «Спасибо»?',['Thank you.','Good night.','I am fine.','See you.'],'Thank you.','Thank you — спасибо.'],
      ['Простые фразы','Как ответить на How are you? фразой «Я хорошо»?',['I am fine.','I am name.','You are fine.','I fine am.'],'I am fine.','I am fine — у меня всё хорошо.'],
      ['Чтение','Прочитай: Tom has a cat. Что есть у Тома?',['Кошка','Собака','Машина','Книга'],'Кошка','Cat означает «кошка» или «кот».'],
      ['Чтение','Прочитай: This is my book. Что это?',['Моя книга','Мой дом','Моя семья','Моя школа'],'Моя книга','Book — книга, my — мой/моя.'],
      ['Диалог','A: Hello! B: ... Выбери подходящий ответ.',['Hello!','Good night!','I am water.','Thank you, goodbye yesterday.'],'Hello!','В ответ на приветствие можно сказать Hello!']
    ],
    a1:[
      ['Словарь','Как переводится busy?',['занятой','свободный','голодный','счастливый'],'занятой','Busy — занятой.'],
      ['Словарь','Выбери перевод expensive.',['дорогой','дешёвый','быстрый','вкусный'],'дорогой','Expensive — дорогой.'],
      ['Словарь','Как переводится left?',['налево / левый','направо / правый','внутри','снаружи'],'налево / левый','Left — налево или левый.'],
      ['Словарь','Как сказать «завтрак»?',['breakfast','dinner','lunch','snack'],'breakfast','Breakfast — завтрак.'],
      ['Словарь','Что означает meeting?',['встреча','перерыв','должность','письмо'],'встреча','Meeting — встреча.'],
      ['Грамматика','She ___ a teacher.',['is','are','am','be'],'is','С she используется is.'],
      ['Грамматика','They ___ to work every day.',['go','goes','going','is go'],'go','С they в Present Simple используем начальную форму глагола.'],
      ['Грамматика','___ he like coffee?',['Does','Do','Is','Are'],'Does','С he в вопросе Present Simple используется Does.'],
      ['Грамматика','I ___ tired now.',['am','is','are','be'],'am','С I используется am: I am tired.'],
      ['Грамматика','There ___ two apples on the table.',['are','is','am','be'],'are','С множественным числом используется are.'],
      ['Грамматика','Выбери правильный артикль: ___ apple.',['an','a','thee','no'],'an','Перед гласным звуком в исчисляемом единственном числе — an.'],
      ['Грамматика','Как правильно сказать «У неё нет машины»?',['She doesn’t have a car.','She don’t has a car.','She isn’t have a car.','She not have car.'],'She doesn’t have a car.','После doesn’t глагол ставится в начальную форму have.'],
      ['Чтение','Прочитай: Anna gets up in the morning. She eats an apple. Что ест Анна?',['Яблоко','Хлеб','Рыбу','Рис'],'Яблоко','Apple — яблоко, eats — ест.'],
      ['Чтение','Прочитай: Mark works in a hospital. He is busy. Где работает Марк?',['В больнице','В школе','В магазине','В банке'],'В больнице','Hospital — больница, works — работает.'],
      ['Чтение','Прочитай: The room is big. The table is in the room. Какая комната?',['Большая','Маленькая','Холодная','Новая'],'Большая','Big — большой.'],
      ['Диалог','В кафе ты хочешь воду. Как вежливо попросить?',['Can I have water, please?','I am water, please.','Water you are?','I have please water yesterday.'],'Can I have water, please?','Can I have…? — Можно мне…?'],
      ['Диалог','В магазине продавец спрашивает “Can I help you?” Как ответить «Да, я ищу молоко»?',['Yes, I’m looking for milk.','Yes, I am milk.','No, I look yesterday.','I have  milk?'],'Yes, I’m looking for milk.','I’m looking for… — Я ищу…'],
      ['Диалог','Ты спрашиваешь, где вокзал. Какой вопрос правильный?',['Where is the station?','Where the station is?','What station are?','Where is station the?'],'Where is the station?','Where is…? — Где находится…?'],
      ['Диалог','Как сказать «Иди налево»?',['Go left.','Go right.','Come home.','Go to sleep.'],'Go left.','Go left — иди налево.'],
      ['Практика','Как сказать «Я устал»?',['I am tired.','I tired am.','I are tired.','I have tired.'],'I am tired.','I am + прилагательное: I am tired.'],
      ['Грамматика','There ___ a book on the table.',['is','are','am','be'],'is','There is используется с одним предметом.'],
      ['Грамматика','She ___ swim very well.',['can','cans','is can','canning'],'can','После can основной глагол используется без окончания.'],
      ['Грамматика','The cat is ___ the table.',['under','between','behind of','at to'],'under','Under означает «под».'],
      ['Грамматика','This is ___ brother.',['my','me','I','mine is'],'my','Перед существительным используем притяжательное my.'],
      ['Грамматика','Как спросить «Она дома?»',['Is she at home?','She is at home?','Does she at home?','Are she at home?'],'Is she at home?','В вопросе с to be ставим is перед подлежащим.'],
      ['Грамматика','Look! The children ___ in the garden.',['are playing','play','plays','is playing'],'are playing','Look! показывает действие сейчас: are + playing.'],
      ['Грамматика','I usually ___ coffee, but now I ___ tea.',['drink / am drinking','am drinking / drink','drinks / drinking','drink / drink'],'drink / am drinking','Привычка — Present Simple; действие сейчас — Present Continuous.'],
      ['Грамматика','Yesterday she ___ at home.',['was','were','is','did'],'was','С she в прошедшем времени to be используем was.'],
      ['Грамматика','___ you visit your friend yesterday?',['Did','Do','Were','Are'],'Did','Вопрос Past Simple: Did + подлежащее + начальная форма.'],
      ['Грамматика','We ___ to the park last Sunday.',['went','goed','go','gone'],'went','Go — неправильный глагол, Past Simple — went.'],
      ['Грамматика','I think I ___ help you.',['will','am will','will to','wills'],'will','После will ставим глагол без to и окончаний.'],
      ['Функции','Как вежливо заказать чашку чая?',['I’d like a cup of tea, please.','I like cup tea yesterday.','Give me tea now.','I am tea, please.'],'I’d like a cup of tea, please.','I’d like… — вежливый способ попросить или заказать что-либо.']
    ]
  };
  const listeningBank={
    a0:[
      ['Аудирование','Прослушай фразу и выбери её значение.',['Я дома.','Меня зовут Анна.','Это моя книга.'],'Меня зовут Анна.','My name is Anna. — Меня зовут Анна.','My name is Anna.'],
      ['Аудирование','Прослушай фразу и выбери её значение.',['У меня есть собака.','У меня есть книга.','Я люблю кофе.'],'У меня есть книга.','I have a book. — У меня есть книга.','I have a book.'],
      ['Аудирование','Прослушай фразу и выбери её значение.',['До завтра.','Доброе утро.','Спокойной ночи.'],'До завтра.','See you tomorrow. — Увидимся завтра.','See you tomorrow.']
    ],
    a1:[
      ['Аудирование','Прослушай фразу и выбери её значение.',['Она работает в офисе.','Она живёт в отеле.','Она ищет работу.'],'Она работает в офисе.','She works in an office. — Она работает в офисе.','She works in an office.'],
      ['Аудирование','Прослушай фразу и выбери её значение.',['Поверните направо на следующей улице.','Идите прямо до станции.','Поверните налево у банка.'],'Поверните налево у банка.','Turn left at the bank. — Поверните налево у банка.','Turn left at the bank.'],
      ['Аудирование','Прослушай фразу и выбери её значение.',['Где эти яблоки?','Сколько стоят эти яблоки?','Можно мне одно яблоко?'],'Сколько стоят эти яблоки?','How much are these apples? — Сколько стоят эти яблоки?','How much are these apples?']
    ]
  };
  let level=null,questions=[],index=0,score=0,answered=false,speechRecognition=null;
  function stopExamSpeech(){if(speechRecognition){try{speechRecognition.abort();}catch(e){}speechRecognition=null;}if('speechSynthesis'in window)speechSynthesis.cancel();}
  function examSpeak(text,rate){
    if(!('speechSynthesis'in window)){$('english-exam-speaking-result').textContent='Озвучка недоступна в этом браузере. Прочитай фразу и повтори самостоятельно.';return;}
    speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.lang='en-US';u.rate=rate||0.82;
    const voice=speechSynthesis.getVoices().find(v=>/^en(-|_)/i.test(v.lang));if(voice)u.voice=voice;speechSynthesis.speak(u);
  }
  function startExamMic(){
    const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
    if(!SR){$('english-exam-speaking-result').textContent='Распознавание речи не поддерживается. Повтори фразу самостоятельно и нажми «Я повторил».';return;}
    stopExamSpeech();speechRecognition=new SR();speechRecognition.lang='en-US';speechRecognition.interimResults=false;speechRecognition.maxAlternatives=1;
    $('english-exam-speaking-result').textContent='Слушаю… Произнеси фразу на английском.';
    speechRecognition.onresult=e=>{
      const said=e.results?.[0]?.[0]?.transcript||'',expected=questions[index]?.[5]||'';
      const norm=s=>s.toLowerCase().replace(/[^a-z0-9 ]/g,' ').split(/\s+/).filter(Boolean);
      const a=norm(expected),b=norm(said),matched=a.filter(w=>b.includes(w)).length,pct=a.length?Math.round(matched/a.length*100):0;
      $('english-exam-speaking-result').textContent='Распознано: “'+said+'”. Совпадение слов: '+pct+'%. Это ориентир, а не фонетическая оценка.';
      window.FamilyEnglishStats?.record({type:'exam-speaking',title:'Устный ответ '+level.toUpperCase(),score:matched,total:a.length,passed:pct>=80});speechRecognition=null;
    };
    speechRecognition.onerror=e=>{$('english-exam-speaking-result').textContent=e.error==='not-allowed'?'Нет доступа к микрофону. Разреши его в браузере или повтори самостоятельно.':'Не удалось распознать речь. Попробуй ещё раз или повтори самостоятельно.';speechRecognition=null;};
    speechRecognition.onend=()=>{speechRecognition=null;};try{speechRecognition.start();}catch(e){$('english-exam-speaking-result').textContent='Не удалось запустить микрофон. Повтори фразу самостоятельно.';speechRecognition=null;}
  }
  function progress(){
    const a0=countDone('familyCenterEnglishA0_v1',7)&&countDone('familyCenterEnglishReading_v1',12)&&countDone('familyCenterEnglishFoundationsA0_v1',10);
    const a1=countDone('familyCenterEnglishUnitsA1_v1',11)&&countDone('familyCenterEnglishGrammarA1_v1',18)&&countDone('familyCenterEnglishDialogsA1_v1',10);
    const state=read(KEY),passedA0=(state.a0||[]).some(x=>x&&x.passed===true&&Number(x.percent)>=80);
    return {a0,a1,passedA0};
  }
  function historyText(){
    const state=read(KEY),parts=[];
    ['a0','a1'].forEach(k=>{const list=state[k]||[];if(list.length){const best=Math.max(...list.map(x=>x.percent));parts.push((k==='a0'?'A0':'A1')+': '+list.length+' попыт. · лучший результат '+best+'%');}});
    $('english-exam-last-results').textContent=parts.length?'Твои результаты: '+parts.join(' | '):'Результаты экзаменов появятся здесь после первой попытки.';
  }
  function renderLevels(){
    const p=progress(),box=$('english-exam-levels');if(!box)return;box.innerHTML='';
    const levels=[
      {id:'a0',name:'Экзамен A0 · Основы',ready:p.a0,detail:'Алфавит, звуки, чтение и первые фразы · 18 вопросов'},
      {id:'a1',name:'Экзамен A1 · Начальный уровень',ready:p.a0&&p.passedA0&&p.a1,detail:'Словарь, грамматика, чтение и диалоги · 35 вопросов'}
    ];
    levels.forEach(item=>{
      const row=document.createElement('div');row.style.cssText='border:1px solid var(--border);border-radius:10px;padding:10px;display:grid;gap:7px;';
      const title=document.createElement('b');title.textContent=item.name;
      const detail=document.createElement('small');detail.style.cssText='color:var(--muted);';detail.textContent=item.detail;
      const state=document.createElement('small');state.style.cssText='color:var(--muted);';
      state.textContent=item.ready?(item.id==='a1'?'Доступен: пройдены темы курса и зачтён A0':'Доступен: пройдены алфавит, чтение и первые фразы'):(item.id==='a0'?'Сначала заверши алфавит, 12 уроков чтения и 10 уроков первых фраз':'Для доступа нужны пройденные темы A1 (включая 18 уроков грамматики) и зачтённый экзамен A0');
      const btn=document.createElement('button');btn.type='button';btn.className='primary';btn.disabled=!item.ready;btn.textContent=item.ready?'Начать экзамен':'Пока закрыт';btn.onclick=()=>start(item.id);
      row.append(title,detail,state,btn);box.appendChild(row);
    });
    historyText();
  }
  function a1VocabularyQuestions(){
    const vocab=window.FamilyEnglishVocabulary?.words||[];
    if(!vocab.length)return bank.a1.filter(q=>q[0]==='Словарь');
    return shuffle(vocab).slice(0,5).map(item=>{
      const answer=item.translation;
      const wrong=shuffle([...new Set(vocab.filter(word=>word.translation&&word.translation!==answer).map(word=>word.translation))]).slice(0,3);
      return ['Словарь','Что означает «'+item.word+'»?',shuffle([answer,...wrong]),answer,item.word+' — '+answer+'.'];
    });
  }
  function start(id){
    const p=progress();if(id==='a0'?!p.a0:!p.a0||!p.passedA0||!p.a1){renderLevels();return;}
    stopExamSpeech();level=id;const core=id==='a1'?bank.a1.filter(q=>q[0]!=='Словарь').concat(a1VocabularyQuestions()):bank[id];questions=shuffle(core.concat(listeningBank[id]));index=0;score=0;answered=false;
    $('english-exam-stage').style.display='block';$('english-exam-title').textContent=id==='a0'?'Экзамен A0 · Основы':'Экзамен A1 · Начальный уровень';
    $('english-exam-next').style.display='none';showQuestion();$('english-exam-stage').scrollIntoView({behavior:'smooth',block:'start'});
  }
  function showQuestion(){
    answered=false;stopExamSpeech();const q=questions[index];
    $('english-exam-audio').style.display=q[5]?'block':'none';
    $('english-exam-speaking').style.display='none';
    $('english-exam-speaking-result').textContent='';
    $('english-exam-progress').textContent='Вопрос '+(index+1)+' из '+questions.length;
    $('english-exam-bar').style.width=Math.round(index/questions.length*100)+'%';
    $('english-exam-category').textContent=q[0];$('english-exam-question').textContent=q[1];$('english-exam-feedback').textContent='';
    $('english-exam-play').disabled=!('speechSynthesis'in window);$('english-exam-play-slow').disabled=!('speechSynthesis'in window);
    $('english-exam-next').style.display='none';$('english-exam-next').textContent=index===questions.length-1?'Завершить экзамен':'Следующий вопрос';
    const box=$('english-exam-options');box.innerHTML='';
    shuffle(q[2]).forEach(option=>{
      const b=document.createElement('button');b.type='button';b.className='secondary';b.style.cssText='height:auto;min-height:44px;text-align:left;padding:10px;';b.textContent=option;
      b.onclick=()=>answer(option,b);box.appendChild(b);
    });
  }
  function answer(option,button){
    if(answered)return;answered=true;const q=questions[index],correct=option===q[3];if(correct)score++;
    Array.from($('english-exam-options').children).forEach(b=>{b.disabled=true;if(b.textContent===q[3]){b.style.background='#16a34a';b.style.color='#fff';}});
    if(!correct){button.style.background='#dc2626';button.style.color='#fff';}
    $('english-exam-feedback').textContent=(correct?'✓ Верно. ':'✗ Правильный ответ: '+q[3]+'. ')+q[4];
    if(q[5]){
      $('english-exam-speaking-model').textContent=q[5];$('english-exam-speaking-translation').textContent=q[4].split(' — ')[1]||'';
      $('english-exam-speaking').style.display='block';$('english-exam-speaking-result').textContent='Повтори фразу вслух. Микрофонная оценка учитывается отдельно и не влияет на проходной балл.';
    }
    $('english-exam-next').style.display='block';
  }
  function finish(){
    stopExamSpeech();const total=questions.length,percent=Math.round(score/total*100),passed=percent>=80,at=new Date().toISOString();
    const state=read(KEY),attempt={score,total,percent,passed,at},history=Array.isArray(state[level])?state[level]:[];history.push(attempt);const bestPassed=history.filter(x=>x&&x.passed&&Number(x.percent)>=80).sort((a,b)=>Number(b.percent)-Number(a.percent)||new Date(b.at)-new Date(a.at))[0]||null;const latest=history.slice(-49);state[level]=bestPassed&&!latest.includes(bestPassed)?[bestPassed,...latest]:history.slice(-50);save(state);
    window.FamilyEnglishStats?.record({type:level+'-test',title:level==='a0'?'Итоговый экзамен A0':'Итоговый экзамен A1',score,total,passed});
    $('english-exam-progress').textContent='Экзамен завершён';
    $('english-exam-bar').style.width='100%';
    $('english-exam-category').textContent=passed?'ЭКЗАМЕН ЗАЧТЁН':'НУЖНА ЕЩЁ ОДНА ПОПЫТКА';
    $('english-exam-question').textContent=score+' из '+total+' правильных ответов · '+percent+'%';
    $('english-exam-options').innerHTML='';$('english-exam-audio').style.display='none';$('english-exam-speaking').style.display='none';
    $('english-exam-feedback').textContent=passed?(level==='a0'?'Отлично! Основы английского подтверждены. Теперь после завершения курса A1 будет доступен следующий экзамен.':'Поздравляю! Ты успешно прошёл итоговый экзамен A1.'):'Для зачёта нужно не менее 80%. Посмотри темы, в которых были ошибки, и попробуй снова.';
    $('english-exam-next').style.display='none';renderLevels();
    window.dispatchEvent(new Event('family-english-progress'));
  }
  $('english-exam-next')?.addEventListener('click',()=>{if(index===questions.length-1){finish();return;}index++;showQuestion();});
  $('english-exam-close')?.addEventListener('click',()=>{stopExamSpeech();$('english-exam-stage').style.display='none';renderLevels();});
  $('english-exam-play')?.addEventListener('click',()=>examSpeak(questions[index]?.[5],0.82));
  $('english-exam-play-slow')?.addEventListener('click',()=>examSpeak(questions[index]?.[5],0.62));
  $('english-exam-speaking-audio')?.addEventListener('click',()=>examSpeak(questions[index]?.[5],0.78));
  $('english-exam-speaking-mic')?.addEventListener('click',startExamMic);
  $('english-exam-speaking-self')?.addEventListener('click',()=>{$('english-exam-speaking-result').textContent='Отмечено: ты самостоятельно повторил фразу. Автоматическая оценка не проводилась.';});
  document.addEventListener('DOMContentLoaded',renderLevels);
  window.addEventListener('storage',renderLevels);
  window.addEventListener('family-english-progress',renderLevels);
  window.addEventListener('family-english-sync-ready',renderLevels);
  window.addEventListener('family-english-legacy-imported',renderLevels);
  renderLevels();
  window.FamilyEnglishExams={refresh:renderLevels};
})();
