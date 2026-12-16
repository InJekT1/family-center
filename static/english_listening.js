(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  // This bundle is shared by pages that may not render the English listening lab.
  if (!$('listening-level-a0') || !$('listening-level-a1')) return;
  const KEYS={a0:'familyCenterEnglishListeningA0_v1',a1:'familyCenterEnglishListeningA1_v1'};
  const read=k=>{try{return JSON.parse(localStorage.getItem(k)||'{}')||{};}catch(e){return {}; }};
  const write=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v));}catch(e){}};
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
    a0:[
      {lines:[['Anna','Hello!'],['Tom','Hi!'],['Anna','What is your name?'],['Tom','My name is Tom.']],q:'What is the boy’s name?',options:['Tom','Ben','Sam'],answer:'Tom',ru:'Мальчика зовут Том.'},
      {lines:[['Mia','Good morning!'],['Leo','Good morning!'],['Mia','How are you?'],['Leo','I am fine, thank you.']],q:'How is Leo?',options:['He is fine.','He is tired.','He is sad.'],answer:'He is fine.',ru:'У Лео всё хорошо.'},
      {lines:[['Dad','Where is my bag?'],['Emma','It is on the chair.']],q:'Where is the bag?',options:['On the chair.','Under the table.','In the car.'],answer:'On the chair.',ru:'Сумка на стуле.'},
      {lines:[['Shop assistant','Hello! Can I help you?'],['Customer','Yes, please. I want some water.']],q:'What does the customer want?',options:['Water','Milk','Coffee'],answer:'Water',ru:'Покупатель хочет воду.'}
    ],
    a1:[
      {lines:[['Mia','Excuse me, how can I get to the station?'],['Man','Go straight and turn left at the bank.'],['Mia','Is it far?'],['Man','No, it is about five minutes on foot.']],q:'Where should Mia turn?',options:['Left at the bank','Right at the shop','Left at the school'],answer:'Left at the bank',ru:'Мие нужно повернуть налево у банка.'},
      {lines:[['Waiter','Are you ready to order?'],['Anna','Yes. I would like soup and tea, please.'],['Waiter','Anything else?'],['Anna','No, thank you.']],q:'What does Anna order?',options:['Soup and tea','Coffee and cake','Salad and water'],answer:'Soup and tea',ru:'Анна заказывает суп и чай.'},
      {lines:[['Ben','What time does the bus leave?'],['Sara','At half past eight.'],['Ben','Are we late?'],['Sara','No, we have ten minutes.']],q:'How much time do they have?',options:['Ten minutes','Five minutes','Half an hour'],answer:'Ten minutes',ru:'У них есть десять минут.'},
      {lines:[['Alex','Would you like to come to the park?'],['Nina','I would love to, but I am working until six.'],['Alex','We can go after six.'],['Nina','Great!']],q:'Why can Nina not go now?',options:['She is working.','She is ill.','She is at school.'],answer:'She is working.',ru:'Нина сейчас работает.'}
    ]
  };
  let level='a0',items=[],index=0,score=0,answered=false,recognition=null,recognized=false;
  function speak(text,rate){return new Promise(resolve=>{
    if(!('speechSynthesis'in window)){ $('listening-speech-result').textContent='На устройстве нет встроенной озвучки. Можно прочитать фразу и повторить её самостоятельно.';resolve(false);return;}
    speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.lang='en-US';u.rate=rate||0.82;
    const voice=speechSynthesis.getVoices().find(v=>/^en(-|_)/i.test(v.lang));if(voice)u.voice=voice;
    u.onend=()=>resolve(true);u.onerror=()=>resolve(false);speechSynthesis.speak(u);
  });}
  function stop(){if(recognition){try{recognition.abort();}catch(e){}recognition=null;}if('speechSynthesis'in window)speechSynthesis.cancel();}
  function allLessons(key,total){const p=read(key);for(let i=0;i<total;i++)if(!(p[i]&&p[i].done))return false;return true;}
  function access(){const a0=allLessons('familyCenterEnglishA0_v1',7)&&allLessons('familyCenterEnglishReading_v1',12);const a1=a0&&allLessons('familyCenterEnglishUnitsA1_v1',11)&&allLessons('familyCenterEnglishGrammarA1_v1',12)&&allLessons('familyCenterEnglishDialogsA1_v1',10);return {a0,a1};}
  function selectLevel(next){
    const p=access();if(next==='a0'&&!p.a0){$('listening-lock').textContent='Сначала заверши 7 уроков алфавита и 12 уроков чтения. Тренажёр откроется после них.';return;}
    if(next==='a1'&&!p.a1){$('listening-lock').textContent='Уровень A1 откроется после алфавита, чтения, 11 тем словаря, 12 уроков грамматики и 10 диалогов.';return;}
    level=next;items=banks[level].slice().sort(()=>Math.random()-.5).slice(0,8);index=0;score=0;stop();
    $('listening-summary').style.display='none';$('listening-stage').style.display='block';
    $('listening-lock').textContent=level==='a0'?'Уровень A0 · короткие повседневные фразы':'Уровень A1 · бытовые ситуации и более длинные фразы';
    $('listening-level-a0').disabled=false;$('listening-level-a1').disabled=false;
    render();
  }
  function playDialogue(){
    const d=items[index];if(!d||!d.lines)return;
    stop();let i=0;
    const next=()=>{if(i>=d.lines.length)return;const [speaker,line]=d.lines[i++];$('listening-prompt').textContent='Слушай внимательно… реплика '+i+' из '+d.lines.length;
      if(!('speechSynthesis'in window)){ $('listening-speech-result').textContent='Озвучка недоступна. Прочитай реплики самостоятельно.';return;}
      const u=new SpeechSynthesisUtterance(line);u.lang='en-US';u.rate=0.78;
      const voice=speechSynthesis.getVoices().find(v=>/^en(-|_)/i.test(v.lang));if(voice)u.voice=voice;
      u.onend=()=>setTimeout(next,350);u.onerror=()=>setTimeout(next,350);speechSynthesis.speak(u);
    };next();
  }
  function selectDialogueLevel(next){
    const p=access();if(next==='a0'&&!p.a0){$('listening-lock').textContent='Сначала заверши 7 уроков алфавита и 12 уроков чтения.';return;}
    if(next==='a1'&&!p.a1){$('listening-lock').textContent='Сначала заверши программу A1, чтобы открыть диалоги.';return;}
    level=next;items=dialogueBanks[level].slice().sort(()=>Math.random()-.5);index=0;score=0;stop();
    $('listening-summary').style.display='none';$('listening-stage').style.display='block';$('listening-lock').textContent='Диалоги '+level.toUpperCase()+' · сначала слушай, не читая реплики.';render();
  }
  function render(){
    const item=items[index];if(!item)return;
    answered=false;recognized=false;
    $('listening-counter').textContent='Задание '+(index+1)+' из '+items.length;
    $('listening-score').textContent='Верно: '+score;
    $('listening-bar').style.width=Math.round(index/items.length*100)+'%';
    $('listening-prompt').textContent=item.lines?'Нажми «Слушать диалог». Постарайся понять разговор без текста.':'Послушай фразу и выбери её значение.';
    $('listening-feedback').textContent='';$('listening-speaking').style.display='none';$('listening-speech-result').textContent='';
    $('listening-next').style.display='none';$('listening-options').innerHTML='';
    const options=item.lines?item.options:item[2];
    options.slice().sort(()=>Math.random()-.5).forEach(option=>{
      const b=document.createElement('button');b.type='button';b.className='secondary';b.style.cssText='height:auto;min-height:44px;text-align:left;padding:10px;';b.textContent=option;b.addEventListener('click',()=>answer(option,b));$('listening-options').appendChild(b);
    });
  }
  function answer(option,button){
    if(answered)return;answered=true;const item=items[index],correct=option===(item.lines?item.answer:item[3]);if(correct)score++;
    Array.from($('listening-options').children).forEach(b=>{b.disabled=true;if(b.textContent===(item.lines?item.answer:item[3])){b.style.background='#16a34a';b.style.color='#fff';}});
    if(!correct){button.style.background='#dc2626';button.style.color='#fff';}
    $('listening-feedback').textContent=(correct?'✓ Верно. ':'✗ Правильный ответ: '+(item.lines?item.answer:item[3])+'. ')+(item.lines?item.ru:item[1]);
    $('listening-model').textContent=item.lines?item.lines.map(x=>x[0]+': '+x[1]).join(' · '):item[0];$('listening-translation').textContent=item.lines?'Диалог разобран после ответа.':item[1];
    $('listening-speaking').style.display='block';$('listening-next').style.display='block';
    $('listening-next').textContent=index===items.length-1?'Завершить занятие':'Следующее задание';
    $('listening-speech-result').textContent='Теперь повтори фразу вслух.';
    window.FamilyEnglishStats?.record({type:'listening-answer',title:'Аудирование '+level.toUpperCase(),score:correct?1:0,total:1,passed:correct});
  }
  function finish(){
    stop();const key=KEYS[level],p=read(key),attempts=Array.isArray(p.attempts)?p.attempts:[];
    const percent=Math.round(score/items.length*100);attempts.push({date:new Date().toISOString(),score,total:items.length,percent});write(key,{done:true,best:Math.max(Number(p.best)||0,percent),attempts:attempts.slice(-30)});
    $('listening-stage').style.display='none';$('listening-summary').style.display='block';
    $('listening-summary').textContent='Занятие завершено: '+score+' из '+items.length+' ответов верно ('+percent+'%). '+(percent>=80?'Отличная работа!':'Повтори фразы ещё раз — ошибки помогают учиться.');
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
      const said=e.results?.[0]?.[0]?.transcript||'',expected=items[index][0];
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
  $('listening-play')?.addEventListener('click',()=>speak(items[index]?.[0],0.82));
  $('listening-slow')?.addEventListener('click',()=>speak(items[index]?.[0],0.62));
  $('listening-repeat')?.addEventListener('click',()=>speak(items[index]?.[0],0.82));
  $('listening-say-audio')?.addEventListener('click',()=>speak(items[index]?.[0],0.72));
  $('listening-mic')?.addEventListener('click',startMic);
  $('listening-self')?.addEventListener('click',()=>{$('listening-speech-result').textContent='Отмечено: ты самостоятельно повторил фразу.';});
  $('listening-next')?.addEventListener('click',()=>{stop();if(index===items.length-1){finish();return;}index++;render();});
  window.addEventListener('beforeunload',stop);
  window.addEventListener('family-english-progress',()=>{$('listening-level-a1').disabled=!access().a1;});
  document.addEventListener('DOMContentLoaded',()=>{$('listening-level-a0').disabled=!access().a0;$('listening-level-a1').disabled=!access().a1;if(!access().a0)$('listening-lock').textContent='Сначала заверши 7 уроков алфавита и 12 уроков чтения.';});
  $('listening-level-a0').disabled=!access().a0;$('listening-level-a1').disabled=!access().a1;
})();