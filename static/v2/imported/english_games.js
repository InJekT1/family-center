(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const KEY = 'familyCenterEnglishGames_v1';
  const WORD_FALLBACK = [
    ['hello','привет'],['family','семья'],['water','вода'],['house','дом'],
    ['book','книга'],['friend','друг'],['food','еда'],['work','работа'],
    ['school','школа'],['happy','счастливый'],['child','ребёнок'],['today','сегодня']
  ];
  const SENTENCES = [
    {ru:'Я дома.',correct:'I am at home.',options:['I am at home.','I at home am.','Am I home at?'],why:'В простом предложении порядок обычно такой: кто + действие + остальная часть.'},
    {ru:'У меня есть книга.',correct:'I have a book.',options:['I have a book.','I has a book.','Have I book a.'],why:'С I используем have. Перед одним исчисляемым предметом обычно нужен a/an.'},
    {ru:'Она любит музыку.',correct:'She likes music.',options:['She likes music.','She like music.','She is like music.'],why:'В Present Simple с he/she/it к смысловому глаголу обычно добавляется -s.'},
    {ru:'Мы не работаем сегодня.',correct:'We do not work today.',options:['We do not work today.','We does not work today.','We not do work today.'],why:'С we отрицание Present Simple строится с do not + начальная форма глагола.'},
    {ru:'Где находится станция?',correct:'Where is the station?',options:['Where is the station?','Where the station is?','Where does the station?'],why:'В вопросе с to be ставим is перед подлежащим.'},
    {ru:'Они живут в большом доме.',correct:'They live in a big house.',options:['They live in a big house.','They lives in a big house.','They living in big house.'],why:'С they используем начальную форму live.'},
    {ru:'Мне нужна помощь.',correct:'I need help.',options:['I need help.','I am need help.','I needs help.'],why:'Need здесь обычный смысловой глагол, поэтому am не нужен.'},
    {ru:'Ты говоришь по-английски?',correct:'Do you speak English?',options:['Do you speak English?','Are you speak English?','Does you speak English?'],why:'Вопрос Present Simple с you начинается с Do.'}
  ];
  const CODE = [
    {q:'In a program: x = 2; x = x + 3. What is x?',ru:'Переменной x сначала присвоили 2, затем прибавили 3.',opts:['5','23','3','2'],a:'5',why:'x + 3 означает сложить текущее значение x и число 3.'},
    {q:'What does the condition “age >= 18” mean?',ru:'Знак >= означает «больше или равно».',opts:['18 или больше','Только больше 18','Меньше 18','Равно 0'],a:'18 или больше',why:'Условие истинно для 18, 19, 20 и любых больших значений.'},
    {q:'A loop repeats an action 3 times. How many times does it run?',ru:'Loop — цикл, который повторяет действие.',opts:['3','2','1','Бесконечно'],a:'3',why:'Если задано ровно три повторения, действие выполнится три раза.'},
    {q:'If is a keyword for…',ru:'If — ключевое слово для проверки условия.',opts:['условия','переменной','комментария','звука'],a:'условия',why:'Конструкция if запускает блок кода, когда условие истинно.'},
    {q:'What is the result of 4 * 2?',ru:'Звёздочка * означает умножение.',opts:['8','6','42','2'],a:'8',why:'4 умножить на 2 равно 8.'},
    {q:'A variable stores…',ru:'Variable переводится как «переменная».',opts:['значение или данные','только картинку','только пароль','ошибку всегда'],a:'значение или данные',why:'Переменная — именованное место, где программа хранит значение.'}
  ];
  let mode='words',questions=[],index=0,score=0,answered=false,wrong=0;
  let record={played:0,bestWords:0,bestSentences:0,bestCode:0};
  try { record={...record,...JSON.parse(localStorage.getItem(KEY)||'{}')}; } catch(e) {}
  const shuffle = arr => arr.slice().sort(() => Math.random() - .5);
  function vocabulary(){
    const source=window.FamilyEnglishVocabulary?.words;
    const valid=Array.isArray(source)?source.filter(w=>w&&w.word&&w.translation):[];
    return valid.length>=4?valid:WORD_FALLBACK.map(([word,translation])=>({word,translation}));
  }
  function buildWords(){
    const bank=vocabulary();
    return shuffle(bank).slice(0,Math.min(10,bank.length)).map(item=>{
      const distractors=shuffle(bank.filter(x=>x.word!==item.word&&x.translation!==item.translation)).slice(0,3).map(x=>x.translation);
      return {prompt:item.word,correct:item.translation,options:shuffle([item.translation,...distractors]),why:item.hint?'Подсказка: '+item.hint:'Запомни слово и попробуй произнести его вслух.'};
    });
  }
  function build(){
    if(mode==='words')return buildWords();
    if(mode==='sentences')return shuffle(SENTENCES).slice(0,Math.min(8,SENTENCES.length)).map(x=>({prompt:x.ru,correct:x.correct,options:shuffle(x.options),why:x.why}));
    return shuffle(CODE).slice(0,Math.min(6,CODE.length)).map(x=>({prompt:x.q,correct:x.a,options:shuffle(x.opts),why:x.ru+' '+x.why}));
  }
  function updateRecord(){
    const bestKey=mode==='words'?'bestWords':mode==='sentences'?'bestSentences':'bestCode';
    record.played=(Number(record.played)||0)+1;
    record[bestKey]=Math.max(Number(record[bestKey])||0,score);
    try{localStorage.setItem(KEY,JSON.stringify(record));}catch(e){}
    const labels={words:'слова',sentences:'фразы',code:'английский + логика'};
    $('english-game-record').textContent='Игр сыграно: '+record.played+' · Лучший результат («'+labels[mode]+'»): '+record[bestKey]+' из '+questions.length;
    window.dispatchEvent(new CustomEvent('family-english-progress'));
    window.FamilyEnglishStats?.record?.({type:'game',title:'Игра: '+labels[mode],score,total:questions.length,passed:score>=Math.ceil(questions.length*.8)});
  }
  function start(){
    questions=build();index=0;score=0;wrong=0;answered=false;
    $('english-game-stage').hidden=false;$('english-game-summary').hidden=true;$('english-game-start').textContent='Начать заново';
    show();
  }
  function show(){
    const q=questions[index];if(!q){finish();return;}
    $('english-game-counter').textContent='Раунд '+(index+1)+' из '+questions.length;
    $('english-game-score').textContent=score+' очков';
    $('english-game-prompt').textContent=q.prompt;
    $('english-game-feedback').textContent='';
    $('english-game-next').hidden=true;
    const box=$('english-game-options');box.innerHTML='';
    q.options.forEach(option=>{
      const b=document.createElement('button');b.type='button';b.className='secondary';b.textContent=option;
      b.style.cssText='height:auto;min-height:44px;text-align:left;white-space:normal;';
      b.addEventListener('click',()=>answer(option,b));box.appendChild(b);
    });
  }
  function answer(value,button){
    if(answered)return;answered=true;
    const q=questions[index],correct=value===q.correct;
    if(correct)score++;else wrong++;
    $('english-game-score').textContent=score+' очков';
    Array.from($('english-game-options').children).forEach(b=>{b.disabled=true;if(b.textContent===q.correct)b.className='success';});
    if(!correct)button.className='danger';
    $('english-game-feedback').textContent=(correct?'Верно! ':'Пока ошибка. Правильный ответ: '+q.correct+'. ')+q.why;
    $('english-game-next').hidden=false;
    $('english-game-next').textContent=index===questions.length-1?'Завершить':'Следующий вопрос';
  }
  function finish(){
    $('english-game-stage').hidden=true;$('english-game-summary').hidden=false;
    const pct=Math.round(score/questions.length*100);
    $('english-game-summary').textContent='Результат: '+score+' из '+questions.length+' ('+pct+'%). '+(pct>=80?'Отлично! Знания закрепляются.':'Хорошая тренировка. Повтори ошибки и сыграй ещё раз.');
    updateRecord();
  }
  function setMode(next){
    mode=next;
    const labels={words:'Выбери правильный перевод английского слова.',sentences:'Прочитай предложение по-русски и выбери естественный вариант на английском.',code:'Решай простые задачи по логике и программированию, одновременно знакомясь с английскими командами.'};
    $('english-game-intro').textContent=labels[mode];
    ['words','sentences','code'].forEach(name=>{const b=$('english-game-mode-'+name);b.setAttribute('aria-pressed',String(name===mode));b.className=name===mode?'primary small':'secondary small';});
    $('english-game-stage').hidden=true;$('english-game-summary').hidden=true;
  }
  function init(){
    if(!$('english-games'))return;
    $('english-game-mode-words').addEventListener('click',()=>setMode('words'));
    $('english-game-mode-sentences').addEventListener('click',()=>setMode('sentences'));
    $('english-game-mode-code').addEventListener('click',()=>setMode('code'));
    $('english-game-start').addEventListener('click',start);
    $('english-game-next').addEventListener('click',()=>{index++;answered=false;if(index>=questions.length)finish();else show();});
    const best=Math.max(Number(record.bestWords)||0,Number(record.bestSentences)||0,Number(record.bestCode)||0);
    $('english-game-record').textContent='Игр сыграно: '+(Number(record.played)||0)+' · Лучший результат: '+best;
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();