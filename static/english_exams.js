(() => {
  'use strict';
  const KEY='familyCenterEnglishExams_v1';
  const $=id=>document.getElementById(id);
  const read=k=>{try{return JSON.parse(localStorage.getItem(k)||'{}')||{};}catch(e){return {};}};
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
      ['Словарь','Как переводится usually?',['обычно','никогда','вчера','сейчас'],'обычно','Usually означает «обычно».'],
      ['Словарь','Выбери перевод expensive.',['дорогой','дешёвый','быстрый','вкусный'],'дорогой','Expensive — дорогой.'],
      ['Словарь','Что означает between?',['между','за','перед','внутри'],'между','Between — между двумя объектами.'],
      ['Словарь','Как сказать «завтрак»?',['breakfast','dinner','lunch','snack'],'breakfast','Breakfast — завтрак.'],
      ['Словарь','Выбери правильный перевод appointment.',['встреча по записи','покупка','остановка','праздник'],'встреча по записи','Appointment — назначенная встреча или приём.'],
      ['Грамматика','She ___ a teacher.',['is','are','am','be'],'is','С she используется is.'],
      ['Грамматика','They ___ to work every day.',['go','goes','going','is go'],'go','С they в Present Simple используем начальную форму глагола.'],
      ['Грамматика','___ he like coffee?',['Does','Do','Is','Are'],'Does','С he в вопросе Present Simple используется Does.'],
      ['Грамматика','I ___ watching TV now.',['am','is','are','be'],'am','С I используется am: I am watching.'],
      ['Грамматика','There ___ two apples on the table.',['are','is','am','be'],'are','С множественным числом используется are.'],
      ['Грамматика','Выбери правильный артикль: ___ apple.',['an','a','thee','no'],'an','Перед гласным звуком в исчисляемом единственном числе — an.'],
      ['Грамматика','Как правильно сказать «У неё нет машины»?',['She doesn’t have a car.','She don’t has a car.','She isn’t have a car.','She not have car.'],'She doesn’t have a car.','После doesn’t глагол ставится в начальную форму have.'],
      ['Чтение','Прочитай: Anna gets up at seven and has breakfast at half past seven. Во сколько Анна завтракает?',['В половине восьмого','В семь','В восемь','В половине шестого'],'В половине восьмого','Half past seven — 7:30.'],
      ['Чтение','Прочитай: Mark works in a hospital. He helps sick people. Где работает Марк?',['В больнице','В школе','В магазине','В банке'],'В больнице','Hospital — больница.'],
      ['Чтение','Прочитай: We wanted to walk, but it was raining, so we stayed at home. Почему они остались дома?',['Шёл дождь','Они устали','Было поздно','Они работали'],'Шёл дождь','It was raining — шёл дождь.'],
      ['Диалог','At a café: “Would you like tea or coffee?” — Какой ответ подходит, если ты хочешь чай?',['Tea, please.','I am tea.','Yes, I like yesterday.','At home, thanks.'],'Tea, please.','Tea, please — Чай, пожалуйста.'],
      ['Диалог','В магазине продавец спрашивает “Can I help you?” Как ответить «Да, я ищу молоко»?',['Yes, I’m looking for milk.','Yes, I am milk.','No, I look yesterday.','I have  milk?'],'Yes, I’m looking for milk.','I’m looking for… — Я ищу…'],
      ['Диалог','Как вежливо спросить дорогу?',['Excuse me, how can I get to the station?','Give me station now.','Where you station are?','I station go.'],'Excuse me, how can I get to the station?','Excuse me — вежливое начало вопроса.'],
      ['Диалог','A: “What time does the shop close?” B: “...” Выбери ответ о времени закрытия.',['It closes at six.','It is next to the bank.','I like this shop.','Yes, I am.'],'It closes at six.','Вопрос What time…? спрашивает о времени.'],
      ['Практика','Выбери естественный ответ: “I’m sorry I’m late.”',['That’s OK.','I am late too yesterday.','You are welcome for food.','Good morning tomorrow.'],'That’s OK.','That’s OK — ничего страшного.']
    ]
  };
  let level=null,questions=[],index=0,score=0,answered=false;
  function progress(){
    const a0=countDone('familyCenterEnglishA0_v1',7)&&countDone('familyCenterEnglishReading_v1',5);
    const a1=countDone('familyCenterEnglishUnitsA1_v1',11)&&countDone('familyCenterEnglishGrammarA1_v1',8)&&countDone('familyCenterEnglishDialogsA1_v1',6);
    const state=read(KEY),passedA0=(state.a0||[]).some(x=>x.passed);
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
      {id:'a0',name:'Экзамен A0 · Основы',ready:p.a0,detail:'Алфавит, звуки, чтение и первые фразы · 15 вопросов'},
      {id:'a1',name:'Экзамен A1 · Начальный уровень',ready:p.a0&&p.passedA0&&p.a1,detail:'Словарь, грамматика, чтение и диалоги · 20 вопросов'}
    ];
    levels.forEach(item=>{
      const row=document.createElement('div');row.style.cssText='border:1px solid var(--border);border-radius:10px;padding:10px;display:grid;gap:7px;';
      const title=document.createElement('b');title.textContent=item.name;
      const detail=document.createElement('small');detail.style.cssText='color:var(--muted);';detail.textContent=item.detail;
      const state=document.createElement('small');state.style.cssText='color:var(--muted);';
      state.textContent=item.ready?(item.id==='a1'?'Доступен: пройдены темы курса и зачтён A0':'Доступен: пройдены алфавит и чтение'):(item.id==='a0'?'Сначала заверши 7 уроков алфавита и 5 уроков чтения':'Для доступа нужны пройденные темы A1 и зачтённый экзамен A0');
      const btn=document.createElement('button');btn.type='button';btn.className='primary';btn.disabled=!item.ready;btn.textContent=item.ready?'Начать экзамен':'Пока закрыт';btn.onclick=()=>start(item.id);
      row.append(title,detail,state,btn);box.appendChild(row);
    });
    historyText();
  }
  function start(id){
    level=id;questions=bank[id].slice().sort(()=>Math.random()-.5);index=0;score=0;answered=false;
    $('english-exam-stage').style.display='block';$('english-exam-title').textContent=id==='a0'?'Экзамен A0 · Основы':'Экзамен A1 · Начальный уровень';
    $('english-exam-next').style.display='none';showQuestion();$('english-exam-stage').scrollIntoView({behavior:'smooth',block:'start'});
  }
  function showQuestion(){
    answered=false;const q=questions[index];
    $('english-exam-progress').textContent='Вопрос '+(index+1)+' из '+questions.length;
    $('english-exam-bar').style.width=Math.round(index/questions.length*100)+'%';
    $('english-exam-category').textContent=q[0];$('english-exam-question').textContent=q[1];$('english-exam-feedback').textContent='';
    $('english-exam-next').style.display='none';$('english-exam-next').textContent=index===questions.length-1?'Завершить экзамен':'Следующий вопрос';
    const box=$('english-exam-options');box.innerHTML='';
    q[2].slice().sort(()=>Math.random()-.5).forEach(option=>{
      const b=document.createElement('button');b.type='button';b.className='secondary';b.style.cssText='height:auto;min-height:44px;text-align:left;padding:10px;';b.textContent=option;
      b.onclick=()=>answer(option,b);box.appendChild(b);
    });
  }
  function answer(option,button){
    if(answered)return;answered=true;const q=questions[index],correct=option===q[3];if(correct)score++;
    Array.from($('english-exam-options').children).forEach(b=>{b.disabled=true;if(b.textContent===q[3]){b.style.background='#16a34a';b.style.color='#fff';}});
    if(!correct){button.style.background='#dc2626';button.style.color='#fff';}
    $('english-exam-feedback').textContent=(correct?'✓ Верно. ':'✗ Правильный ответ: '+q[3]+'. ')+q[4];
    $('english-exam-next').style.display='block';
  }
  function finish(){
    const total=questions.length,percent=Math.round(score/total*100),passed=percent>=80,at=new Date().toISOString();
    const state=read(KEY);state[level]=state[level]||[];state[level].push({score,total,percent,passed,at});state[level]=state[level].slice(-20);save(state);
    window.FamilyEnglishStats?.record({type:level+'-test',title:level==='a0'?'Итоговый экзамен A0':'Итоговый экзамен A1',score,total,passed});
    $('english-exam-progress').textContent='Экзамен завершён';
    $('english-exam-bar').style.width='100%';
    $('english-exam-category').textContent=passed?'ЭКЗАМЕН ЗАЧТЁН':'НУЖНА ЕЩЁ ОДНА ПОПЫТКА';
    $('english-exam-question').textContent=score+' из '+total+' правильных ответов · '+percent+'%';
    $('english-exam-options').innerHTML='';
    $('english-exam-feedback').textContent=passed?(level==='a0'?'Отлично! Основы английского подтверждены. Теперь после завершения курса A1 будет доступен следующий экзамен.':'Поздравляю! Ты успешно прошёл итоговый экзамен A1.'):'Для зачёта нужно не менее 80%. Посмотри темы, в которых были ошибки, и попробуй снова.';
    $('english-exam-next').style.display='none';renderLevels();
    window.dispatchEvent(new Event('family-english-progress'));
  }
  $('english-exam-next')?.addEventListener('click',()=>{if(index===questions.length-1){finish();return;}index++;showQuestion();});
  $('english-exam-close')?.addEventListener('click',()=>{$('english-exam-stage').style.display='none';renderLevels();});
  document.addEventListener('DOMContentLoaded',renderLevels);
  window.addEventListener('storage',renderLevels);
  window.addEventListener('family-english-progress',renderLevels);
  renderLevels();
  window.FamilyEnglishExams={refresh:renderLevels};
})();
