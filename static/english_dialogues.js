(() => {
  'use strict';
  const dialogues = [
    {title:'Знакомство',vocab:['Базовые слова','Семья'],goal:'Познакомиться и назвать своё имя.',lines:[['Hello! My name is Anna.','Привет! Меня зовут Анна.'],['Hi, Anna. I am Tom.','Привет, Анна. Я Том.'],['Nice to meet you.','Приятно познакомиться.'],['Nice to meet you too.','Мне тоже приятно познакомиться.']],questions:[['What is the woman’s name?',['Anna','Kate','Mary'],'Anna','Её зовут Anna.'],['Who is Tom?',['A man she meets','Her brother','Her teacher'],'A man she meets','Том представляется Анне.'],['What does “Nice to meet you” mean?',['Приятно познакомиться','До свидания','Как дела'],'Приятно познакомиться','Это обычная фраза при знакомстве.']]},
    {title:'Семья',vocab:['Семья'],goal:'Рассказать о семье.',lines:[['Do you have a big family?','У тебя большая семья?'],['Yes. I have a wife and two children.','Да. У меня есть жена и двое детей.'],['How old are your children?','Сколько лет твоим детям?'],['My daughter is three and my son is one.','Моей дочери три года, а сыну один.']],questions:[['Does he have children?',['Yes, two','No','Yes, one'],'Yes, two','Он говорит о двух детях.'],['How old is his daughter?',['Three','One','Five'],'Three','Daughter is three.'],['What does “wife” mean?',['Жена','Сестра','Мама'],'Жена','Wife = жена.']]},
    {title:'В кафе',vocab:['Еда','Базовые слова'],goal:'Заказать напиток и еду.',lines:[['Good morning. Can I have a coffee, please?','Доброе утро. Можно мне кофе, пожалуйста?'],['Of course. Anything else?','Конечно. Что-нибудь ещё?'],['A sandwich, please.','Сэндвич, пожалуйста.'],['That is five pounds.','С вас пять фунтов.']],questions:[['What does the customer order first?',['Coffee','Tea','Juice'],'Coffee','Он просит кофе.'],['What else does the customer want?',['A sandwich','A cake','Water'],'A sandwich','Anything else? — Что-нибудь ещё?'],['How much is it?',['Five pounds','Three pounds','Ten pounds'],'Five pounds','В последней реплике названа цена.']]},
    {title:'В магазине',vocab:['Покупки','Еда'],goal:'Спросить цену и выбрать товар.',lines:[['Excuse me. How much is this bag?','Извините. Сколько стоит эта сумка?'],['It is twenty euros.','Она стоит двадцать евро.'],['Do you have a smaller bag?','У вас есть сумка поменьше?'],['Yes, here you are.','Да, вот, пожалуйста.']],questions:[['What does the customer ask about?',['A bag','A phone','A book'],'A bag','Bag = сумка.'],['How much is the bag?',['Twenty euros','Ten euros','Five euros'],'Twenty euros','Продавец называет двадцать евро.'],['What kind of bag does the customer want?',['A smaller one','A bigger one','A red one'],'A smaller one','Smaller = меньше.']]},
    {title:'Дома и распорядок дня',vocab:['Дом','Каждый день','Еда','Даты и время'],goal:'Поговорить о ежедневных делах.',lines:[['What time do you get up?','Во сколько ты встаёшь?'],['I get up at seven.','Я встаю в семь.'],['Do you have breakfast at home?','Ты завтракаешь дома?'],['Yes, I usually have eggs and tea.','Да, обычно я ем яйца и пью чай.']],questions:[['What time does the person get up?',['At seven','At six','At eight'],'At seven','Он встаёт в семь.'],['Where does the person have breakfast?',['At home','At work','At school'],'At home','Вопрос о завтраке.'],['What does “usually” mean?',['Обычно','Редко','Никогда'],'Обычно','Usually = обычно.']]},
    {title:'Как пройти?',vocab:['Места и транспорт','Описание и общение'],goal:'Спросить дорогу и понять простые указания.',lines:[['Excuse me. Where is the bus stop?','Извините. Где автобусная остановка?'],['Go straight and turn left.','Идите прямо и поверните налево.'],['Is it far?','Это далеко?'],['No, it is near the supermarket.','Нет, она рядом с супермаркетом.']],questions:[['What is the person looking for?',['A bus stop','A station','A cafe'],'A bus stop','Bus stop = автобусная остановка.'],['Which way should the person turn?',['Left','Right','Back'],'Left','Turn left = поверните налево.'],['Is it far?',['No, it is near','Yes, very far','The dialogue does not say'],'No, it is near','Она находится рядом с супермаркетом.']]},
    {title:'В отеле',vocab:['Дом','Даты и время','Базовые слова'],goal:'Заселиться и уточнить время завтрака.',lines:[['Good evening. I have a reservation.','Добрый вечер. У меня есть бронь.'],['What is your name, please?','Как вас зовут?'],['My name is Alex. Is breakfast included?','Меня зовут Алекс. Завтрак включён?'],['Yes. Breakfast is from seven to ten.','Да. Завтрак с семи до десяти.']],questions:[['Where is the conversation taking place?',['At a hotel','At a school','At a station'],'At a hotel','Reservation и breakfast часто встречаются в отеле.'],['What is the guest asking about?',['Breakfast','A bus ticket','The weather'],'Breakfast','Он спрашивает, включён ли завтрак.'],['When is breakfast?',['From seven to ten','From six to eight','At noon'],'From seven to ten','В ответе названо время завтрака.']]},
    {title:'На работе',vocab:['Работа','Даты и время','Описание и общение'],goal:'Обсудить рабочий день и встречу.',lines:[['Good morning. Are you busy today?','Доброе утро. Ты сегодня занят?'],['I have a meeting at ten.','У меня встреча в десять.'],['Can you help me after lunch?','Ты можешь помочь мне после обеда?'],['Yes, I am free at two.','Да, я свободен в два.']],questions:[['When is the meeting?',['At ten','At two','At five'],'At ten','В первой реплике названа встреча в десять.'],['When can the colleague help?',['At two','At ten','In the evening'],'At two','Он свободен в два.'],['What does “busy” mean?',['Занятой','Свободный','Уставший'],'Занятой','Busy означает «занятой».']]},
    {title:'На вокзале',vocab:['Места и транспорт','Числа','Даты и время'],goal:'Купить билет и узнать время отправления.',lines:[['Hello. One ticket to London, please.','Здравствуйте. Один билет до Лондона, пожалуйста.'],['Single or return?','В одну сторону или туда и обратно?'],['A return ticket, please. What time is the next train?','Туда и обратно, пожалуйста. Во сколько следующий поезд?'],['At half past eleven. Platform three.','В половине двенадцатого. Третья платформа.']],questions:[['Where does the person want to go?',['To London','To Paris','To Rome'],'To London','Направление названо в первой реплике.'],['What ticket does the person choose?',['Return','Single','A bus ticket'],'Return','Return ticket — билет туда и обратно.'],['Where does the train leave from?',['Platform three','Platform two','Platform five'],'Platform three','В последней реплике названа третья платформа.']]},
    {title:'Планы на выходные',vocab:['Даты и время','Описание и общение','Каждый день'],goal:'Обсудить погоду и планы.',lines:[['What is the weather like today?','Какая сегодня погода?'],['It is sunny but a little cold.','Солнечно, но немного холодно.'],['Do you want to go for a walk on Saturday?','Хочешь погулять в субботу?'],['Yes. Let us meet at ten in the park.','Да. Давай встретимся в десять в парке.']],questions:[['What is the weather like?',['Sunny and a little cold','Rainy and warm','Snowy and windy'],'Sunny and a little cold','Так описана погода во второй реплике.'],['When do they want to go for a walk?',['On Saturday','On Monday','On Sunday'],'On Saturday','Они договариваются на субботу.'],['Where will they meet?',['In the park','At work','At the station'],'In the park','Место встречи — парк.']]}
  ];
  const KEY='familyCenterEnglishDialogsA1_v1', GRAMMAR='familyCenterEnglishGrammarA1_v1';
  const $=id=>document.getElementById(id);
  let progress={};try{progress=JSON.parse(localStorage.getItem(KEY)||'{}')||{};}catch(e){progress={};}
  let active=0,questionIndex=0,correct=0,answered=false,playing=false,resultShown=false,speechRecognition=null,speakingLine=0,roleplayIndex=0,roleplayScore=0,roleplayAnswered=false;
  function save(){try{localStorage.setItem(KEY,JSON.stringify(progress));}catch(e){}window.dispatchEvent(new CustomEvent('family-english-progress'));}
  function grammarDone(){try{const p=JSON.parse(localStorage.getItem(GRAMMAR)||'{}')||{};return Array.from({length:12},(_,i)=>!!(p[i]&&p[i].done)).every(Boolean);}catch(e){return false;}}
  function speak(text){return new Promise(resolve=>{if(!('speechSynthesis'in window)){resolve(false);return;}const u=new SpeechSynthesisUtterance(text);u.lang='en-US';u.rate=.82;const v=speechSynthesis.getVoices().find(x=>/^en(-|_)/i.test(x.lang));if(v)u.voice=v;u.onend=()=>resolve(true);u.onerror=()=>resolve(false);speechSynthesis.speak(u);});}
  function stop(){const current=speechRecognition;speechRecognition=null;if(current){current.onresult=null;current.onerror=null;current.onend=null;try{current.abort();}catch(e){}}if('speechSynthesis'in window)speechSynthesis.cancel();playing=false;const b=$('dialogue-play');if(b)b.textContent='🔊 Прослушать диалог';}
  function render(){
    if(!$('dialogue-list'))return;
    const unlocked=grammarDone(),done=dialogues.filter((_,i)=>progress[i]&&progress[i].done).length;
    $('dialogue-progress').textContent='Пройдено: '+done+' из '+dialogues.length;
    $('dialogue-percent').textContent=Math.round(done/dialogues.length*100)+'%';
    $('dialogue-bar').style.width=Math.round(done/dialogues.length*100)+'%';
    $('dialogue-lock-note').style.display=unlocked?'none':'block';
    const list=$('dialogue-list');list.innerHTML='';
    dialogues.forEach((d,i)=>{
      const open=unlocked&&(i===0||dialogues.slice(0,i).every((_,n)=>progress[n]&&progress[n].done));
      const complete=!!(progress[i]&&progress[i].done),b=document.createElement('button');b.type='button';b.className=complete?'success':'secondary';b.disabled=!open;
      b.style.cssText='height:auto;min-height:50px;padding:10px;text-align:left;display:flex;justify-content:space-between;align-items:center;gap:8px;';
      const t=document.createElement('span');t.textContent=(complete?'✓ ':open?'▶ ':'🔒 ')+d.title;
      const s=document.createElement('small');s.textContent=complete?'Пройден':open?'Начать →':'Закрыт';
      b.append(t,s);b.addEventListener('click',()=>openLesson(i));list.appendChild(b);
    });
  }
  function renderVocabulary(categories){
    const box=$('dialogue-vocabulary');if(!box)return;box.innerHTML='';
    const api=window.FamilyEnglishVocabulary;
    const all=api&&Array.isArray(api.words)?api.words:[];
    const chosen=all.filter(w=>categories.includes(w.category)).slice(0,10);
    const heading=document.createElement('b');heading.textContent='Слова из пройденных тем';box.appendChild(heading);
    const note=document.createElement('p');note.textContent='Перед диалогом повтори эти слова. Нажми на динамик, чтобы услышать произношение.';note.style.cssText='font-size:12px;color:var(--muted);margin:4px 0 8px;';box.appendChild(note);
    const list=document.createElement('div');list.style.cssText='display:grid;grid-template-columns:repeat(auto-fit,minmax(125px,1fr));gap:7px;';
    chosen.forEach(w=>{
      const item=document.createElement('div');item.style.cssText='border:1px solid var(--border);border-radius:9px;padding:8px;display:flex;justify-content:space-between;align-items:center;gap:5px;';
      const label=document.createElement('span'),en=document.createElement('b'),ru=document.createElement('small');
      en.textContent=w.word;ru.textContent=w.translation;ru.style.cssText='display:block;color:var(--muted);font-size:11px;';
      label.append(en,ru);const audio=document.createElement('button');audio.type='button';audio.className='secondary small';audio.textContent='🔊';audio.setAttribute('aria-label','Прослушать '+w.word);
      audio.addEventListener('click',()=>{stop();speak(w.word);});item.append(label,audio);list.appendChild(item);
    });
    box.appendChild(list);
  }
  function normalizeSpeech(value){
    return String(value||'').toLowerCase().replace(/[^a-z0-9' ]/g,' ').replace(/\s+/g,' ').trim();
  }
  function renderSpeaking(){
    const box=$('dialogue-speaking');if(!box)return;
    const line=dialogues[active].lines[speakingLine];
    $('dialogue-speaking-count').textContent='Фраза '+(speakingLine+1)+' из '+dialogues[active].lines.length;
    $('dialogue-speaking-prompt').textContent=line[0];
    $('dialogue-speaking-translation').textContent=line[1];
    $('dialogue-speaking-translation').style.display='none';
    $('dialogue-speaking-result').textContent='';
    $('dialogue-speaking-next').textContent=speakingLine===dialogues[active].lines.length-1?'Начать сначала':'Следующая фраза →';
    const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
    const record=$('dialogue-speaking-record');
    record.disabled=!Recognition;
    record.textContent=Recognition?'🎙 Произнести фразу':'Распознавание речи недоступно';
    $('dialogue-speaking-help').textContent=Recognition
      ?'Нажми на микрофон, разреши доступ и произнеси фразу. Браузер покажет, какие слова он распознал.'
      :'В этом браузере нет распознавания речи. Прослушай фразу, произнеси вслух самостоятельно и переходи дальше.';
    $('dialogue-speaking-reveal').onclick=()=>{$('dialogue-speaking-translation').style.display='block';};
    $('dialogue-speaking-audio').onclick=()=>{stop();speak(line[0]);};
    record.onclick=()=>{
      if(speechRecognition){try{speechRecognition.stop();}catch(e){}speechRecognition=null;}
      const recognition=new Recognition();speechRecognition=recognition;
      recognition.lang='en-US';recognition.interimResults=false;recognition.maxAlternatives=3;
      record.disabled=true;record.textContent='Слушаю…';$('dialogue-speaking-result').textContent='Говори сейчас…';
      recognition.onresult=event=>{
        const heard=event.results[0][0].transcript;
        const expected=normalizeSpeech(line[0]).split(' ').filter(Boolean);
        const actual=normalizeSpeech(heard).split(' ').filter(Boolean);
        const matches=expected.filter(word=>actual.includes(word)).length;
        const ratio=expected.length?Math.round(matches/expected.length*100):0;
        $('dialogue-speaking-result').textContent='Распознано: “'+heard+'”. Совпадение слов: '+ratio+'%. Это ориентировочная проверка распознавания, не оценка акцента.';
      };
      recognition.onerror=event=>{
        const messages={'not-allowed':'Нет доступа к микрофону. Проверь разрешение браузера.','service-not-allowed':'Распознавание речи запрещено браузером.','no-speech':'Речь не услышана. Попробуй ещё раз.','audio-capture':'Микрофон не найден.'};
        $('dialogue-speaking-result').textContent=messages[event.error]||'Не удалось распознать речь: '+event.error+'.';
      };
      recognition.onend=()=>{if(speechRecognition!==recognition)return;speechRecognition=null;record.disabled=false;record.textContent='🎙 Повторить фразу';};
      try{recognition.start();}catch(e){record.disabled=false;record.textContent='🎙 Повторить фразу';$('dialogue-speaking-result').textContent='Не удалось запустить микрофон. Попробуй ещё раз.';}
    };
    $('dialogue-speaking-next').onclick=()=>{stop();speakingLine=(speakingLine+1)%dialogues[active].lines.length;renderSpeaking();};
  }
  function roleplayChoices(dialogueIndex,turnIndex){
    const lines=dialogues[dialogueIndex].lines,expected=lines[turnIndex*2+1],pool=[];
    dialogues.forEach((dialogue,index)=>{if(index===dialogueIndex)return;dialogue.lines.forEach(line=>{if(line[0]!==expected[0]&&!pool.some(item=>item[0]===line[0]))pool.push(line);});});
    const distractors=[];for(let offset=0;offset<pool.length&&distractors.length<2;offset++){const candidate=pool[(dialogueIndex*7+turnIndex*13+offset)%pool.length];if(candidate[0]!==expected[0]&&!distractors.some(item=>item[0]===candidate[0]))distractors.push(candidate);}
    return shuffleRoleplay([expected,...distractors]);
  }
  function shuffleRoleplay(items){const result=items.slice();for(let i=result.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[result[i],result[j]]=[result[j],result[i]];}return result;}
  function renderRoleplay(){
    const dialogue=dialogues[active],turn=roleplayIndex,context=dialogue.lines[turn*2];
    $('dialogue-roleplay-count').textContent='Ответ '+(turn+1)+' из 2'+(progress[active]?.roleplayBest!==undefined?' · Лучший результат: '+progress[active].roleplayBest+'/2':'');
    $('dialogue-roleplay-context').textContent=context[0];
    $('dialogue-roleplay-context-ru').textContent=context[1];
    $('dialogue-roleplay-context-ru').style.display='none';
    $('dialogue-roleplay-feedback').textContent='';
    $('dialogue-roleplay-translation').textContent='';
    $('dialogue-roleplay-speech').textContent='';
    $('dialogue-roleplay-options').innerHTML='';
    $('dialogue-roleplay-next').style.display='none';
    $('dialogue-roleplay-next').textContent=turn===1?'Завершить практику':'Следующий ответ →';
    roleplayAnswered=false;
    roleplayChoices(active,turn).forEach(choice=>{
      const button=document.createElement('button');button.type='button';button.className='secondary';button.style.cssText='height:auto;min-height:44px;text-align:left;padding:10px;';
      button.textContent=choice[0];button.addEventListener('click',()=>answerRoleplay(choice,button));$('dialogue-roleplay-options').appendChild(button);
    });
    $('dialogue-roleplay-context-audio').onclick=()=>{stop();speak(context[0]);};
    $('dialogue-roleplay-context-translation').onclick=()=>{$('dialogue-roleplay-context-ru').style.display='block';};
    $('dialogue-roleplay-next').onclick=()=>{stop();if($('dialogue-roleplay-next').textContent==='Повторить разговор'){roleplayIndex=0;roleplayScore=0;renderRoleplay();return;}if(roleplayIndex===1){finishRoleplay();return;}roleplayIndex++;renderRoleplay();};
  }
  function answerRoleplay(choice,button){
    if(roleplayAnswered)return;roleplayAnswered=true;
    const expected=dialogues[active].lines[roleplayIndex*2+1],correctAnswer=choice[0]===expected[0];
    if(correctAnswer)roleplayScore++;
    Array.from($('dialogue-roleplay-options').children).forEach(item=>{item.disabled=true;if(item.textContent===expected[0]){item.style.background='#16a34a';item.style.color='#fff';}});
    if(!correctAnswer){button.style.background='#dc2626';button.style.color='#fff';}
    $('dialogue-roleplay-feedback').textContent=correctAnswer?'✓ Хороший ответ!': 'Подходящий ответ: '+expected[0];
    $('dialogue-roleplay-translation').textContent=expected[1];
    $('dialogue-roleplay-speech').textContent='Теперь произнеси правильный ответ вслух. Можно сначала послушать образец.';
    $('dialogue-roleplay-audio').onclick=()=>{stop();speak(expected[0]);};
    const record=$('dialogue-roleplay-record'),Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
    record.disabled=!Recognition;record.textContent=Recognition?'🎙 Произнести ответ':'Микрофон недоступен';
    record.onclick=()=>{
      if(!Recognition)return;stop();
      const recognition=new Recognition();speechRecognition=recognition;recognition.lang='en-US';recognition.interimResults=false;recognition.maxAlternatives=1;
      record.disabled=true;record.textContent='Слушаю…';$('dialogue-roleplay-speech').textContent='Произнеси: '+expected[0];
      recognition.onresult=event=>{
        if(speechRecognition!==recognition)return;
        const heard=event.results?.[0]?.[0]?.transcript||'',expectedWords=normalizeSpeech(expected[0]).split(' ').filter(Boolean),heardWords=normalizeSpeech(heard).split(' ').filter(Boolean);
        const matches=expectedWords.filter(word=>heardWords.includes(word)).length,ratio=expectedWords.length?Math.round(matches/expectedWords.length*100):0;
        $('dialogue-roleplay-speech').textContent='Распознано: “'+heard+'”. Совпадение слов: '+ratio+'%. Это ориентир распознавания, а не оценка акцента.';
      };
      recognition.onerror=event=>{if(speechRecognition!==recognition)return;$('dialogue-roleplay-speech').textContent=event.error==='not-allowed'?'Нет доступа к микрофону. Разреши его в браузере.':'Не удалось распознать речь. Можно повторить самостоятельно.';};
      recognition.onend=()=>{if(speechRecognition!==recognition)return;speechRecognition=null;record.disabled=false;record.textContent='🎙 Повторить ответ';};
      try{recognition.start();}catch(error){if(speechRecognition===recognition)speechRecognition=null;record.disabled=false;record.textContent='🎙 Произнести ответ';$('dialogue-roleplay-speech').textContent='Не удалось запустить микрофон.';}
    };
    $('dialogue-roleplay-next').style.display='block';
  }
  function finishRoleplay(){
    const previous=progress[active]||{},best=Math.max(Number(previous.roleplayBest)||0,roleplayScore);
    progress[active]={...previous,roleplayBest:best,roleplayLast:roleplayScore,roleplayAt:new Date().toISOString()};
    save();
    $('dialogue-roleplay-count').textContent='Практика завершена · '+roleplayScore+' из 2';
    $('dialogue-roleplay-context').textContent=roleplayScore===2?'Отлично! Ты выбрал оба подходящих ответа.':'Хорошая попытка. Вернись к этой ситуации позже и попробуй снова.';
    $('dialogue-roleplay-context-ru').style.display='none';
    $('dialogue-roleplay-options').innerHTML='';
    $('dialogue-roleplay-feedback').textContent='Результат сохранён. Лучший результат: '+best+'/2.';
    $('dialogue-roleplay-translation').textContent='';
    $('dialogue-roleplay-speech').textContent='';
    $('dialogue-roleplay-next').textContent='Повторить разговор';$('dialogue-roleplay-next').style.display='block';
    window.FamilyEnglishStats?.record({type:'dialogue-roleplay',title:'Ответ собеседнику: '+dialogues[active].title,score:roleplayScore,total:2,passed:roleplayScore===2});
  }
  function openLesson(i){
    stop();active=i;questionIndex=0;correct=0;answered=false;resultShown=false;roleplayIndex=0;roleplayScore=0;
    $('dialogue-stage').style.display='block';$('dialogue-title').textContent=dialogues[i].title;$('dialogue-goal').textContent=dialogues[i].goal;
    renderVocabulary(dialogues[i].vocab||[]);speakingLine=0;renderSpeaking();renderRoleplay();
    $('dialogue-transcript').style.display='none';$('dialogue-play').textContent='🔊 Прослушать диалог';
    $('dialogue-play').onclick=playAll;
    $('dialogue-transcript-toggle').onclick=showTranscript;
    const lines=$('dialogue-lines');lines.innerHTML='';
    dialogues[i].lines.forEach((line,n)=>{
      const row=document.createElement('div');row.style.cssText='padding:10px 0;border-bottom:1px solid var(--border);display:flex;justify-content:space-between;gap:8px;align-items:center;';
      const content=document.createElement('div');const en=document.createElement('b');en.textContent=line[0];const ru=document.createElement('small');ru.textContent=line[1];ru.style.cssText='display:block;color:var(--muted);margin-top:3px;';content.append(en,ru);
      const audio=document.createElement('button');audio.type='button';audio.className='secondary small';audio.textContent='🔊';audio.addEventListener('click',()=>{stop();speak(line[0]);});
      row.append(content,audio);lines.appendChild(row);
    });
    $('dialogue-quiz').style.display='block';showQuestion();$('dialogue-stage').scrollIntoView({behavior:'smooth',block:'start'});
  }
  async function playAll(){
    if(playing){stop();return;}
    if(!('speechSynthesis'in window)){alert('Озвучивание не поддерживается этим браузером. Можно читать текст и пользоваться русским переводом.');return;}
    playing=true;$('dialogue-play').textContent='■ Остановить';
    for(const line of dialogues[active].lines){if(!playing)break;await speak(line[0]);}
    playing=false;$('dialogue-play').textContent='🔊 Прослушать диалог';
  }
  function showTranscript(){$('dialogue-transcript').style.display='block';$('dialogue-transcript-toggle').textContent='Текст и перевод показаны';}
  function showQuestion(){
    const q=dialogues[active].questions[questionIndex];answered=false;
    $('dialogue-qcount').textContent='Вопрос '+(questionIndex+1)+' из 3';$('dialogue-question').textContent=q[0];$('dialogue-feedback').textContent='';
    const box=$('dialogue-options');box.innerHTML='';
    q[1].forEach(option=>{const b=document.createElement('button');b.type='button';b.className='secondary';b.style.cssText='height:auto;min-height:42px;text-align:left;padding:10px;';b.textContent=option;b.addEventListener('click',()=>answer(option,b));box.appendChild(b);});
    $('dialogue-next').style.display='none';$('dialogue-next').textContent='Следующий вопрос';
  }
  function answer(option,button){
    if(answered)return;answered=true;const q=dialogues[active].questions[questionIndex],ok=option===q[2];if(ok)correct++;
    Array.from($('dialogue-options').children).forEach(b=>{b.disabled=true;if(b.textContent===q[2]){b.style.background='#16a34a';b.style.color='#fff';}});
    if(!ok){button.style.background='#dc2626';button.style.color='#fff';}
    $('dialogue-feedback').textContent=(ok?'✓ Верно. ':'✗ Правильный ответ: '+q[2]+'. ')+q[3];$('dialogue-next').style.display='block';
  }
  function finish(){
    resultShown=true;
    const passed=correct>=2;
    window.FamilyEnglishStats?.record({type:'dialogue-test',title:dialogues[active].title,score:correct,total:3,passed});$('dialogue-question').textContent='Результат: '+correct+' из 3';$('dialogue-options').innerHTML='';
    $('dialogue-feedback').textContent=passed?'Диалог пройден! Открыта следующая ситуация.':'Нужно правильно ответить минимум на 2 вопроса из 3. Прослушай диалог ещё раз и попробуй снова.';
    $('dialogue-next').textContent=passed?'К списку диалогов':'Повторить вопросы';$('dialogue-next').style.display='block';
    if(passed){progress[active]={done:true,score:correct,completedAt:new Date().toISOString()};save();render();}
  }
  function next(){if(questionIndex===2){finish();return;}questionIndex++;showQuestion();}
  document.addEventListener('DOMContentLoaded',render);
  window.addEventListener('family-english-progress',render);
  window.addEventListener('storage',render);
  if($('dialogue-list')){
    render();
    $('dialogue-next').addEventListener('click',()=>{
      // A failed attempt also sets resultShown; retry must take precedence.
      if($('dialogue-next').textContent==='Повторить вопросы'){questionIndex=0;correct=0;resultShown=false;showQuestion();return;}
      if(resultShown){$('dialogue-stage').style.display='none';return;}
      if(questionIndex===2){finish();return;}
      next();
    });
    $('dialogue-close').addEventListener('click',()=>{stop();$('dialogue-stage').style.display='none';});
  }
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
})();