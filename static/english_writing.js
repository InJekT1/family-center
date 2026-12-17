(() => {
  'use strict';
  const KEY='familyCenterEnglishWriting_v1';
  const $=id=>document.getElementById(id);
  const BANK={
    a0:[
      {id:'a0-01',ru:'Привет!',answers:['Hello','Hi'],hint:'Короткое приветствие: Hello или Hi.',why:'Оба варианта означают «Привет».',tags:['greetings']},
      {id:'a0-02',ru:'Доброе утро!',answers:['Good morning'],hint:'Morning — утро.',why:'Good morning — устойчивое утреннее приветствие.',tags:['greetings']},
      {id:'a0-03',ru:'Спасибо.',answers:['Thank you','Thanks'],hint:'Thank — благодарить.',why:'Thank you — нейтральное «спасибо», thanks — более короткое.',tags:['greetings']},
      {id:'a0-04',ru:'До свидания!',answers:['Goodbye','Bye'],hint:'Goodbye — полная форма прощания.',why:'Goodbye и Bye подходят для прощания.',tags:['greetings']},
      {id:'a0-05',ru:'Меня зовут Анна.',answers:['My name is Anna','I am Anna','I’m Anna','Im Anna'],hint:'Начни с My name is… или I am…',why:'My name is Anna и I am Anna — два правильных способа представиться.',tags:['introductions']},
      {id:'a0-06',ru:'Как тебя зовут?',answers:['What is your name','What’s your name','Whats your name'],hint:'Вопрос начинается с What is…',why:'What is your name? — стандартный вопрос об имени.',tags:['introductions']},
      {id:'a0-07',ru:'Я дома.',answers:['I am at home','I’m at home','Im at home'],hint:'I + am + at home.',why:'С I используется am. At home означает «дома».',tags:['to-be']},
      {id:'a0-08',ru:'Это моя семья.',answers:['This is my family'],hint:'This is… — «Это…».',why:'This is my family — правильная конструкция для представления семьи.',tags:['to-be']},
      {id:'a0-09',ru:'У меня есть книга.',answers:['I have a book'],hint:'I have + a + предмет.',why:'С I используется have. Перед одним исчисляемым предметом нужен артикль a.',tags:['have']},
      {id:'a0-10',ru:'Я люблю кофе.',answers:['I like coffee'],hint:'I like… — «Мне нравится… / Я люблю…».',why:'После I используется начальная форма like.',tags:['present-simple']},
      {id:'a0-11',ru:'Это моя мама.',answers:['This is my mother','This is my mom','This is my mum'],hint:'This is my…',why:'Mother, mom и mum — варианты слова «мама».',tags:['family']},
      {id:'a0-12',ru:'Пожалуйста, помоги мне.',answers:['Please help me','Help me please'],hint:'Please можно поставить в начале или конце просьбы.',why:'В короткой просьбе используем help без to.',tags:['requests']},
      {id:'a0-13',ru:'Я говорю по-английски.',answers:['I speak English'],hint:'I + speak + язык. Названия языков пишутся с большой буквы.',why:'С I используется speak, а English пишется с заглавной буквы.',tags:['present-simple']},
      {id:'a0-14',ru:'Где мой телефон?',answers:['Where is my phone'],hint:'Where + is + предмет?',why:'В вопросе с to be ставим is перед подлежащим.',tags:['questions']},
      {id:'a0-15',ru:'Я не знаю.',answers:['I do not know','I don’t know','I dont know'],hint:'I do not… или сокращённо I don’t…',why:'Отрицание с I в Present Simple строится с do not + глагол.',tags:['negatives']},
      {id:'a0-16',ru:'Увидимся завтра!',answers:['See you tomorrow'],hint:'See you… — «Увидимся…».',why:'Tomorrow означает «завтра».',tags:['greetings']}
    ],
    a1:[
      {id:'a1-01',ru:'Она живёт в Лондоне.',answers:['She lives in London'],hint:'She + глагол с окончанием -s.',why:'В Present Simple после he/she/it к глаголу обычно добавляется -s.',tags:['present-simple']},
      {id:'a1-02',ru:'Мы не работаем по воскресеньям.',answers:['We do not work on Sundays','We don’t work on Sundays','We dont work on Sundays'],hint:'We + do not + начальная форма глагола.',why:'С we используем do not, а не does not. Для регулярных дней часто используется on.',tags:['negatives']},
      {id:'a1-03',ru:'Ты говоришь по-английски?',answers:['Do you speak English'],hint:'Do + you + начальная форма глагола?',why:'Вопрос Present Simple с you начинается с Do.',tags:['questions']},
      {id:'a1-04',ru:'У него есть две сестры.',answers:['He has two sisters'],hint:'Для he используется has.',why:'Have меняется на has с he/she/it.',tags:['have']},
      {id:'a1-05',ru:'Я обычно встаю в семь.',answers:['I usually get up at seven','I usually get up at 7'],hint:'Usually ставим перед смысловым глаголом. Время: at seven.',why:'Наречие частоты обычно стоит перед смысловым глаголом.',tags:['adverbs']},
      {id:'a1-06',ru:'Сейчас она читает книгу.',answers:['She is reading a book now'],hint:'Сейчас: am/is/are + глагол-ing.',why:'Present Continuous описывает действие, происходящее сейчас.',tags:['continuous']},
      {id:'a1-07',ru:'Вчера мы смотрели фильм.',answers:['We watched a film yesterday','We watched a movie yesterday'],hint:'Вчера — yesterday. Правильный глагол watch получает -ed.',why:'Past Simple правильного глагола: watch → watched. Film и movie оба означают «фильм».',tags:['past']},
      {id:'a1-08',ru:'В холодильнике немного молока.',answers:['There is some milk in the fridge','There is some milk in the refrigerator'],hint:'Milk — неисчисляемое, поэтому there is.',why:'Для неисчисляемого milk используем there is. Some подходит для утвердительного предложения.',tags:['there-is']},
      {id:'a1-09',ru:'На столе три яблока.',answers:['There are three apples on the table'],hint:'Три предмета — множественное число: there are.',why:'С множественным числом используется there are.',tags:['there-are']},
      {id:'a1-10',ru:'Я могу плавать.',answers:['I can swim'],hint:'Can + глагол без to.',why:'После can используется начальная форма глагола: swim.',tags:['modal']},
      {id:'a1-11',ru:'Мне нужно купить хлеб.',answers:['I need to buy bread'],hint:'Need + to + глагол.',why:'После need в значении «нужно» используется to + начальная форма.',tags:['infinitive']},
      {id:'a1-12',ru:'Этот дом больше, чем тот.',answers:['This house is bigger than that one'],hint:'Big → bigger. Сравнение: -er than.',why:'Короткое прилагательное big в сравнительной степени — bigger.',tags:['comparison']},
      {id:'a1-13',ru:'Где находится ближайшая остановка?',answers:['Where is the nearest bus stop','Where is the closest bus stop'],hint:'Where is…? Nearest/closest — ближайший.',why:'Оба варианта nearest и closest подходят в этом контексте.',tags:['questions']},
      {id:'a1-14',ru:'Я был занят вчера.',answers:['I was busy yesterday'],hint:'Прошедшая форма to be для I — was.',why:'В прошедшем времени I am превращается в I was.',tags:['past-to-be']},
      {id:'a1-15',ru:'Она сейчас не работает.',answers:['She is not working now','She isn’t working now','She isnt working now'],hint:'Отрицание Present Continuous: is not + глагол-ing.',why:'Для she используется is; отрицание ставится после него.',tags:['continuous']},
      {id:'a1-16',ru:'Сколько это стоит?',answers:['How much does it cost'],hint:'How much + does + it + начальная форма?',why:'В вопросе Present Simple с it используем does, а глагол cost остаётся без -s.',tags:['questions']}
    ]
  };
  const BUILD_BANK={
    a0:[
      {id:'build-a0-01',ru:'Собери: «Я дома».',answers:['I am at home'],words:['home','I','at','am'],hint:'Начни с I, затем форма to be am.',why:'Порядок: I + am + at home.',tags:['word-order']},
      {id:'build-a0-02',ru:'Собери: «Это моя книга».',answers:['This is my book'],words:['book','This','my','is'],hint:'This is… — «Это…».',why:'После This ставим is, затем my book.',tags:['word-order']},
      {id:'build-a0-03',ru:'Собери: «У меня есть кошка».',answers:['I have a cat'],words:['cat','a','have','I'],hint:'I have… — «У меня есть…».',why:'Перед одним исчисляемым предметом нужен артикль a.',tags:['articles']},
      {id:'build-a0-04',ru:'Собери: «Она любит музыку».',answers:['She likes music'],words:['music','likes','She'],hint:'После she к глаголу в Present Simple добавляем -s.',why:'She + likes + music.',tags:['present-simple']},
      {id:'build-a0-05',ru:'Собери вопрос: «Где мой телефон?»',answers:['Where is my phone'],words:['my','Where','phone','is'],hint:'В вопросе Where is…? глагол is стоит перед предметом.',why:'Where + is + my phone?',tags:['questions']},
      {id:'build-a0-06',ru:'Собери: «Я не знаю».',answers:['I do not know','I don’t know'],words:['know','I','not','do'],hint:'Отрицание: I + do not + глагол.',why:'I do not know. Сокращённая форма: I don’t know.',tags:['negatives']},
      {id:'build-a0-07',ru:'Собери просьбу: «Пожалуйста, помоги мне».',answers:['Please help me'],words:['me','Please','help'],hint:'Please можно поставить перед просьбой.',why:'Please + help + me.',tags:['requests']},
      {id:'build-a0-08',ru:'Собери: «Мы друзья».',answers:['We are friends'],words:['friends','are','We'],hint:'С we используется are.',why:'We + are + friends.',tags:['to-be']}
    ],
    a1:[
      {id:'build-a1-01',ru:'Собери: «Он работает каждый день».',answers:['He works every day'],words:['every','works','He','day'],hint:'После he в Present Simple добавляем -s.',why:'He + works + every day.',tags:['present-simple']},
      {id:'build-a1-02',ru:'Собери вопрос: «Ты любишь чай?»',answers:['Do you like tea'],words:['tea','Do','like','you'],hint:'Вопрос с you начинается с Do.',why:'Do + you + like + tea?',tags:['questions']},
      {id:'build-a1-03',ru:'Собери: «Она сейчас готовит ужин».',answers:['She is cooking dinner now'],words:['now','cooking','She','dinner','is'],hint:'Present Continuous: is + глагол-ing.',why:'She + is + cooking + dinner + now.',tags:['continuous']},
      {id:'build-a1-04',ru:'Собери: «Мы не смотрели телевизор».',answers:['We did not watch TV','We didn’t watch TV'],words:['watch','TV','We','not','did'],hint:'В Past Simple отрицание: did not + начальная форма.',why:'После did not глагол остаётся watch, не watched.',tags:['past']},
      {id:'build-a1-05',ru:'Собери: «У неё две сестры».',answers:['She has two sisters'],words:['two','sisters','has','She'],hint:'Для she используется has.',why:'She + has + two sisters.',tags:['have']},
      {id:'build-a1-06',ru:'Собери: «На столе три яблока».',answers:['There are three apples on the table'],words:['apples','There','on','three','are','the','table'],hint:'Для нескольких предметов используем There are.',why:'There are + three apples + on the table.',tags:['there-are']},
      {id:'build-a1-07',ru:'Собери: «Я могу говорить по-английски».',answers:['I can speak English'],words:['English','can','I','speak'],hint:'После can используем глагол без to.',why:'I + can + speak + English.',tags:['modal']},
      {id:'build-a1-08',ru:'Собери вопрос: «Сколько это стоит?»',answers:['How much does it cost'],words:['cost','How','it','much','does'],hint:'После does основной глагол без окончания -s.',why:'How much + does + it + cost?',tags:['questions']}
    ]
  };
  const FIX_BANK={
    a0:[
      {id:'fix-a0-01',ru:'Исправь ошибку: «I is happy.»',answers:['I am happy'],hint:'С I используется am.',why:'Правильно: I am happy.',tags:['to-be']},
      {id:'fix-a0-02',ru:'Исправь ошибку: «She are my sister.»',answers:['She is my sister'],hint:'С she используется is.',why:'Правильно: She is my sister.',tags:['to-be']},
      {id:'fix-a0-03',ru:'Исправь ошибку: «I has a dog.»',answers:['I have a dog'],hint:'С I используется have.',why:'Правильно: I have a dog.',tags:['have']},
      {id:'fix-a0-04',ru:'Исправь ошибку: «This are my book.»',answers:['This is my book'],hint:'This — единственное число, используем is.',why:'Правильно: This is my book.',tags:['to-be']},
      {id:'fix-a0-05',ru:'Исправь ошибку: «Where my phone is?»',answers:['Where is my phone'],hint:'В вопросе is ставится перед подлежащим.',why:'Правильно: Where is my phone?',tags:['questions']},
      {id:'fix-a0-06',ru:'Исправь ошибку: «I not know.»',answers:['I do not know','I don’t know'],hint:'Для отрицания с I добавь do not.',why:'Правильно: I do not know.',tags:['negatives']},
      {id:'fix-a0-07',ru:'Исправь ошибку: «He like coffee.»',answers:['He likes coffee'],hint:'После he в Present Simple добавь -s.',why:'Правильно: He likes coffee.',tags:['present-simple']},
      {id:'fix-a0-08',ru:'Исправь ошибку: «I have book.»',answers:['I have a book'],hint:'Перед одним исчисляемым предметом нужен a.',why:'Правильно: I have a book.',tags:['articles']}
    ],
    a1:[
      {id:'fix-a1-01',ru:'Исправь ошибку: «She go to work every day.»',answers:['She goes to work every day'],hint:'После she глагол go меняется на goes.',why:'Правильно: She goes to work every day.',tags:['present-simple']},
      {id:'fix-a1-02',ru:'Исправь ошибку: «Do he speak English?»',answers:['Does he speak English'],hint:'С he в вопросе используется does.',why:'Правильно: Does he speak English?',tags:['questions']},
      {id:'fix-a1-03',ru:'Исправь ошибку: «They doesn’t like milk.»',answers:['They do not like milk','They don’t like milk'],hint:'С they используем do not / don’t.',why:'Правильно: They do not like milk.',tags:['negatives']},
      {id:'fix-a1-04',ru:'Исправь ошибку: «I am work now.»',answers:['I am working now'],hint:'Present Continuous: am + глагол-ing.',why:'Правильно: I am working now.',tags:['continuous']},
      {id:'fix-a1-05',ru:'Исправь ошибку: «We goed home yesterday.»',answers:['We went home yesterday'],hint:'Go — неправильный глагол: go → went.',why:'Правильно: We went home yesterday.',tags:['past']},
      {id:'fix-a1-06',ru:'Исправь ошибку: «There is three chairs.»',answers:['There are three chairs'],hint:'С несколькими предметами используем are.',why:'Правильно: There are three chairs.',tags:['there-are']},
      {id:'fix-a1-07',ru:'Исправь ошибку: «She can to swim.»',answers:['She can swim'],hint:'После can не ставим to.',why:'Правильно: She can swim.',tags:['modal']},
      {id:'fix-a1-08',ru:'Исправь ошибку: «This is more bigger.»',answers:['This is bigger'],hint:'Не используем more вместе с окончанием -er.',why:'Правильно: This is bigger.',tags:['comparison']}
    ]
  };
  const MICROTEXTS={
    a0:[
      {id:'micro-a0-intro',title:'Расскажи о себе',prompt:'Напиши 3 коротких предложения: как тебя зовут, откуда ты и что тебе нравится.',goal:'3 предложения · имя, город и одно предпочтение',phrases:['My name is… — Меня зовут…','I am from… — Я из…','I like… — Мне нравится…'],model:'Hello! My name is Alex. I am from Rome. I like music.',focus:'Потренируй My name is…, I am from… и I like…'},
      {id:'micro-a0-family',title:'Моя семья',prompt:'Напиши 3–4 предложения о семье: кто есть в семье, как зовут одного человека и что вы любите делать.',goal:'3–4 предложения · минимум 2 родственника и одно общее занятие',phrases:['This is my family. — Это моя семья.','I have a… — У меня есть…','We like… — Нам нравится…'],model:'This is my family. I have a wife and two children. We like music.',focus:'Используй I have для перечисления и We like для общего занятия.'},
      {id:'micro-a0-day',title:'Мой обычный день',prompt:'Напиши 3 коротких предложения о своём дне: когда встаёшь, что делаешь утром и что любишь вечером.',goal:'3 предложения · morning, day и evening',phrases:['I get up at… — Я встаю в…','In the morning… — Утром…','In the evening… — Вечером…'],model:'I get up at seven. In the morning, I have breakfast. In the evening, I read.',focus:'Опиши привычные действия в Present Simple.'}
    ],
    a1:[
      {id:'micro-a1-weekday',title:'Мой рабочий день',prompt:'Опиши обычный будний день в 4–5 предложениях: начало дня, работа или учёба, перерыв и вечер.',goal:'4–5 предложений · последовательность дня и минимум 3 действия',phrases:['First,… — Сначала…','Then,… — Затем…','After work,… — После работы…','Usually… — Обычно…'],model:'I usually get up at seven. First, I have breakfast. Then I go to work. I have lunch at one. After work, I spend time with my family.',focus:'Используй Present Simple для регулярных действий и слова-связки.'},
      {id:'micro-a1-home',title:'Мой дом',prompt:'Опиши дом или квартиру в 4–5 предложениях: где находится, сколько комнат, какая любимая комната и почему.',goal:'4–5 предложений · место, комнаты и описание',phrases:['I live in… — Я живу в…','There is… — Есть (один предмет)…','There are… — Есть (несколько предметов)…','My favourite room is… — Моя любимая комната…'],model:'I live in a flat near the city centre. There are three rooms. There is a small kitchen. My favourite room is the living room because it is bright.',focus:'Различай There is для одного предмета и There are для нескольких.'},
      {id:'micro-a1-yesterday',title:'Что я делал вчера',prompt:'Расскажи в 4–5 предложениях о вчерашнем дне: куда ходил, что делал и что понравилось.',goal:'4–5 предложений · минимум 3 действия в прошлом',phrases:['Yesterday,… — Вчера…','I went to… — Я ходил/ездил в…','I had… — У меня было… / Я ел…','It was… — Это было…'],model:'Yesterday, I went to the park. I met a friend. We had coffee and talked. The weather was nice. I enjoyed the day.',focus:'Используй Past Simple. Обрати внимание на неправильные формы went, had и was.'},
      {id:'micro-a1-weekend',title:'Мои выходные',prompt:'Опиши выходной в 5 предложениях: что сделал сначала, что было потом, с кем провёл время и что понравилось.',goal:'5 предложений · используй First, then и after that',phrases:['First,… — Сначала…','Then,… — Затем…','After that,… — После этого…','I enjoyed it because… — Мне это понравилось, потому что…'],model:'First, I had breakfast with my family. Then we went to the park. After that, we had lunch at home. The day was simple but nice. I enjoyed it because we were together.',focus:'Свяжи события по порядку словами First, then и after that. Используй because, чтобы объяснить причину.'},
      {id:'micro-a1-place',title:'Моё любимое место',prompt:'Расскажи в 4–5 предложениях о любимом месте: где оно, что там можно делать и почему оно тебе нравится.',goal:'4–5 предложений · минимум одна причина с because',phrases:['My favourite place is… — Моё любимое место…','You can… — Ты можешь…','I like it because… — Мне оно нравится, потому что…','It is quiet but… — Там тихо, но…'],model:'My favourite place is a small park near my home. You can walk and relax there. It is quiet but sometimes busy. I like it because there are many trees.',focus:'Объясни причину через because и покажи контраст через but.'},
      {id:'micro-a1-busyday',title:'Насыщенный день',prompt:'Опиши день, когда у тебя было много дел: перечисли занятия, добавь контраст и объясни, почему день был хорошим или трудным.',goal:'5 предложений · используй and, but и because',phrases:['I had a busy day. — У меня был насыщенный день.','I had to… — Мне пришлось…','but… — но…','because… — потому что…'],model:'I had a busy day yesterday. I went to work and did many tasks. I was tired but happy. I met my friend after work. I liked the day because I finished everything.',focus:'Соединяй похожие идеи через and, контраст через but, причину через because.'}
    ]
  };
  let level='a0',mode='translate',queue=[],index=0,score=0,wrong=[],answered=false,reviewMode=false,selectedWords=[];
  let state={};try{state=JSON.parse(localStorage.getItem(KEY)||'{}')||{};}catch(e){state={};}
  const shuffle=items=>{const out=items.slice();for(let i=out.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[out[i],out[j]]=[out[j],out[i]];}return out;};
  function normalize(value){return String(value||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[’‘]/g,"'").replace(/[^a-z0-9']/g,' ').replace(/\s+/g,' ').trim().replace(/\s*'\s*/g,"'");}
  function editDistance(a,b){const row=Array.from({length:b.length+1},(_,i)=>i);for(let i=1;i<=a.length;i++){let prev=row[0];row[0]=i;for(let j=1;j<=b.length;j++){const old=row[j];row[j]=Math.min(row[j]+1,row[j-1]+1,prev+(a[i-1]===b[j-1]?0:1));prev=old;}}return row[b.length];}
  function accepted(item,value){const answer=normalize(value);return item.answers.some(x=>normalize(x)===answer);}
  function bestMatch(item,value){const answer=normalize(value);return item.answers.map(x=>({value:x,distance:editDistance(answer,normalize(x))})).sort((a,b)=>a.distance-b.distance)[0];}
  function save(){try{localStorage.setItem(KEY,JSON.stringify(state));}catch(e){}}
  const bankFor=()=>mode==='build'?BUILD_BANK[level]:mode==='fix'?FIX_BANK[level]:BANK[level];
  const modeState=()=>{const root=state[level]||{};return mode==='translate'?root:(root.modes?.[mode]||{});};
  function storeModeState(data){if(!state[level])state[level]={};if(mode==='translate')Object.assign(state[level],data);else{state[level].modes=state[level].modes||{};state[level].modes[mode]=data;}save();}
  const modeTitle=()=>mode==='build'?'Сборка предложений':mode==='fix'?'Исправление ошибок':'Перевод фраз';
  function updateLevel(){const a=$('english-writing-level-a0'),b=$('english-writing-level-a1');if(!a||!b)return;a.setAttribute('aria-pressed',String(level==='a0'));b.setAttribute('aria-pressed',String(level==='a1'));a.className=level==='a0'?'primary small':'secondary small';b.className=level==='a1'?'primary small':'secondary small';const data=modeState();$('english-writing-record').textContent=modeTitle()+' · Лучший результат: '+(data.best??'—')+'% · Попыток: '+(data.attempts||0)+' · Ошибок: '+(Array.isArray(data.mistakes)?data.mistakes.length:0);}
  function setFeedback(message,kind){const el=$('english-writing-feedback');el.textContent=message;el.style.color=kind==='good'?'#15803d':kind==='bad'?'#b91c1c':'var(--muted)';}
  function start(review){reviewMode=!!review;const saved=modeState();const bank=bankFor();let source=review?(saved.mistakes||[]).map(id=>bank.find(x=>x.id===id)).filter(Boolean):shuffle(bank).slice(0,8);if(!source.length){setFeedback('Пока нет ошибок для повторения. Сначала выполни обычное занятие.');return;}queue=source;index=0;score=0;wrong=[];$('english-writing-summary').hidden=true;$('english-writing-stage').hidden=false;$('english-writing-start').hidden=true;$('english-writing-review').hidden=true;renderQuestion();}
  function renderQuestion(){const item=queue[index];answered=false;selectedWords=[];$('english-writing-counter').textContent=(reviewMode?'Повторение · ':'')+'Задание '+(index+1)+' из '+queue.length;$('english-writing-progress').style.width=Math.round(index/queue.length*100)+'%';$('english-writing-prompt').textContent=item.ru;$('english-writing-hint').textContent='';$('english-writing-answer').value='';$('english-writing-answer').placeholder=mode==='build'?'Нажимай на слова ниже, чтобы собрать фразу…':'Напиши предложение…';$('english-writing-answer').readOnly=mode==='build';const wordArea=$('english-writing-word-bank');if(wordArea){wordArea.hidden=mode!=='build';wordArea.innerHTML='';if(mode==='build'){shuffle(item.words).forEach((word,n)=>{const chip=document.createElement('button');chip.type='button';chip.className='secondary small';chip.textContent=word;chip.dataset.wordTile='true';chip.addEventListener('click',()=>{if(answered)return;selectedWords.push(word);$('english-writing-answer').value=selectedWords.join(' ');chip.disabled=true;});wordArea.appendChild(chip);});const reset=document.createElement('button');reset.type='button';reset.className='secondary small';reset.textContent='Очистить';reset.addEventListener('click',()=>{if(answered)return;selectedWords=[];$('english-writing-answer').value='';wordArea.querySelectorAll('[data-word-tile]').forEach(button=>button.disabled=false);});wordArea.appendChild(reset);}}$('english-writing-answer').disabled=false;$('english-writing-answer').focus({preventScroll:true});$('english-writing-feedback').textContent='';$('english-writing-submit').hidden=false;$('english-writing-next').hidden=true;$('english-writing-hint-button').hidden=false;$('english-writing-show').hidden=false;}
  function submit(){if(answered)return;const item=queue[index],value=$('english-writing-answer').value;if(!value.trim()){setFeedback('Напиши свой вариант, даже если не уверен.');$('english-writing-answer').focus();return;}answered=true;const ok=accepted(item,value);if(ok)score++;else wrong.push(item.id);$('english-writing-answer').disabled=true;$('english-writing-submit').hidden=true;$('english-writing-hint-button').hidden=true;$('english-writing-show').hidden=true;$('english-writing-hint').textContent=item.why;const match=bestMatch(item,value);if(ok){setFeedback('✓ Верно! '+item.answers[0], 'good');}else{const close=match.distance<=2?' Ты был близко.':'';setFeedback('Правильный вариант: '+item.answers[0]+'.'+close,'bad');}$('english-writing-next').hidden=false;$('english-writing-next').textContent=index===queue.length-1?'Завершить занятие':'Следующее задание →';}
  function reveal(){if(answered)return;const item=queue[index];wrong.push(item.id);answered=true;$('english-writing-answer').disabled=true;$('english-writing-submit').hidden=true;$('english-writing-hint-button').hidden=true;$('english-writing-show').hidden=true;$('english-writing-hint').textContent=item.why;setFeedback('Ответ: '+item.answers[0]+'. В этом задании балл не начисляется.','bad');$('english-writing-next').hidden=false;$('english-writing-next').textContent=index===queue.length-1?'Завершить занятие':'Следующее задание →';}
  function next(){if(!answered)return;if(index<queue.length-1){index++;renderQuestion();}else finish();}
  function finish(){const total=queue.length,pct=Math.round(score/total*100),previous=modeState(),bank=bankFor(),mistakes=Array.from(new Set([...(previous.mistakes||[]),...wrong])).filter(id=>bank.some(x=>x.id===id));const cleared=queue.filter(x=>!wrong.includes(x.id)).map(x=>x.id);const remaining=mistakes.filter(id=>!cleared.includes(id));storeModeState({best:Math.max(Number(previous.best)||0,pct),last:pct,attempts:(previous.attempts||0)+1,mistakes:remaining,lastAt:new Date().toISOString()});window.dispatchEvent(new CustomEvent('family-english-progress'));window.FamilyEnglishStats?.record({type:'writing-'+mode,title:modeTitle()+' '+level.toUpperCase(),score,total,passed:pct>=80});$('english-writing-stage').hidden=true;$('english-writing-summary').hidden=false;$('english-writing-summary-score').textContent=score+' из '+total+' · '+pct+'%';$('english-writing-summary-note').textContent=pct>=80?'Отлично! Ты справился с этим занятием.':'Повтори объяснения и вернись к сложным фразам. Цель для зачёта — 80%.';$('english-writing-start').hidden=false;$('english-writing-review').hidden=remaining.length===0;$('english-writing-review').textContent='Повторить ошибки ('+remaining.length+')';$('english-writing-summary-errors').textContent=remaining.length?'В очереди на повторение: '+remaining.length+' заданий.':'Ошибок в очереди нет — отлично!';updateLevel();}
  function chooseLevel(next){if(!BANK[next])return;level=next;$('english-writing-stage').hidden=true;$('english-writing-summary').hidden=true;$('english-writing-start').hidden=false;$('english-writing-review').hidden=true;updateLevel();}
  $('english-writing-mode-translate')?.addEventListener('click',()=>chooseMode('translate'));
  $('english-writing-mode-build')?.addEventListener('click',()=>chooseMode('build'));
  $('english-writing-mode-fix')?.addEventListener('click',()=>chooseMode('fix'));
  function chooseMode(next){if(!['translate','build','fix'].includes(next))return;mode=next;$('english-writing-stage').hidden=true;$('english-writing-summary').hidden=true;$('english-writing-start').hidden=false;$('english-writing-review').hidden=true;['translate','build','fix'].forEach(x=>{const b=$('english-writing-mode-'+x);if(b){b.setAttribute('aria-pressed',String(x===mode));b.className=x===mode?'primary small':'secondary small';}});updateLevel();}
  $('english-writing-level-a0')?.addEventListener('click',()=>chooseLevel('a0'));
  $('english-writing-level-a1')?.addEventListener('click',()=>chooseLevel('a1'));
  $('english-writing-start')?.addEventListener('click',()=>start(false));
  $('english-writing-review')?.addEventListener('click',()=>start(true));
  $('english-writing-submit')?.addEventListener('click',submit);
  $('english-writing-answer')?.addEventListener('keydown',event=>{if(event.key==='Enter'){event.preventDefault();submit();}});
  $('english-writing-next')?.addEventListener('click',next);
  $('english-writing-hint-button')?.addEventListener('click',()=>{$('english-writing-hint').textContent=queue[index]?.hint||'';});
  $('english-writing-show')?.addEventListener('click',reveal);
  document.addEventListener('DOMContentLoaded',updateLevel);updateLevel();

  const CONNECTORS={
    a0:[
      {id:'and-01',before:'I have a sister',after:'a brother.',answer:'and',choices:['and','but','because'],why:'And соединяет две похожие идеи: «и».',ru:'У меня есть сестра и брат.'},
      {id:'and-02',before:'I like tea',after:'coffee.',answer:'and',choices:['and','but','then'],why:'And добавляет ещё один предмет или факт.',ru:'Мне нравится чай и кофе.'},
      {id:'and-03',before:'Tom is my friend',after:'he is kind.',answer:'and',choices:['and','because','after that'],why:'And соединяет два сообщения о Томе.',ru:'Том мой друг, и он добрый.'},
      {id:'but-01',before:'I like this house',after:'it is very small.',answer:'but',choices:['but','and','because'],why:'But показывает контраст: «но».',ru:'Мне нравится этот дом, но он очень маленький.'},
      {id:'but-02',before:'She is tired',after:'she is happy.',answer:'but',choices:['and','but','then'],why:'But соединяет противоположные по смыслу идеи.',ru:'Она устала, но счастлива.'},
      {id:'and-04',before:'We have a dog',after:'a cat.',answer:'and',choices:['because','and','but'],why:'And добавляет второго питомца.',ru:'У нас есть собака и кошка.'}
    ],
    a1:[
      {id:'because-01',before:'I stayed at home',after:'it was raining.',answer:'because',choices:['because','but','then'],why:'Because вводит причину: «потому что».',ru:'Я остался дома, потому что шёл дождь.'},
      {id:'because-02',before:'She is learning English',after:'she wants to travel.',answer:'because',choices:['and','because','after that'],why:'После because объясняется причина действия.',ru:'Она учит английский, потому что хочет путешествовать.'},
      {id:'because-03',before:'We took a taxi',after:'the bus was late.',answer:'because',choices:['but','because','then'],why:'Because связывает действие и его причину.',ru:'Мы взяли такси, потому что автобус опоздал.'},
      {id:'then-01',before:'First, I had breakfast.',after:'I went to work.',answer:'Then',choices:['Then','Because','But'],why:'Then показывает следующее действие: «затем».',ru:'Сначала я позавтракал. Затем пошёл на работу.'},
      {id:'then-02',before:'I finished my homework.',after:'I watched a film.',answer:'Then',choices:['But','Then','Because'],why:'Then помогает расположить события по порядку.',ru:'Я закончил домашнюю работу. Затем посмотрел фильм.'},
      {id:'after-01',before:'We had dinner.',after:'we went for a walk.',answer:'After that,',choices:['After that,','Because','But'],why:'After that означает «после этого» и начинает следующее предложение.',ru:'Мы поужинали. После этого пошли гулять.'}
    ]
  };
  const MICRO_KEY='familyCenterEnglishMicrotexts_v1';
  const readMicro=()=>{try{return JSON.parse(localStorage.getItem(MICRO_KEY)||'{}')||{};}catch(e){return {};}};
  const writeMicro=data=>{try{localStorage.setItem(MICRO_KEY,JSON.stringify(data));}catch(e){}};
  let microLevel='a0',microTask=MICROTEXTS.a0[0];
  function renderMicro(){
    const select=$('english-micro-topic');if(!select)return;
    const bank=MICROTEXTS[microLevel];select.innerHTML='';
    bank.forEach(task=>{const option=document.createElement('option');option.value=task.id;option.textContent=task.title;select.appendChild(option);});
    const saved=readMicro(),levelData=saved[microLevel]||{},completed=Array.isArray(levelData.completed)?levelData.completed:[];
    $('english-micro-record').textContent='Выполнено тем: '+completed.length+' из '+bank.length+' · '+(microLevel.toUpperCase());
    select.value=microTask&&bank.some(x=>x.id===microTask.id)?microTask.id:bank[0].id;
    loadMicroTask(select.value);
    ['a0','a1'].forEach(l=>{const b=$('english-micro-level-'+l);if(b){b.className=l===microLevel?'primary small':'secondary small';b.setAttribute('aria-pressed',String(l===microLevel));}});
  }
  function loadMicroTask(id){
    const bank=MICROTEXTS[microLevel];microTask=bank.find(x=>x.id===id)||bank[0];
    const saved=readMicro(),levelData=saved[microLevel]||{},drafts=levelData.drafts||{};
    $('english-micro-prompt').textContent=microTask.prompt;
    $('english-micro-goal').textContent=microTask.goal;
    $('english-micro-focus').textContent=microTask.focus;
    const phrases=$('english-micro-phrases');phrases.innerHTML='';
    microTask.phrases.forEach(line=>{const li=document.createElement('li');li.textContent=line;phrases.appendChild(li);});
    $('english-micro-answer').value=drafts[microTask.id]||'';
    $('english-micro-count').textContent=$('english-micro-answer').value.trim()?$('english-micro-answer').value.trim().split(/\s+/).length+' слов':'0 слов';
    $('english-micro-example').hidden=true;$('english-micro-example').textContent=microTask.model;$('english-micro-example-button').disabled=!($('english-micro-answer').value.trim());$('english-micro-example-button').textContent='Показать пример текста';
    const completed=(levelData.completed||[]).includes(microTask.id);
    $('english-micro-status').textContent=completed?'Тема уже отмечена как выполненная. Можешь улучшить текст и сохранить снова.':'Черновик сохраняется на этом устройстве.';
    ['english-micro-check-1','english-micro-check-2','english-micro-check-3','english-micro-check-4'].forEach(id=>{const el=$(id);if(el)el.checked=false;});
  }
  function saveMicroDraft(){
    const data=readMicro();data[microLevel]=data[microLevel]||{drafts:{},completed:[]};
    data[microLevel].drafts=data[microLevel].drafts||{};
    data[microLevel].drafts[microTask.id]=$('english-micro-answer').value;
    writeMicro(data);
  }
  function completeMicro(){
    const textValue=$('english-micro-answer').value.trim();
    if(!textValue){$('english-micro-status').textContent='Сначала напиши свой текст.';$('english-micro-answer').focus();return;}
    const checks=['english-micro-check-1','english-micro-check-2','english-micro-check-3','english-micro-check-4'];
    if(!checks.every(id=>$(id)?.checked)){$('english-micro-status').textContent='Отметь все четыре пункта самопроверки. Они помогут проверить текст, но не являются автоматической оценкой грамматики.';return;}
    saveMicroDraft();const data=readMicro();data[microLevel]=data[microLevel]||{drafts:{},completed:[]};
    data[microLevel].completed=Array.from(new Set([...(data[microLevel].completed||[]),microTask.id]));
    data[microLevel].lastAt=new Date().toISOString();writeMicro(data);
    $('english-micro-status').textContent='Тема отмечена как выполненная. Отличная работа!';
    $('english-micro-record').textContent='Выполнено тем: '+data[microLevel].completed.length+' из '+MICROTEXTS[microLevel].length+' · '+microLevel.toUpperCase();
    window.FamilyEnglishStats?.record({type:'writing-text',title:'Мини-текст: '+microTask.title+' '+microLevel.toUpperCase(),score:1,total:1,passed:true});
    window.dispatchEvent(new CustomEvent('family-english-progress'));
  }
  $('english-micro-level-a0')?.addEventListener('click',()=>{saveMicroDraft();microLevel='a0';microTask=MICROTEXTS.a0[0];renderMicro();});
  $('english-micro-level-a1')?.addEventListener('click',()=>{saveMicroDraft();microLevel='a1';microTask=MICROTEXTS.a1[0];renderMicro();});
  $('english-micro-topic')?.addEventListener('change',event=>loadMicroTask(event.target.value));
  $('english-micro-answer')?.addEventListener('input',()=>{saveMicroDraft();const value=$('english-micro-answer').value.trim();$('english-micro-count').textContent=(value?value.split(/\s+/).length:0)+' слов';$('english-micro-example-button').disabled=!value;});
  $('english-micro-example-button')?.addEventListener('click',()=>{const example=$('english-micro-example');example.hidden=!example.hidden;$('english-micro-example-button').textContent=example.hidden?'Показать пример текста':'Скрыть пример';});
  $('english-micro-complete')?.addEventListener('click',completeMicro);
  renderMicro();

  const CONNECTOR_KEY='familyCenterEnglishConnectors_v1';
  const readConnectors=()=>{try{return JSON.parse(localStorage.getItem(CONNECTOR_KEY)||'{}')||{};}catch(e){return {};}}
  const writeConnectors=data=>{try{localStorage.setItem(CONNECTOR_KEY,JSON.stringify(data));}catch(e){}}
  let connectorLevel='a0',connectorQueue=[],connectorIndex=0,connectorScore=0,connectorWrong=[],connectorAnswered=false,connectorReview=false;
  function connectorProgress(){const data=readConnectors();return data[connectorLevel]||{best:0,last:0,attempts:0,mistakes:[]};}
  function updateConnectorLevel(){
    const data=readConnectors();
    const record=$('english-connectors-record');
    if(record)record.textContent=['a0','a1'].map(l=>l.toUpperCase()+': '+(data[l]?.attempts||0)+' занятий · лучший результат '+(data[l]?.best||0)+'%').join('  |  ');
    ['a0','a1'].forEach(l=>{const b=$('english-connectors-level-'+l);if(b){b.className=l===connectorLevel?'primary small':'secondary small';b.setAttribute('aria-pressed',String(l===connectorLevel));}});
  }
  function renderConnector(){
    const item=connectorQueue[connectorIndex];if(!item)return;
    $('english-connectors-stage').hidden=false;$('english-connectors-summary').hidden=true;
    $('english-connectors-progress').textContent='Задание '+(connectorIndex+1)+' из '+connectorQueue.length+' · '+connectorLevel.toUpperCase();
    $('english-connectors-before').textContent=item.before;
    $('english-connectors-after').textContent=item.after;
    $('english-connectors-ru').textContent=item.ru;
    $('english-connectors-feedback').textContent='';
    $('english-connectors-feedback').hidden=true;
    const select=$('english-connectors-choice');select.innerHTML='';
    const placeholder=document.createElement('option');placeholder.value='';placeholder.textContent='Выбери связующее слово…';select.appendChild(placeholder);
    item.choices.forEach(choice=>{const option=document.createElement('option');option.value=choice;option.textContent=choice;select.appendChild(option);});
    select.disabled=false;select.value='';connectorAnswered=false;
    $('english-connectors-check').hidden=false;$('english-connectors-next').hidden=true;
    $('english-connectors-next').textContent=connectorIndex===connectorQueue.length-1?'Завершить занятие':'Следующее →';
  }
  function startConnectors(review=false){
    const bank=CONNECTORS[connectorLevel],saved=connectorProgress(),ids=review?saved.mistakes||[]:bank.map(x=>x.id);
    connectorQueue=ids.map(id=>bank.find(x=>x.id===id)).filter(Boolean);
    if(!connectorQueue.length){$('english-connectors-status').textContent='Пока нет ошибок для повторения. Сначала пройди обычное занятие.';return;}
    connectorQueue=connectorQueue.sort(()=>Math.random()-.5).slice(0,review?connectorQueue.length:6);
    connectorIndex=0;connectorScore=0;connectorWrong=[];connectorReview=review;
    $('english-connectors-start').hidden=true;$('english-connectors-review').hidden=true;
    renderConnector();
  }
  function checkConnector(){
    if(connectorAnswered)return;
    const item=connectorQueue[connectorIndex],value=$('english-connectors-choice').value;
    if(!value){$('english-connectors-feedback').hidden=false;$('english-connectors-feedback').textContent='Сначала выбери связующее слово.';return;}
    connectorAnswered=true;
    const correct=value.toLowerCase()===item.answer.toLowerCase();
    if(correct)connectorScore++;else connectorWrong.push(item.id);
    $('english-connectors-choice').disabled=true;$('english-connectors-check').hidden=true;$('english-connectors-next').hidden=false;
    $('english-connectors-feedback').hidden=false;
    $('english-connectors-feedback').textContent=(correct?'Верно! ':'Пока неверно. Правильный ответ: '+item.answer+'. ')+item.why+' Перевод: '+item.ru;
  }
  function nextConnector(){
    if(!connectorAnswered)return;
    if(connectorIndex<connectorQueue.length-1){connectorIndex++;renderConnector();return;}
    finishConnectors();
  }
  function finishConnectors(){
    const total=connectorQueue.length,pct=Math.round(connectorScore/total*100),data=readConnectors(),previous=data[connectorLevel]||{best:0,attempts:0,mistakes:[]};
    const remaining=Array.from(new Set([...(previous.mistakes||[]),...connectorWrong])).filter(id=>CONNECTORS[connectorLevel].some(x=>x.id===id));
    const cleared=connectorQueue.filter(x=>!connectorWrong.includes(x.id)).map(x=>x.id);
    data[connectorLevel]={best:Math.max(previous.best||0,pct),last:pct,attempts:(previous.attempts||0)+1,mistakes:remaining.filter(id=>!cleared.includes(id)),lastAt:new Date().toISOString()};
    writeConnectors(data);updateConnectorLevel();
    $('english-connectors-stage').hidden=true;$('english-connectors-summary').hidden=false;
    $('english-connectors-summary-score').textContent=connectorScore+' из '+total+' · '+pct+'%';
    $('english-connectors-summary-note').textContent=pct>=80?'Отлично! Ты умеешь связывать идеи.':'Повтори объяснения и попробуй ещё раз. Цель — 80%.';
    $('english-connectors-start').hidden=false;$('english-connectors-review').hidden=!data[connectorLevel].mistakes.length;
    $('english-connectors-review').textContent='Повторить ошибки ('+data[connectorLevel].mistakes.length+')';
    $('english-connectors-status').textContent='Ошибок в очереди: '+data[connectorLevel].mistakes.length+'.';
    window.FamilyEnglishStats?.record({type:'writing-connectors',title:'Связующие слова '+connectorLevel.toUpperCase(),score:connectorScore,total,passed:pct>=80});
    window.dispatchEvent(new CustomEvent('family-english-progress'));
  }
  $('english-connectors-level-a0')?.addEventListener('click',()=>{connectorLevel='a0';$('english-connectors-stage').hidden=true;$('english-connectors-summary').hidden=true;$('english-connectors-start').hidden=false;$('english-connectors-review').hidden=true;updateConnectorLevel();});
  $('english-connectors-level-a1')?.addEventListener('click',()=>{connectorLevel='a1';$('english-connectors-stage').hidden=true;$('english-connectors-summary').hidden=true;$('english-connectors-start').hidden=false;$('english-connectors-review').hidden=true;updateConnectorLevel();});
  $('english-connectors-start')?.addEventListener('click',()=>startConnectors(false));
  $('english-connectors-review')?.addEventListener('click',()=>startConnectors(true));
  $('english-connectors-check')?.addEventListener('click',checkConnector);
  $('english-connectors-next')?.addEventListener('click',nextConnector);
  updateConnectorLevel();
  window.FamilyEnglishWriting={connectorCount:()=>CONNECTORS.a0.length+CONNECTORS.a1.length,connectorProgress:()=>{const d=readConnectors();return ['a0','a1'].reduce((n,l)=>n+(d[l]?.attempts||0),0);},microtextCount:()=>MICROTEXTS.a0.length+MICROTEXTS.a1.length,completedMicrotexts:()=>{const saved=readMicro();return ['a0','a1'].reduce((n,l)=>n+(saved[l]?.completed||[]).length,0);},completed:()=>Object.values(state).reduce((n,x)=>n+(x.attempts||0)+Object.values(x.modes||{}).reduce((m,v)=>m+(v.attempts||0),0),0)+['a0','a1'].reduce((n,l)=>n+(readMicro()[l]?.completed||[]).length,0),bankSize:()=>BANK.a0.length+BANK.a1.length,exerciseCount:()=>['a0','a1'].reduce((n,l)=>n+BANK[l].length+BUILD_BANK[l].length+FIX_BANK[l].length,0)+MICROTEXTS.a0.length+MICROTEXTS.a1.length,normalize,accepted:(id,value)=>{const item=[...BANK.a0,...BANK.a1].find(x=>x.id===id);return item?accepted(item,value):false;}};
})();
