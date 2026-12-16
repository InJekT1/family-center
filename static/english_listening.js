(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  // This bundle is shared by pages that may not render the English listening lab.
  if (!$('listening-level-a0') || !$('listening-level-a1')) return;
  const KEYS={a0:'familyCenterEnglishListeningA0_v1',a1:'familyCenterEnglishListeningA1_v1'};
  const read=k=>{try{return JSON.parse(localStorage.getItem(k)||'{}')||{};}catch(e){return {}; }};
  const write=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v));}catch(e){}};
  function shuffle(list){const result=list.slice();for(let i=result.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[result[i],result[j]]=[result[j],result[i]];}return result;}
  const banks={
    a0:[
      ['Hello!','Привет!',['Пока!','Привет!','Спасибо!'],'Привет!'],
      ['My name is Tom.','Меня зовут Том.',['Меня зовут Том.','Я живу в доме.','Это мой брат.'],'Меня зовут Том.'],
      ['I am fine.','У меня всё хорошо.',['Я устал.','У меня всё хорошо.','Я дома.'],'У меня всё хорошо.'],
      ['This is my family.','Это моя семья.',['Это мой дом.','Это моя семья.','Это мой друг.'],'Это моя семья.'],
      ['I have a book.','У меня есть книга.',['У меня есть книга.','Я читаю письмо.','Это новая сумка.'],'У меня есть книга.'],
      ['Thank you very much.','Большое спасибо.',['Доброе утро.','Большое спасибо.','До скорой встречи.'],'Большое спасибо.'],
      ['Where is the shop?','Где магазин?',['Где школа?','Где магазин?','Где вокзал?'],'Где магазин?'],
      ['I like coffee.','Мне нравится кофе.',['Я хочу воду.','Мне нравится кофе.','Я покупаю хлеб.'],'Мне нравится кофе.'],
      ['Good morning!','Доброе утро!',['Добрый вечер!','Спокойной ночи!','Доброе утро!'],'Доброе утро!'],
      ['See you tomorrow.','Увидимся завтра.',['Увидимся завтра.','Увидимся сегодня.','До свидания навсегда.'],'Увидимся завтра.']
    ],
    a1:[
      ['Could I have some water, please?','Можно мне воды, пожалуйста?',['Можно мне воды, пожалуйста?','Где находится вода?','Я принесу воду.'],'Можно мне воды, пожалуйста?'],
      ['I usually get up at seven.','Обычно я встаю в семь.',['Я ложусь спать в семь.','Обычно я встаю в семь.','Я работаю до семи.'],'Обычно я встаю в семь.'],
      ['The station is next to the bank.','Станция рядом с банком.',['Станция за магазином.','Станция рядом с банком.','Банк находится на станции.'],'Станция рядом с банком.'],
      ['She works in a small office.','Она работает в небольшом офисе.',['Она живёт в небольшом офисе.','Она работает в небольшом офисе.','Она ищет новый офис.'],'Она работает в небольшом офисе.'],
      ['How much are these apples?','Сколько стоят эти яблоки?',['Где эти яблоки?','Сколько стоят эти яблоки?','Можно мне одно яблоко?'],'Сколько стоят эти яблоки?'],
      ['We do not have enough time.','У нас недостаточно времени.',['У нас много свободного времени.','У нас недостаточно времени.','Мы не знаем время.'],'У нас недостаточно времени.'],
      ['Would you like tea or coffee?','Вы хотите чай или кофе?',['Вы хотите чай или кофе?','Где чай и кофе?','Кто принёс кофе?'],'Вы хотите чай или кофе?'],
      ['Turn left at the next street.','На следующей улице поверните налево.',['На следующей улице поверните направо.','Перейдите улицу.','На следующей улице поверните налево.'],'На следующей улице поверните налево.'],
      ['My daughter goes to kindergarten.','Моя дочь ходит в детский сад.',['Моя дочь ходит в школу.','Моя дочь ходит в детский сад.','Моя сестра работает в саду.'],'Моя дочь ходит в детский сад.'],
      ['I am looking for a cheaper one.','Я ищу вариант подешевле.',['Я ищу вариант подешевле.','Я хочу купить два.','Мне нравится этот цвет.'],'Я ищу вариант подешевле.']
    ]
  };
  const dialogueBanks={
    a0:[{"id":"a0-1","lines":[["Anna","Hello!"],["Tom","Hi!"],["Anna","What is your name?"],["Tom","My name is Tom."]],"q":"What is the boy’s name?","options":["Tom","Ben","Sam"],"answer":"Tom","ru":"Мальчика зовут Том."},{"id":"a0-2","lines":[["Mia","Good morning!"],["Leo","Good morning!"],["Mia","How are you?"],["Leo","I am fine, thank you."]],"q":"How is Leo?","options":["He is fine.","He is tired.","He is sad."],"answer":"He is fine.","ru":"У Лео всё хорошо."},{"id":"a0-3","lines":[["Dad","Where is my bag?"],["Emma","It is on the chair."]],"q":"Where is the bag?","options":["On the chair.","Under the table.","In the car."],"answer":"On the chair.","ru":"Сумка на стуле."},{"id":"a0-4","lines":[["Shop assistant","Hello! Can I help you?"],["Customer","Yes, please. I want some water."]],"q":"What does the customer want?","options":["Water","Milk","Coffee"],"answer":"Water","ru":"Покупатель хочет воду."},{"id":"a0-5","lines":[["Mum","Are you hungry?"],["Ben","Yes. I want an apple."]],"q":"Is Ben hungry?","options":["Yes, he is.","No, he is not.","He wants tea."],"answer":"Yes, he is.","ru":"Бен проголодался."},{"id":"a0-6","lines":[["Eva","What colour is your bike?"],["Max","It is blue."]],"q":"What colour is Max’s bike?","options":["Blue","Red","Green"],"answer":"Blue","ru":"Велосипед Макса синий."},{"id":"a0-7","lines":[["Lily","Do you have a cat?"],["Sam","Yes. Her name is Mimi."]],"q":"What is the cat’s name?","options":["Mimi","Lily","Sam"],"answer":"Mimi","ru":"Кошку зовут Мими."},{"id":"a0-8","lines":[["Dad","It is cold today."],["Amy","I need my coat."]],"q":"What does Amy need?","options":["A coat","A book","A cup"],"answer":"A coat","ru":"Эми нужна куртка."},{"id":"a0-9","lines":[["Nina","Where is Mum?"],["Paul","She is in the kitchen."]],"q":"Where is Mum?","options":["In the kitchen","In the garden","At school"],"answer":"In the kitchen","ru":"Мама на кухне."},{"id":"a0-10","lines":[["Teacher","Open your book, please."],["Boy","Which page?"],["Teacher","Page five."]],"q":"Which page should the boy open?","options":["Page five","Page four","Page six"],"answer":"Page five","ru":"Нужно открыть пятую страницу."},{"id":"a0-11","lines":[["Kate","Do you like apples?"],["Dan","Yes, but I like bananas more."]],"q":"Which fruit does Dan like more?","options":["Bananas","Apples","Oranges"],"answer":"Bananas","ru":"Дэн больше любит бананы."},{"id":"a0-12","lines":[["Mum","It is seven o’clock."],["Tom","Time for breakfast!"]],"q":"What time is it?","options":["Seven","Eight","Nine"],"answer":"Seven","ru":"Сейчас семь часов."},{"id":"a0-13","lines":[["Girl","Is this your pencil?"],["Boy","No, my pencil is black."]],"q":"What colour is the boy’s pencil?","options":["Black","Blue","Red"],"answer":"Black","ru":"Карандаш мальчика чёрный."},{"id":"a0-14","lines":[["Dad","Let’s go home."],["Anna","One minute. I need my bag."]],"q":"What does Anna need?","options":["Her bag","Her phone","Her coat"],"answer":"Her bag","ru":"Анне нужна сумка."},{"id":"a0-15","lines":[["Leo","How many books do you have?"],["Mia","I have three."]],"q":"How many books does Mia have?","options":["Three","Two","Four"],"answer":"Three","ru":"У Мии три книги."},{"id":"a0-16","lines":[["Shop assistant","Here is your bread."],["Man","Thank you. How much is it?"],["Shop assistant","Two euros."]],"q":"How much is the bread?","options":["Two euros","Three euros","One euro"],"answer":"Two euros","ru":"Хлеб стоит два евро."}],
    a1:[{"id":"a1-1","lines":[["Mia","Excuse me, how can I get to the station?"],["Man","Go straight and turn left at the bank."],["Mia","Is it far?"],["Man","No, it is about five minutes on foot."]],"q":"Where should Mia turn?","options":["Left at the bank","Right at the shop","Left at the school"],"answer":"Left at the bank","ru":"Мие нужно повернуть налево у банка."},{"id":"a1-2","lines":[["Waiter","Are you ready to order?"],["Anna","Yes. I would like soup and tea, please."],["Waiter","Anything else?"],["Anna","No, thank you."]],"q":"What does Anna order?","options":["Soup and tea","Coffee and cake","Salad and water"],"answer":"Soup and tea","ru":"Анна заказывает суп и чай."},{"id":"a1-3","lines":[["Ben","What time does the bus leave?"],["Sara","At half past eight."],["Ben","Are we late?"],["Sara","No, we have ten minutes."]],"q":"How much time do they have?","options":["Ten minutes","Five minutes","Half an hour"],"answer":"Ten minutes","ru":"У них есть десять минут."},{"id":"a1-4","lines":[["Alex","Would you like to come to the park?"],["Nina","I would love to, but I am working until six."],["Alex","We can go after six."],["Nina","Great!"]],"q":"Why can Nina not go now?","options":["She is working.","She is ill.","She is at school."],"answer":"She is working.","ru":"Нина сейчас работает."},{"id":"a1-5","lines":[["Receptionist","Good afternoon. Do you have a reservation?"],["Guest","Yes, it is under Brown."],["Receptionist","One moment, please."]],"q":"What name is the reservation under?","options":["Brown","Green","Smith"],"answer":"Brown","ru":"Бронирование оформлено на фамилию Браун."},{"id":"a1-6","lines":[["Ella","What did you do yesterday?"],["Mark","I visited my grandmother."],["Ella","Was she happy to see you?"],["Mark","Yes, very happy."]],"q":"Who did Mark visit?","options":["His grandmother","His teacher","His friend"],"answer":"His grandmother","ru":"Марк навестил бабушку."},{"id":"a1-7","lines":[["Customer","Can I try these shoes on?"],["Assistant","Of course. The changing room is over there."],["Customer","Thank you."]],"q":"What does the customer want to try on?","options":["Shoes","A jacket","A hat"],"answer":"Shoes","ru":"Покупатель хочет примерить обувь."},{"id":"a1-8","lines":[["Tom","The train is delayed."],["Eva","How long will we wait?"],["Tom","About twenty minutes."]],"q":"How long is the delay?","options":["About twenty minutes","Ten minutes","One hour"],"answer":"About twenty minutes","ru":"Задержка примерно на двадцать минут."},{"id":"a1-9","lines":[["Doctor","How long have you had a cough?"],["Patient","For three days."],["Doctor","Do you have a temperature?"],["Patient","No."]],"q":"How long has the patient had a cough?","options":["Three days","Two days","A week"],"answer":"Three days","ru":"Пациент кашляет три дня."},{"id":"a1-10","lines":[["Jack","Shall we watch a film tonight?"],["Rose","I would like to, but I have to finish my homework."],["Jack","We can watch it tomorrow."]],"q":"Why can Rose not watch a film tonight?","options":["She has homework to finish.","She is going out.","She is tired."],"answer":"She has homework to finish.","ru":"Роуз нужно закончить домашнее задание."},{"id":"a1-11","lines":[["Tourist","Is there a cash machine near here?"],["Local","Yes, next to the supermarket."],["Tourist","Is it far?"],["Local","Just two minutes away."]],"q":"Where is the cash machine?","options":["Next to the supermarket","Inside the station","Behind the hotel"],"answer":"Next to the supermarket","ru":"Банкомат рядом с супермаркетом."},{"id":"a1-12","lines":[["Mum","Have you packed your lunch?"],["Daughter","Yes, it is in my bag."],["Mum","And your water bottle?"],["Daughter","Oh, I forgot it!"]],"q":"What did the daughter forget?","options":["Her water bottle","Her lunch","Her bag"],"answer":"Her water bottle","ru":"Дочь забыла бутылку с водой."},{"id":"a1-13","lines":[["Manager","Can you work on Saturday?"],["Alex","I am afraid I cannot. I have a family event."],["Manager","That is fine. What about Sunday?"],["Alex","Sunday is OK."]],"q":"When can Alex work?","options":["Sunday","Saturday","Neither day"],"answer":"Sunday","ru":"Алекс может работать в воскресенье."},{"id":"a1-14","lines":[["Waitress","Would you like the bill?"],["Customer","Yes, please. Could we pay separately?"],["Waitress","Certainly."]],"q":"How do they want to pay?","options":["Separately","Together","In cash only"],"answer":"Separately","ru":"Посетители хотят оплатить отдельно."},{"id":"a1-15","lines":[["Sara","I cannot find my keys."],["Ben","When did you last have them?"],["Sara","At the office, I think."],["Ben","Let’s call them."]],"q":"Where did Sara probably leave her keys?","options":["At the office","At home","On the bus"],"answer":"At the office","ru":"Сара, вероятно, оставила ключи в офисе."},{"id":"a1-16","lines":[["Paul","The weather looks bad."],["Mia","Yes, take an umbrella. It may rain this afternoon."],["Paul","Good idea."]],"q":"What should Paul take?","options":["An umbrella","A warm hat","Sunglasses"],"answer":"An umbrella","ru":"Полу стоит взять зонт."}]
  };
  function expandDialogue(dialogue){
    const lines=dialogue.lines||[],speakers=[...new Set(lines.map(line=>line[0]))],last=lines[lines.length-1],lastTexts=[...new Set(lines.map(line=>line[1]))].reverse();
    const count=lines.length;
    const questions=[
      {q:dialogue.q,options:dialogue.options,answer:dialogue.answer,ru:dialogue.ru},
      {q:'Who speaks last in the conversation?',options:[...new Set([last[0],...speakers.filter(name=>name!==last[0]),'Another person'])].slice(0,3),answer:last[0],ru:'Последнюю реплику произносит '+last[0]+'.'},
      {q:'What do you hear at the end of the conversation?',options:[...new Set([last[1],...lastTexts.filter(value=>value!==last[1]),...dialogue.options.filter(value=>value!==last[1])])].slice(0,3),answer:last[1],ru:'Последняя реплика: '+last[1]},
      {q:'How many speaking turns are there?',options:[String(Math.max(1,count-1)),String(count),String(count+1)],answer:String(count),ru:'В разговоре '+count+' реплик.'}
    ];
    return questions.map((question,index)=>({...dialogue,...question,id:dialogue.id+'-q'+(index+1),dialogueId:dialogue.id,questionIndex:index+1}));
  }
  function expandDialogues(dialogues){return dialogues.flatMap(expandDialogue);}
  function normalizeMistakes(saved){return saved.flatMap(item=>item.questionIndex?[item]:(item.lines?expandDialogue(item):[]));}
  let level='a0',items=[],index=0,score=0,answered=false,recognition=null,recognized=false,missed=[],reviewMode=false,playbackToken=0,playbackTimer=null;
  function speak(text,rate){return new Promise(resolve=>{
    if(!('speechSynthesis'in window)){ $('listening-speech-result').textContent='На устройстве нет встроенной озвучки. Можно прочитать фразу и повторить её самостоятельно.';resolve(false);return;}
    speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.lang='en-US';u.rate=rate||0.82;
    const voices=speechSynthesis.getVoices().filter(v=>/^en(-|_)/i.test(v.lang));if(voices.length)u.voice=voices[0];
    u.onend=()=>resolve(true);u.onerror=()=>resolve(false);speechSynthesis.speak(u);
  });}
  function stop(){playbackToken++;if(playbackTimer){clearTimeout(playbackTimer);playbackTimer=null;}if(recognition){try{recognition.abort();}catch(e){}recognition=null;}if('speechSynthesis'in window)speechSynthesis.cancel();}
  function allLessons(key,total){const p=read(key);for(let i=0;i<total;i++)if(!(p[i]&&p[i].done))return false;return true;}
  function access(){const a0=allLessons('familyCenterEnglishA0_v1',7)&&allLessons('familyCenterEnglishReading_v1',12);const a1=a0&&allLessons('familyCenterEnglishUnitsA1_v1',11)&&allLessons('familyCenterEnglishGrammarA1_v1',12)&&allLessons('familyCenterEnglishDialogsA1_v1',10);return {a0,a1};}
  function selectLevel(next){
    const p=access();if(next==='a0'&&!p.a0){$('listening-lock').textContent='Сначала заверши 7 уроков алфавита и 12 уроков чтения. Тренажёр откроется после них.';return;}
    if(next==='a1'&&!p.a1){$('listening-lock').textContent='Уровень A1 откроется после алфавита, чтения, 11 тем словаря, 12 уроков грамматики и 10 диалогов.';return;}
    level=next;items=shuffle(banks[level]).slice(0,8);index=0;score=0;missed=[];reviewMode=false;stop();
    $('listening-summary').style.display='none';$('listening-stage').style.display='block';
    $('listening-lock').textContent=level==='a0'?'Уровень A0 · короткие повседневные фразы':'Уровень A1 · бытовые ситуации и более длинные фразы';
    $('listening-level-a0').disabled=false;$('listening-level-a1').disabled=false;
    render();
  }
  function playDialogue(){
    const d=items[index];if(!d||!d.lines)return;
    stop();const token=playbackToken;let i=0;
    if(!('speechSynthesis'in window)){$('listening-speech-result').textContent='Озвучка недоступна. Можно прочитать диалог после ответа.';return;}
    const voices=speechSynthesis.getVoices().filter(v=>/^en(-|_)/i.test(v.lang));
    const speakers=[...new Set(d.lines.map(x=>x[0]))];
    const next=()=>{
      if(token!==playbackToken||i>=d.lines.length)return;
      const [speaker,line]=d.lines[i++];$('listening-prompt').textContent='Слушай внимательно… реплика '+i+' из '+d.lines.length;
      const u=new SpeechSynthesisUtterance(line);u.lang='en-US';u.rate=Number($('listening-speed')?.value)||0.78;
      const speakerIndex=speakers.indexOf(speaker);if(voices.length)u.voice=voices[speakerIndex%voices.length];
      u.onend=()=>{if(token===playbackToken)playbackTimer=setTimeout(next,350);};
      u.onerror=()=>{if(token===playbackToken)playbackTimer=setTimeout(next,350);};
      speechSynthesis.speak(u);
    };next();
  }
  function selectDialogueLevel(next){
    const p=access();if(next==='a0'&&!p.a0){$('listening-lock').textContent='Сначала заверши 7 уроков алфавита и 12 уроков чтения.';return;}
    if(next==='a1'&&!p.a1){$('listening-lock').textContent='Сначала заверши программу A1, чтобы открыть диалоги.';return;}
    level=next;items=expandDialogues(shuffle(dialogueBanks[level]).slice(0,8));index=0;score=0;missed=[];reviewMode=false;stop();
    $('listening-summary').style.display='none';$('listening-stage').style.display='block';$('listening-lock').textContent='Диалоги '+level.toUpperCase()+' · сначала слушай, не читая реплики.';render();
  }
  function startReview(){
    const p=read(KEYS[level]);const saved=Array.isArray(p.mistakes)?p.mistakes:[];
    if(!saved.length)return;items=normalizeMistakes(saved).slice(0,8);index=0;score=0;missed=[];reviewMode=true;stop();
    $('listening-summary').style.display='none';$('listening-stage').style.display='block';$('listening-lock').textContent='Повторение вопросов, в которых раньше были ошибки.';render();
  }
  function render(){
    const item=items[index];if(!item)return;
    answered=false;recognized=false;
    $('listening-counter').textContent=(item.lines?'Вопрос '+(item.questionIndex||1)+' · ':'Задание ')+(index+1)+' из '+items.length;
    $('listening-score').textContent='Верно: '+score;
    $('listening-bar').style.width=Math.round(index/items.length*100)+'%';
    $('listening-prompt').textContent=item.lines?('Прослушай диалог и ответь на вопрос '+(item.questionIndex||1)+' из 4: '+item.q):'Послушай фразу и выбери её значение.';
    if($('listening-play-dialogue'))$('listening-play-dialogue').style.display=item.lines?'inline-flex':'none';
    ['listening-play','listening-slow','listening-repeat'].forEach(id=>{const control=$(id);if(control)control.style.display=item.lines?'none':'inline-flex';});
    $('listening-feedback').textContent='';$('listening-speaking').style.display='none';$('listening-speech-result').textContent='';
    $('listening-next').style.display='none';$('listening-options').innerHTML='';
    const options=item.lines?item.options:item[2];
    shuffle(options).forEach(option=>{
      const b=document.createElement('button');b.type='button';b.className='secondary';b.style.cssText='height:auto;min-height:44px;text-align:left;padding:10px;';b.textContent=option;b.addEventListener('click',()=>answer(option,b));$('listening-options').appendChild(b);
    });
  }
  function answer(option,button){
    if(answered)return;answered=true;const item=items[index],correct=option===(item.lines?item.answer:item[3]);if(correct)score++;else if(item.lines)missed.push(item);
    Array.from($('listening-options').children).forEach(b=>{b.disabled=true;if(b.textContent===(item.lines?item.answer:item[3])){b.style.background='#16a34a';b.style.color='#fff';}});
    if(!correct){button.style.background='#dc2626';button.style.color='#fff';}
    $('listening-feedback').textContent=(correct?'✓ Верно. ':'✗ Правильный ответ: '+(item.lines?item.answer:item[3])+'. ')+(item.lines?item.ru:item[1]);
    $('listening-model').textContent=item.lines?item.lines.map(x=>x[0]+': '+x[1]).join(' · '):item[0];$('listening-translation').textContent=item.lines?'Повтори последнюю реплику диалога. '+item.ru:item[1];
    $('listening-speaking').style.display='block';$('listening-next').style.display='block';
    $('listening-next').textContent=index===items.length-1?'Завершить занятие':'Следующее задание';
    $('listening-speech-result').textContent='Теперь повтори фразу вслух.';
    window.FamilyEnglishStats?.record({type:'listening-answer',title:'Аудирование '+level.toUpperCase(),score:correct?1:0,total:1,passed:correct});
  }
  function finish(){
    stop();const key=KEYS[level],p=read(key),attempts=Array.isArray(p.attempts)?p.attempts:[];
    const percent=Math.round(score/items.length*100);attempts.push({date:new Date().toISOString(),score,total:items.length,percent,review:reviewMode});const previous=normalizeMistakes(Array.isArray(p.mistakes)?p.mistakes:[]);const mistakes=[...previous.filter(x=>!items.some(i=>i.id===x.id)||missed.some(m=>m.id===x.id)),...missed.filter(m=>!previous.some(x=>x.id===m.id))];write(key,{done:true,best:Math.max(Number(p.best)||0,percent),attempts:attempts.slice(-30),mistakes:mistakes.slice(-40)});
    $('listening-stage').style.display='none';$('listening-summary').style.display='block';
    $('listening-summary').textContent=(reviewMode?'Повтор ошибок завершён: ':'Занятие завершено: ')+score+' из '+items.length+' ответов верно ('+percent+'%). '+(percent>=80?'Отличная работа!':'Повтори ошибки ещё раз — так материал лучше запомнится.');
    const retry=$('listening-review');if(retry){retry.style.display=missed.length?'block':'none';retry.textContent='Повторить ошибки ('+missed.length+')';}
    $('listening-bar').style.width='100%';
    window.FamilyEnglishStats?.record({type:'listening-test',title:'Тренажёр аудирования '+level.toUpperCase(),score,total:items.length,passed:percent>=80});
    window.dispatchEvent(new Event('family-english-progress'));
  }
  function startMic(){
    const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
    if(!SR){$('listening-speech-result').textContent='Распознавание речи не поддерживается этим браузером. Нажми «Я повторил» после самостоятельного повторения.';return;}
    stop();recognition=new SR();recognition.lang='en-US';recognition.interimResults=false;recognition.maxAlternatives=1;
    $('listening-speech-result').textContent='Слушаю… Произнеси фразу на английском.';
    recognition.onresult=e=>{
      const said=e.results?.[0]?.[0]?.transcript||'',current=items[index],expected=current.lines?current.lines[current.lines.length-1][1]:current[0];
      const norm=s=>s.toLowerCase().replace(/[^a-z0-9 ]/g,' ').split(/\s+/).filter(Boolean);
      const a=norm(expected),b=norm(said),matched=a.filter(w=>b.includes(w)).length,pct=Math.round(matched/a.length*100);
      recognized=true;$('listening-speech-result').textContent='Распознано: “'+said+'”. Совпадение слов: '+pct+'%. Это ориентир, не оценка акцента или качества отдельных звуков.';
      window.FamilyEnglishStats?.record({type:'speaking-attempt',title:'Повторение фразы '+level.toUpperCase(),score:matched,total:a.length,passed:pct>=80});
      recognition=null;
    };
    recognition.onerror=e=>{$('listening-speech-result').textContent=e.error==='not-allowed'?'Нет доступа к микрофону. Разреши микрофон в настройках браузера или повтори самостоятельно.':'Не удалось распознать речь. Попробуй ещё раз или повтори самостоятельно.';recognition=null;};
    recognition.onend=()=>{recognition=null;};try{recognition.start();}catch(e){$('listening-speech-result').textContent='Не удалось запустить микрофон. Повтори фразу самостоятельно.';recognition=null;}
  }
  $('listening-level-a0')?.addEventListener('click',()=>selectLevel('a0'));
  $('listening-level-a1')?.addEventListener('click',()=>selectLevel('a1'));
  $('listening-dialogues-a0')?.addEventListener('click',()=>selectDialogueLevel('a0'));
  $('listening-dialogues-a1')?.addEventListener('click',()=>selectDialogueLevel('a1'));
  $('listening-play-dialogue')?.addEventListener('click',playDialogue);
  $('listening-review')?.addEventListener('click',startReview);
  $('listening-play')?.addEventListener('click',()=>speak(items[index]?.[0],0.82));
  $('listening-slow')?.addEventListener('click',()=>speak(items[index]?.[0],0.62));
  $('listening-repeat')?.addEventListener('click',()=>speak(items[index]?.[0],0.82));
  $('listening-say-audio')?.addEventListener('click',()=>{const item=items[index];speak(item?.lines?item.lines[item.lines.length-1][1]:item?.[0],0.72);});
  $('listening-mic')?.addEventListener('click',startMic);
  $('listening-self')?.addEventListener('click',()=>{$('listening-speech-result').textContent='Отмечено: ты самостоятельно повторил фразу.';});
  $('listening-next')?.addEventListener('click',()=>{stop();if(index===items.length-1){finish();return;}index++;render();});
  window.addEventListener('beforeunload',stop);
  window.addEventListener('family-english-progress',()=>{$('listening-level-a1').disabled=!access().a1;});
  document.addEventListener('DOMContentLoaded',()=>{$('listening-level-a0').disabled=!access().a0;$('listening-level-a1').disabled=!access().a1;if(!access().a0)$('listening-lock').textContent='Сначала заверши 7 уроков алфавита и 12 уроков чтения.';});
  $('listening-level-a0').disabled=!access().a0;$('listening-level-a1').disabled=!access().a1;
})();