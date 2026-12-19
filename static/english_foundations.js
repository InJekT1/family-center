(() => {
  'use strict';
  const KEY='familyCenterEnglishFoundationsA0_v1';
  const $=id=>document.getElementById(id);
  const read=()=>{try{return JSON.parse(localStorage.getItem(KEY)||'{}')||{};}catch(e){return {};}};
  let state=read(),active=0,questions=[],index=0,score=0,wrong=[];
  const lessons=[
    {title:'Приветствия и вежливые слова',goal:'Поздороваться, попрощаться и поблагодарить.',theory:'В английском важно выбирать приветствие по ситуации. Hello подходит почти всегда. Hi — более неформальное «привет». Please добавляют к просьбе, thank you — к благодарности.',vocab:[['Hello!','Здравствуйте! / Привет!'],['Hi!','Привет!'],['Good morning!','Доброе утро!'],['Good evening!','Добрый вечер!'],['Goodbye!','До свидания!'],['Please.','Пожалуйста (в просьбе).'],['Thank you.','Спасибо.'],['You’re welcome.','Не за что.'],['Sorry.','Извините / Прости.'],['Excuse me.','Извините (чтобы обратиться).']],examples:[['Hello! How are you?','Привет! Как дела?'],['Thank you very much.','Большое спасибо.'],['Goodbye! See you.','До свидания! До встречи.']],audio:'Hello. Good morning. Thank you. Goodbye.',questions:[
      ['Как вежливо сказать «Спасибо»?',['Thank you.','Please.','Sorry.'],'Thank you.','Thank you означает «спасибо».'],
      ['Как обратиться к человеку, чтобы привлечь внимание?',['Excuse me.','Good night.','You are welcome.'],'Excuse me.','Excuse me используют, чтобы вежливо обратиться.'],
      ['Что ответить на Thank you?',['You’re welcome.','Good morning.','I am fine.'],'You’re welcome.','You’re welcome — «пожалуйста», «не за что».'],
      ['Как поздороваться утром?',['Good morning!','Good evening!','Goodbye!'],'Good morning!','Morning — утро.'],
      ['Как попрощаться?',['Goodbye!','Hello!','Please!'],'Goodbye!','Goodbye означает «до свидания».']]},
    {title:'Знакомство и имя',goal:'Представиться и спросить имя собеседника.',theory:'My name is… — «Меня зовут…». Можно короче: I’m… (I am…). Чтобы спросить имя, скажи What is your name? или What’s your name? Вежливый ответ: Nice to meet you — приятно познакомиться.',vocab:[['my','мой / моя / моё'],['your','твой / ваш'],['name','имя'],['What?','Что? / Какой?'],['I am / I’m','Я…'],['Nice to meet you.','Приятно познакомиться.']],examples:[['My name is Alex.','Меня зовут Алекс.'],['I’m Anna.','Я Анна.'],['What’s your name?','Как тебя зовут?'],['Nice to meet you.','Приятно познакомиться.']],audio:'My name is Alex. What is your name? Nice to meet you.',questions:[
      ['Как сказать «Меня зовут Анна»?',['My name is Anna.','Your name Anna.','I name Anna.'],'My name is Anna.','My name is… — устойчивая конструкция «Меня зовут…».'],
      ['Как спросить «Как тебя зовут?»?',['What is your name?','How old are you?','Where are you?'],'What is your name?','What is your name? буквально «Какое твоё имя?».'],
      ['Что означает I’m?',['I am','I have','I go'],'I am','I’m — сокращённая форма I am.'],
      ['Что значит Nice to meet you?',['Приятно познакомиться','До завтра','Сколько тебе лет'],'Приятно познакомиться','Эта фраза звучит при знакомстве.'],
      ['Выбери правильное предложение.',['I am Alex.','I is Alex.','I are Alex.'],'I am Alex.','С местоимением I используется am.']]},
    {title:'Местоимения: кто говорит?',goal:'Различать I, you, he, she, it, we, they.',theory:'Местоимение заменяет имя или предмет. I — я; you — ты или вы; he — он; she — она; it — оно или предмет; we — мы; they — они. В английском I всегда пишется с большой буквы.',vocab:[['I','я'],['you','ты / вы'],['he','он'],['she','она'],['it','оно / это'],['we','мы'],['they','они']],examples:[['I am here.','Я здесь.'],['She is my friend.','Она моя подруга.'],['He is at home.','Он дома.'],['We are ready.','Мы готовы.'],['They are happy.','Они счастливы.']],audio:'I, you, he, she, it, we, they.',questions:[
      ['Какое местоимение означает «они»?',['they','we','she'],'they','They — они.'],
      ['Как сказать «она»?',['she','he','it'],'she','She — она.'],
      ['Как сказать «мы»?',['we','you','they'],'we','We — мы.'],
      ['Какое местоимение означает «ты / вы»?',['you','I','he'],'you','You означает ты или вы.'],
      ['Какое местоимение обычно используют для предмета?',['it','she','we'],'it','Для предмета обычно используют it.']]},
    {title:'Глагол to be: am, is, are',goal:'Говорить, кто ты и где находишься.',theory:'To be — глагол «быть». В русском мы часто говорим «Я дома» без слова «есть», а в английском связка обязательна: I am, he/she/it is, you/we/they are. Не говори «I happy»: нужно «I am happy».',vocab:[['am','форма to be с I'],['is','форма to be с he / she / it'],['are','форма to be с you / we / they'],['happy','счастливый'],['ready','готовый'],['at home','дома']],examples:[['I am happy.','Я счастлив.'],['She is ready.','Она готова.'],['They are at home.','Они дома.'],['You are my friend.','Ты мой друг.']],audio:'I am happy. She is ready. They are at home.',questions:[
      ['I ___ ready.',['am','is','are'],'am','С I используем am.'],
      ['He ___ happy.',['am','is','are'],'is','С he используем is.'],
      ['We ___ at home.',['am','is','are'],'are','С we используем are.'],
      ['Как правильно сказать «Она здесь»?',['She is here.','She are here.','She am here.'],'She is here.','С she используется is.'],
      ['Как правильно сказать «Ты готов»?',['You are ready.','You is ready.','You am ready.'],'You are ready.','С you используется are.']]},
    {title:'Отрицание и вопрос с to be',goal:'Сказать «не» и задать простой вопрос.',theory:'Чтобы сказать «не», добавь not после am/is/are: I am not tired. Чтобы задать вопрос, поставь am/is/are перед человеком: Are you ready? Короткий ответ: Yes, I am. или No, I’m not.',vocab:[['not','не'],['yes','да'],['no','нет'],['here','здесь'],['tired','уставший'],['busy','занятой']],examples:[['I am not tired.','Я не устал.'],['Are you ready?','Ты готов?'],['Is she here?','Она здесь?'],['No, I am not.','Нет.']],audio:'Are you ready? I am not tired. Is she here?',questions:[
      ['Выбери отрицание «Я не занят».',['I am not busy.','I not am busy.','I is not busy.'],'I am not busy.','Not ставится после am.'],
      ['Как спросить «Ты готов?»?',['Are you ready?','You are ready?','Is you ready?'],'Are you ready?','В вопросе are ставится перед you.'],
      ['Как спросить «Она здесь?»?',['Is she here?','She is here?','Are she here?'],'Is she here?','Вопрос начинается с Is.'],
      ['Как ответить «Да, я готов»?',['Yes, I am.','Yes, I is.','Yes, am I.'],'Yes, I am.','Короткий ответ: Yes + местоимение + форма to be.'],
      ['Что означает not?',['не','да','здесь'],'не','Not делает высказывание отрицательным.']]},
    {title:'Числа от 0 до 20',goal:'Узнавать и произносить первые числа.',theory:'Числа нужны для возраста, времени, цены и адреса. Запоминай их небольшими группами. Обрати внимание на eleven (11), twelve (12), thirteen (13) и fifteen (15) — они не строятся так же просто, как обычные числа.',vocab:[['zero','ноль'],['one','один'],['two','два'],['three','три'],['four','четыре'],['five','пять'],['six','шесть'],['seven','семь'],['eight','восемь'],['nine','девять'],['ten','десять'],['eleven','одиннадцать'],['twelve','двенадцать'],['thirteen','тринадцать'],['fourteen','четырнадцать'],['fifteen','пятнадцать'],['sixteen','шестнадцать'],['seventeen','семнадцать'],['eighteen','восемнадцать'],['nineteen','девятнадцать'],['twenty','двадцать']],examples:[['I have two books.','У меня две книги.'],['She is ten.','Ей десять лет.'],['Room number five.','Комната номер пять.']],audio:'Zero, one, two, three, four, five, six, seven, eight, nine, ten.',questions:[
      ['Как будет «восемь»?',['eight','eighteen','eighty'],'eight','Eight — восемь.'],
      ['Как будет «двенадцать»?',['twelve','twenty','two'],'twelve','Twelve — двенадцать.'],
      ['Как будет «пятнадцать»?',['fifteen','fifty','five'],'fifteen','Fifteen — пятнадцать.'],
      ['Как будет «двадцать»?',['twenty','twelve','two'],'twenty','Twenty — двадцать.'],
      ['Как будет «ноль»?',['zero','one','ten'],'zero','Zero — ноль.']]},
    {title:'Возраст и простые личные сведения',goal:'Сказать, сколько тебе лет, и сообщить простую информацию.',theory:'Возраст в английском выражают с помощью to be: I am 20 years old. Не используй have для возраста. Вопрос: How old are you? — Сколько тебе лет? Для страны можно сказать I am from… — Я из…',vocab:[['How old…?','Сколько лет…?'],['years old','лет'],['from','из / от'],['live','жить'],['city','город'],['country','страна']],examples:[['How old are you?','Сколько тебе лет?'],['I am 20 years old.','Мне 20 лет.'],['I am from Russia.','Я из России.'],['I live in a city.','Я живу в городе.']],audio:'How old are you? I am twenty years old. I am from Russia.',questions:[
      ['Как спросить «Сколько тебе лет?»?',['How old are you?','How are you old?','What is your age old?'],'How old are you?','Правильная фраза — How old are you?'],
      ['Выбери правильный вариант «Мне 18 лет».',['I am 18 years old.','I have 18 years.','I is 18.'],'I am 18 years old.','Возраст выражается с помощью am/is/are.'],
      ['Что означает from?',['из','внутри','около'],'из','I am from… — Я из…'],
      ['Как сказать «Я живу в городе»?',['I live in a city.','I am live a city.','I lives in city.'],'I live in a city.','I live — «я живу».'],
      ['Как переводится city?',['город','страна','дом'],'город','City — город.']]},
    {title:'Английские команды и слова на уроке',goal:'Понимать простые инструкции и действия.',theory:'На занятиях и в приложениях часто встречаются короткие команды. Listen — слушай; repeat — повторяй; read — читай; write — пиши; open — открой; close — закрой. Это повелительная форма: команда начинается с глагола.',vocab:[['listen','слушать'],['repeat','повторять'],['read','читать'],['write','писать'],['open','открыть'],['close','закрыть'],['look','смотреть'],['say','сказать / произнести']],examples:[['Listen and repeat.','Слушай и повторяй.'],['Read the word.','Прочитай слово.'],['Write your name.','Напиши своё имя.'],['Open the book.','Открой книгу.']],audio:'Listen. Repeat. Read. Write. Open the book. Close the book.',questions:[
      ['Что означает listen?',['слушать','писать','открывать'],'слушать','Listen — слушать.'],
      ['Как сказать «Повторяй»?',['Repeat.','Read.','Close.'],'Repeat.','Repeat — повторяй.'],
      ['Что означает write?',['писать','смотреть','слушать'],'писать','Write — писать.'],
      ['Как сказать «Открой книгу»?',['Open the book.','Close the book.','Read the book.'],'Open the book.','Open — открыть.'],
      ['Что означает read?',['читать','повторять','говорить'],'читать','Read — читать.']]},
    {title:'Это…: this, a и простые предметы',goal:'Называть предметы вокруг себя.',theory:'This — это (рядом со мной). В простом предложении говорим This is a book — Это книга. Перед одним исчисляемым предметом в единственном числе обычно нужен a или an: a book, a table, an apple. An ставим перед гласным звуком, а не просто перед гласной буквой.',vocab:[['this','это / этот'],['book','книга'],['pen','ручка'],['table','стол'],['chair','стул'],['apple','яблоко'],['a / an','неопределённый артикль']],examples:[['This is a book.','Это книга.'],['This is a pen.','Это ручка.'],['This is an apple.','Это яблоко.'],['This is a table.','Это стол.']],audio:'This is a book. This is a pen. This is an apple.',questions:[
      ['Как сказать «Это книга»?',['This is a book.','This a book.','This are a book.'],'This is a book.','В конструкции This is… нужен глагол is.'],
      ['Выбери правильный вариант.',['an apple','a apple','the apple a'],'an apple','Перед apple используем an, потому что слово начинается с гласного звука.'],
      ['Что означает pen?',['ручка','книга','стол'],'ручка','Pen — ручка.'],
      ['Что означает this?',['это / этот','там','они'],'это / этот','This указывает на предмет рядом.'],
      ['Как сказать «Это ручка»?',['This is a pen.','This are pen.','This pen is a.'],'This is a pen.','Правильный порядок: This + is + a + предмет.']]},
    {title:'Первый разговор: собери всё вместе',goal:'Поддержать короткий диалог при знакомстве.',theory:'Теперь соедини приветствие, имя, вопрос о самочувствии и прощание. Не старайся переводить каждое слово отдельно: запоминай готовые полезные фразы и используй их в разговоре.',vocab:[['How are you?','Как дела?'],['I am fine.','У меня всё хорошо.'],['And you?','А у тебя?'],['Very well.','Очень хорошо.'],['See you!','Увидимся!'],['Have a nice day!','Хорошего дня!']],examples:[['A: Hello! What is your name?','А: Привет! Как тебя зовут?'],['B: My name is Alex. And you?','Б: Меня зовут Алекс. А тебя?'],['A: I am Sam. Nice to meet you.','А: Я Сэм. Приятно познакомиться.'],['B: Nice to meet you too.','Б: Мне тоже приятно познакомиться.'],['A: How are you?','А: Как дела?'],['B: I am fine, thank you.','Б: Хорошо, спасибо.']],audio:'Hello. My name is Alex. Nice to meet you. How are you? I am fine, thank you.',questions:[
      ['Как ответить на How are you? «У меня всё хорошо»?',['I am fine.','I am name.','I have fine.'],'I am fine.','I am fine — у меня всё хорошо.'],
      ['Что означает And you?',['А ты?','До свидания','Как тебя зовут?'],'А ты?','And you? — А ты? / А вы?'],
      ['Как сказать «Увидимся!»?',['See you!','Thank you!','Excuse me!'],'See you!','See you! — Увидимся!'],
      ['Выбери правильную фразу.',['Nice to meet you too.','Nice meet you too.','I nice to meet.'],'Nice to meet you too.','После too говорим «мне тоже».'],
      ['Что сказать в ответ на Hello?',['Hi!','Goodbye!','Sorry!'],'Hi!','Hi — естественный ответ на приветствие.']]}
  ];
  const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(state));}catch(e){}window.dispatchEvent(new CustomEvent('family-english-progress'));};
  const done=i=>!!(state[i]&&state[i].done);
  function prerequisitesDone(){
    const a=readKey('familyCenterEnglishA0_v1'),r=readKey('familyCenterEnglishReading_v1');
    return Array.from({length:7},(_,i)=>a[i]&&a[i].done).every(Boolean)&&Array.from({length:12},(_,i)=>r[i]&&r[i].done).every(Boolean);
  }
  function readKey(key){try{return JSON.parse(localStorage.getItem(key)||'{}')||{};}catch(e){return {};}}
  function render(){
    const host=$('english-foundations-list');if(!host)return;
    const ready=prerequisitesDone();
    const complete=lessons.filter((_,i)=>done(i)).length;
    const notice=$('english-foundations-prerequisite');if(notice)notice.style.display=ready?'none':'block';
    $('english-foundations-progress').textContent='Пройдено: '+complete+' из '+lessons.length;
    $('english-foundations-bar').style.width=Math.round(complete/lessons.length*100)+'%';
    host.innerHTML='';
    lessons.forEach((lesson,i)=>{
      const unlocked=ready&&(i===0||lessons.slice(0,i).every((_,j)=>done(j)));
      const b=document.createElement('button');b.type='button';b.className=done(i)?'success':'secondary';b.disabled=!unlocked;
      b.style.cssText='display:flex;align-items:center;justify-content:space-between;gap:8px;height:auto;min-height:54px;padding:10px 12px;text-align:left;';
      const left=document.createElement('span'),right=document.createElement('span'),title=document.createElement('b'),sub=document.createElement('small');
      title.textContent=(done(i)?'✓ ':unlocked?'▶ ':'🔒 ')+(i+1)+'. '+lesson.title;
      sub.textContent=ready?lesson.goal:'Сначала заверши алфавит и этап «Звуки и чтение».';sub.style.cssText='display:block;font-size:11px;opacity:.72;font-weight:400;margin-top:3px;';
      left.append(title,sub);right.textContent=done(i)?'Пройден':'Начать →';b.append(left,right);b.addEventListener('click',()=>open(i));host.appendChild(b);
    });
  }
  function speak(text,rate=0.82){
    if(!('speechSynthesis' in window)){const node=$('english-foundations-audio-status');if(node)node.textContent='Озвучивание не поддерживается этим браузером.';return;}
    window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.lang='en-US';u.rate=rate;window.speechSynthesis.speak(u);
  }
  function open(i){
    active=i;const l=lessons[i],host=$('english-foundations-content'),stage=$('english-foundations-stage');
    stage.style.display='block';$('english-foundations-stage-title').textContent=(i+1)+'. '+l.title;host.innerHTML='';
    const goal=document.createElement('p');goal.textContent=l.goal;host.appendChild(goal);
    const theory=document.createElement('div');theory.style.cssText='padding:12px;border-radius:12px;background:var(--bg-secondary,var(--border));font-size:13px;line-height:1.55;';theory.textContent=l.theory;host.appendChild(theory);
    const heading=(text)=>{const h=document.createElement('h4');h.textContent=text;h.style.margin='14px 0 7px';host.appendChild(h);};
    heading('Слова и выражения');
    l.vocab.forEach(([en,ru])=>{const row=document.createElement('div');row.style.cssText='display:flex;justify-content:space-between;align-items:center;gap:10px;padding:7px 0;border-bottom:1px solid var(--border);';const a=document.createElement('b'),b=document.createElement('span');a.textContent=en;b.textContent=ru;b.style.cssText='font-size:12px;color:var(--muted);text-align:right;';row.append(a,b);host.appendChild(row);});
    heading('Примеры');
    l.examples.forEach(([en,ru])=>{const row=document.createElement('div');row.style.cssText='padding:7px 0;border-bottom:1px solid var(--border);';const a=document.createElement('b'),b=document.createElement('div');a.textContent=en;b.textContent=ru;b.style.cssText='font-size:12px;color:var(--muted);margin-top:3px;';row.append(a,b);host.appendChild(row);});
    const audio=document.createElement('button');audio.type='button';audio.className='secondary small';audio.textContent='🔊 Прослушать примеры';audio.addEventListener('click',()=>speak(l.audio));host.appendChild(audio);
    const audioStatus=document.createElement('span');audioStatus.id='english-foundations-audio-status';audioStatus.style.cssText='font-size:11px;color:var(--muted);margin-left:8px;';host.appendChild(audioStatus);
    const actions=$('english-foundations-actions');actions.innerHTML='';
    const start=document.createElement('button');start.type='button';start.className='primary';start.textContent='Перейти к проверке →';start.addEventListener('click',startQuiz);actions.appendChild(start);
    stage.scrollIntoView({behavior:'smooth',block:'start'});
  }
  function startQuiz(){questions=lessons[active].questions.slice().sort(()=>Math.random()-.5);index=0;score=0;wrong=[];showQuestion();}
  function showQuestion(){
    const host=$('english-foundations-content'),actions=$('english-foundations-actions');
    if(index>=questions.length){finish();return;}
    const [prompt,options,answer,explain]=questions[index];host.innerHTML='';
    const count=document.createElement('div');count.textContent='Вопрос '+(index+1)+' из '+questions.length;count.style.cssText='font-size:12px;color:var(--muted);';
    const q=document.createElement('h3');q.textContent=prompt;q.style.cssText='font-size:17px;line-height:1.4;margin:12px 0;';
    const box=document.createElement('div');box.style.cssText='display:grid;gap:8px;';
    host.append(count,q,box);actions.innerHTML='';
    options.slice().sort(()=>Math.random()-.5).forEach(option=>{const b=document.createElement('button');b.type='button';b.className='secondary';b.style.cssText='height:auto;min-height:44px;text-align:left;white-space:normal;';b.textContent=option;b.addEventListener('click',()=>{box.querySelectorAll('button').forEach(x=>x.disabled=true);const ok=option===answer;if(ok)score++;else wrong.push({prompt,answer,chosen:option,explain});b.className=ok?'success':'danger';const note=document.createElement('p');note.textContent=(ok?'Верно. ':'Правильный ответ: '+answer+'. ')+explain;note.style.cssText='font-size:13px;line-height:1.45;';host.appendChild(note);const next=document.createElement('button');next.type='button';next.className='primary';next.textContent=index===questions.length-1?'Завершить проверку':'Следующий вопрос';next.addEventListener('click',()=>{index++;showQuestion();});actions.appendChild(next);});box.appendChild(b);});
  }
  function finish(){
    const passed=score>=Math.ceil(questions.length*.8),record={done:passed||done(active),score,total:questions.length,wrong:wrong.slice(),attemptedAt:new Date().toISOString()};
    state[active]=record;save();window.FamilyEnglishStats?.record({type:'a0-foundations',title:lessons[active].title,score,total:questions.length,passed});
    const host=$('english-foundations-content'),actions=$('english-foundations-actions');host.innerHTML='';
    const h=document.createElement('h3');h.textContent=score+' из '+questions.length+' · '+Math.round(score/questions.length*100)+'%';host.appendChild(h);
    const p=document.createElement('p');p.textContent=passed?'Урок засчитан! Следующий урок открыт.':'Нужно не менее 80%. Посмотри объяснения и повтори урок.';host.appendChild(p);
    if(wrong.length){const title=document.createElement('h4');title.textContent='Что повторить';host.appendChild(title);wrong.forEach(x=>{const row=document.createElement('div');row.style.cssText='padding:8px 0;border-bottom:1px solid var(--border);font-size:12px;';row.textContent=x.prompt+' Правильный ответ: '+x.answer+'. '+x.explain;host.appendChild(row);});}
    actions.innerHTML='';const b=document.createElement('button');b.type='button';b.className=passed?'success':'secondary';b.textContent=passed?(active===lessons.length-1?'Завершить этап A0':'Следующий урок →'):'Повторить тест';
    b.addEventListener('click',()=>{if(passed){if(active<lessons.length-1)open(active+1);else{$('english-foundations-stage').style.display='none';render();}}else startQuiz();});actions.appendChild(b);render();
  }
  $('english-foundations-close')?.addEventListener('click',()=>{$('english-foundations-stage').style.display='none';});
  document.addEventListener('DOMContentLoaded',render);render();
  window.addEventListener('storage',()=>{state=read();render();});window.addEventListener('family-english-progress',()=>{state=read();render();});
  window.FamilyEnglishFoundations={completed:()=>lessons.filter((_,i)=>done(i)).length,total:lessons.length,allDone:()=>lessons.every((_,i)=>done(i)),refresh:render};
})();