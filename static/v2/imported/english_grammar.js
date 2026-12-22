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
      ['Выбери правильный порядок: «Когда она работает?»',['When does she work?','When she does work?','When do she works?'],'When does she work?','Does стоит перед подлежащим, основной глагол без -s.']]},
    {title:'9. There is / There are',goal:'Сказать, что где-то что-то есть.',theory:'There is используем с одним предметом: There is a book. There are — с несколькими: There are two books. Вопрос: Is there…? / Are there…? Отрицание: There is not / There are not.',examples:[['There is a table in the room.','В комнате есть стол.'],['There are two windows.','Есть два окна.'],['Is there a shop near here?','Здесь рядом есть магазин?']],audio:'There is a table. There are two windows. Is there a shop near here?',questions:[
      ['There ___ a cat in the garden.',['is','are','am'],'is','A cat — один предмет, используем is.'],
      ['There ___ three chairs.',['is','are','am'],'are','Three chairs — множественное число, используем are.'],
      ['Как спросить «Здесь есть банк?»',['Is there a bank here?','Are there a bank here?','There is a bank here?'],'Is there a bank here?','В вопросе Is ставим перед there.'],
      ['Как сказать «В комнате нет стола»?',['There is not a table in the room.','There are not a table in the room.','There not is a table.'],'There is not a table in the room.','Table — один предмет, поэтому there is not.'],
      ['Выбери правильный вариант:',['Are there two parks?','Is there two parks?','Are there a park?'],'Are there two parks?','Two parks — множественное число.']]},
    {title:'10. Can / Can not',goal:'Говорить о возможностях и просить о помощи.',theory:'Can означает «мочь / уметь». После can всегда идёт глагол без to и без окончания -s: I can swim. Отрицание — cannot или can’t. Вопрос: Can you…?',examples:[['I can drive.','Я умею водить.'],['She can speak English.','Она умеет говорить по-английски.'],['Can you help me?','Ты можешь мне помочь?']],audio:'I can drive. She can speak English. Can you help me?',questions:[
      ['He ___ swim.',['can','cans','is can'],'can','После he тоже используем can без окончания.'],
      ['Как сказать «Я не умею плавать»?',['I can’t swim.','I don’t can swim.','I can not to swim.'],'I can’t swim.','Can’t — отрицательная форма can.'],
      ['Как спросить «Ты можешь помочь?»',['Can you help?','Do you can help?','Can help you?'],'Can you help?','Вопрос начинается с Can.'],
      ['Выбери правильное предложение:',['She can cook.','She can cooks.','She cans cook.'],'She can cook.','После can глагол остаётся в начальной форме.'],
      ['Что означает “I can speak English”?',['Я умею говорить по-английски.','Я хочу говорить по-английски.','Я говорю сейчас.'],'Я умею говорить по-английски.','Can показывает способность или возможность.']]},
    {title:'11. Предлоги места и времени',goal:'Объяснять, где и когда что-то происходит.',theory:'In — внутри или в большой период: in the room, in July. On — на поверхности и с днями: on the table, on Monday. At — точка или точное время: at home, at seven. Under — под, next to — рядом.',examples:[['The keys are on the table.','Ключи на столе.'],['The cat is under the chair.','Кошка под стулом.'],['I work at seven.','Я работаю в семь.']],audio:'The keys are on the table. The cat is under the chair. I work at seven.',questions:[
      ['Ключи лежат ___ столе. The keys are ___ the table.',['on','in','at'],'on','On используем для поверхности.'],
      ['Кошка находится ___ стулом.',['under','on','at'],'under','Under означает «под».'],
      ['Как правильно: «в июле»?',['in July','on July','at July'],'in July','С месяцами используем in.'],
      ['Как правильно: «в понедельник»?',['on Monday','in Monday','at Monday'],'on Monday','С днями недели используем on.'],
      ['Как сказать «в семь часов»?',['at seven','on seven','in seven'],'at seven','С точным временем используем at.']]},
    {title:'12. Притяжательные слова',goal:'Говорить, кому принадлежит предмет.',theory:'My — мой, your — твой/ваш, his — его, her — её, its — его/её для предмета или животного, our — наш, their — их. Для имени человека можно добавить ’s: Anna’s bag — сумка Анны.',examples:[['This is my phone.','Это мой телефон.'],['Her name is Anna.','Её зовут Анна.'],['Tom’s car is red.','Машина Тома красная.']],audio:'This is my phone. Her name is Anna. Tom’s car is red.',questions:[
      ['Как сказать «моя семья»?',['my family','his family','their family'],'my family','My означает «мой / моя».'],
      ['Как сказать «его машина»?',['his car','her car','our car'],'his car','His означает «его».'],
      ['Как сказать «их дом»?',['their house','our house','your house'],'their house','Their означает «их».'],
      ['Кому принадлежит “Anna’s bag”?',['Анне','Тому','Мне'],'Анне','Окончание ’s показывает принадлежность человеку.'],
      ['Выбери правильное предложение:',['Her name is Kate.','She name is Kate.','Hers name is Kate.'],'Her name is Kate.','Перед существительным используем her.']]},

    {title:'13. Present Continuous: действия сейчас',goal:'Рассказать, что происходит в данный момент.',theory:'Present Continuous описывает действие, которое происходит сейчас или в текущий период. Формула: am/is/are + глагол-ing. I am reading. She is working. They are playing. Часто встречаются now и at the moment. Не добавляй -ing к am/is/are без самого смыслового глагола.',examples:[['I am learning English now.','Я сейчас учу английский.'],['She is cooking dinner.','Она готовит ужин.'],['They are playing outside.','Они играют на улице.']],audio:'I am learning English now. She is cooking dinner. They are playing outside.',questions:[
      ['I ___ reading now.',['am','is','are'],'am','С I используем am.'],
      ['He is ___ TV.',['watching','watch','watches'],'watching','После is нужен глагол с окончанием -ing.'],
      ['They ___ working at the moment.',['are','is','am'],'are','С they используем are.'],
      ['Выбери правильное предложение:',['She is sleeping.','She sleeping.','She are sleeping.'],'She is sleeping.','Формула: is + sleeping.'],
      ['Что означает “We are having dinner”?',['Мы сейчас ужинаем.','Мы обычно ужинаем.','Мы будем ужинать.'],'Мы сейчас ужинаем.','Present Continuous часто описывает действие в процессе.']]},
    {title:'14. Present Simple или Present Continuous',goal:'Отличать привычку от действия сейчас.',theory:'Present Simple — привычки, расписания и факты: I work every day. Present Continuous — действие сейчас: I am working now. Подсказки: usually, every day, often — часто Present Simple; now, right now, at the moment — Present Continuous. Смысл предложения важнее одного слова-подсказки.',examples:[['I usually walk to work.','Я обычно хожу на работу пешком.'],['I am walking now.','Я сейчас иду пешком.'],['She works in a bank, but today she is working at home.','Она работает в банке, но сегодня работает из дома.']],audio:'I usually walk to work. I am walking now. She works in a bank, but today she is working at home.',questions:[
      ['Every day: He ___ to work by bus.',['goes','is going','go'],'goes','Every day указывает на привычку: Present Simple.'],
      ['Look! The baby ___.',['is sleeping','sleeps','sleep'],'is sleeping','Look! показывает, что действие происходит сейчас.'],
      ['I usually ___ tea, but now I ___ coffee.',['drink / am drinking','am drinking / drink','drinks / drinking'],'drink / am drinking','Обычно — Present Simple; сейчас — Present Continuous.'],
      ['Выбери предложение о привычке:',['We play tennis on Sundays.','We are playing tennis now.','We playing tennis.'],'We play tennis on Sundays.','On Sundays описывает регулярное действие.'],
      ['Что означает “She is talking on the phone now”?',['Она сейчас разговаривает по телефону.','Она обычно разговаривает по телефону.','Она разговаривала по телефону.'],'Она сейчас разговаривает по телефону.','Is talking — действие в процессе сейчас.']]},
    {title:'15. Past Simple: was / were',goal:'Говорить, каким или где кто-то был в прошлом.',theory:'Прошедшая форма to be: I/he/she/it was; you/we/they were. Отрицание: was not (wasn’t), were not (weren’t). Вопрос: Was/Were + подлежащее? Не используй did вместе с was/were.',examples:[['I was tired yesterday.','Вчера я устал.'],['They were at home.','Они были дома.'],['Were you busy?','Ты был занят?']],audio:'I was tired yesterday. They were at home. Were you busy?',questions:[
      ['Yesterday I ___ at home.',['was','were','am'],'was','С I используем was.'],
      ['We ___ happy yesterday.',['were','was','are'],'were','С we используем were.'],
      ['Отрицание “he was not” — это:',['he wasn’t','he weren’t','he didn’t was'],'he wasn’t','Was not сокращается до wasn’t.'],
      ['Как спросить «Они были дома?»',['Were they at home?','Was they at home?','Did they were at home?'],'Were they at home?','Were ставим перед they.'],
      ['Выбери правильную фразу:',['She wasn’t at work.','She weren’t at work.','She didn’t was at work.'],'She wasn’t at work.','С she используется was/wasn’t.']]},
    {title:'16. Past Simple: правильные глаголы',goal:'Рассказать о завершённых действиях в прошлом.',theory:'Past Simple используется для завершённых действий в прошлом. У правильных глаголов обычно добавляем -ed: work → worked, play → played. Вопрос: Did + подлежащее + начальная форма? Отрицание: didn’t + начальная форма. После did/didn’t не ставь -ed.',examples:[['I watched a film yesterday.','Вчера я посмотрел фильм.'],['Did you work on Monday?','Ты работал в понедельник?'],['She didn’t call me.','Она мне не звонила.']],audio:'I watched a film yesterday. Did you work on Monday? She did not call me.',questions:[
      ['Yesterday we ___ football.',['played','play','playing'],'played','Завершённое действие в прошлом: played.'],
      ['Did she ___ you?',['call','called','calls'],'call','После did используем начальную форму.'],
      ['He didn’t ___ yesterday.',['work','worked','works'],'work','После didn’t глагол без -ed.'],
      ['Как спросить «Ты смотрел фильм?»',['Did you watch a film?','Did you watched a film?','Do you watched a film?'],'Did you watch a film?','Did + подлежащее + начальная форма.'],
      ['Выбери правильное предложение:',['They visited us last week.','They visit us last week.','They did visited us last week.'],'They visited us last week.','Last week — завершённое прошлое; visited.']]},
    {title:'17. Past Simple: неправильные глаголы',goal:'Использовать частые формы went, had, saw и did.',theory:'Некоторые частые глаголы не образуют Past Simple с -ed. Их формы нужно запоминать: go → went, have → had, see → saw, get → got, do → did. В вопросах и отрицаниях всё равно используем did/didn’t + начальную форму: Did you go? I didn’t see.',examples:[['I went to the park.','Я ходил в парк.'],['We had breakfast at home.','Мы позавтракали дома.'],['She didn’t see him.','Она его не видела.']],audio:'I went to the park. We had breakfast at home. Did you see him?',questions:[
      ['Past Simple от go:',['went','goed','gone'],'went','Go — неправильный глагол: went.'],
      ['Yesterday I ___ a good time.',['had','have','has'],'had','Have в Past Simple — had.'],
      ['Did you ___ the film?',['see','saw','seen'],'see','После did используем начальную форму see.'],
      ['We didn’t ___ to school.',['go','went','gone'],'go','После didn’t — начальная форма go.'],
      ['Выбери верное предложение:',['He got home late.','He get home late.','He did got home late.'],'He got home late.','Get в Past Simple — got.']]},
    {title:'18. Будущее: be going to и will',goal:'Говорить о планах и решениях.',theory:'Be going to часто описывает заранее задуманный план или намерение: I am going to study tonight. Will часто используется для решения в момент речи, обещания или прогноза: I will help you. Формы: I am going to; he is going to; they are going to. После will глагол без to и окончаний.',examples:[['I am going to visit my friend.','Я собираюсь навестить друга.'],['She is going to learn English.','Она собирается учить английский.'],['I will help you.','Я помогу тебе.']],audio:'I am going to visit my friend. She is going to learn English. I will help you.',questions:[
      ['План на завтра: I ___ visit my parents.',['am going to','is going to','going'],'am going to','С I используем am going to.'],
      ['She ___ learn English.',['is going to','are going to','am going to'],'is going to','С she используем is going to.'],
      ['После will нужен глагол:',['в начальной форме без to','с окончанием -s','с окончанием -ing'],'в начальной форме без to','Will + начальная форма: will help.'],
      ['Как сказать «Я помогу тебе»?',['I will help you.','I will to help you.','I am will help you.'],'I will help you.','После will не ставим to.'],
      ['Ты уже решил и планируешь поездку. Что подходит?',['I am going to travel next month.','I going travel next month.','I will to travel next month.'],'I am going to travel next month.','Going to подходит для заранее намеченного плана.']]}
  ];
  const KEY='familyCenterEnglishGrammarA1_v1';
  const $=id=>document.getElementById(id);
  let progress={};
  try{progress=JSON.parse(localStorage.getItem(KEY)||'{}')||{};}catch(e){progress={};}
  let active=0,questionIndex=0,correct=0,answered=false,resultShown=false;
  const REVIEW_KEY='familyCenterEnglishGrammarReview_v1';
  const readReview=()=>{try{const value=JSON.parse(localStorage.getItem(REVIEW_KEY)||'[]');return Array.isArray(value)?value.filter(x=>x&&x.id&&Array.isArray(x.question)):[];}catch(e){return [];}};
  let reviewItems=readReview(),sessionQuestions=[],sessionIds=[],sessionTitle='',sessionMode='lesson';
  const reviewIntervals=[1,3,7,14];
  function saveReview(){try{localStorage.setItem(REVIEW_KEY,JSON.stringify(reviewItems.slice(-120)));}catch(e){}renderReviewControls();window.dispatchEvent(new CustomEvent('family-english-progress'));}
  function renderReviewControls(){
    const count=$('grammar-review-count'),button=$('grammar-review-start'),mixed=$('grammar-mixed-start');
    const due=reviewItems.filter(item=>(item.dueAt||0)<=Date.now()).length;
    if(count)count.textContent='К повторению сейчас: '+due+' · всего ошибок: '+reviewItems.length;
    if(button){button.textContent='Повторить ошибки ('+due+')';button.disabled=!due;}
    if(mixed)mixed.disabled=!vocabularyDone();
  }
  function updateReview(id,q,ok){
    const index=reviewItems.findIndex(item=>item.id===id);
    if(!ok){
      const old=index>=0?reviewItems[index]:{id,question:q,title:sessionTitle,interval:0,streak:0,attempts:0};
      old.question=q;old.title=sessionTitle;old.interval=0;old.streak=0;old.attempts=(old.attempts||0)+1;old.dueAt=Date.now()+10*60*1000;old.updatedAt=new Date().toISOString();
      if(index>=0)reviewItems[index]=old;else reviewItems.push(old);
      saveReview();return;
    }
    if(index>=0){
      const item=reviewItems[index];item.streak=(item.streak||0)+1;
      const intervalIndex=Math.min(reviewIntervals.length-1,item.interval||0);
      item.dueAt=Date.now()+reviewIntervals[intervalIndex]*86400000;
      item.interval=Math.min(reviewIntervals.length-1,intervalIndex+1);item.updatedAt=new Date().toISOString();saveReview();
    }
  }
  function shuffle(items){const result=items.slice();for(let i=result.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[result[i],result[j]]=[result[j],result[i]];}return result;}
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
    ['Базовые слова','Описание и общение'],['Семья','Места и транспорт'],['Семья','Дом'],
    ['Семья','Дом','Работа'],['Работа','Каждый день','Еда'],['Работа','Покупки','Места и транспорт'],
    ['Дом','Еда','Покупки'],['Даты и время','Места и транспорт','Описание и общение'],
    ['Каждый день','Работа','Еда'],['Каждый день','Работа','Описание и общение'],
    ['Семья','Дом','Описание и общение'],['Работа','Каждый день','Места и транспорт'],
    ['Каждый день','Еда','Места и транспорт'],['Работа','Даты и время','Каждый день'],
    ['Работа','Места и транспорт','Описание и общение'],['Даты и время','Семья','Места и транспорт'],
    ['Каждый день','Еда','Семья'],['Даты и время','Работа','Места и транспорт']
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
    sessionMode='lesson';sessionTitle=lessons[i].title;sessionQuestions=lessons[i].questions;sessionIds=sessionQuestions.map((_,n)=>'lesson-'+i+'-'+n);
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
  function startSession(questions,ids,title,mode){
    if(!vocabularyDone()){alert('Сначала заверши тематический словарь A1.');return;}
    active=-1;questionIndex=0;correct=0;answered=false;resultShown=false;
    sessionQuestions=questions;sessionIds=ids;sessionTitle=title;sessionMode=mode;
    $('grammar-stage').style.display='block';$('grammar-stage-title').textContent=title;
    $('grammar-theory').textContent=mode==='mixed'?'Смешанная практика: выбери время по смыслу предложения. Внимательно ищи слова-маркеры и обстоятельства времени.':'Повторение вопросов, в которых раньше были ошибки. После каждого ответа будет короткое объяснение.';
    $('grammar-examples').innerHTML='';$('grammar-vocabulary').innerHTML='';$('grammar-audio').style.display='none';
    $('grammar-quiz').style.display='block';showQuestion();$('grammar-stage').scrollIntoView({behavior:'smooth',block:'start'});
  }
  function startReview(){
    const due=reviewItems.filter(item=>(item.dueAt||0)<=Date.now()).sort((a,b)=>(a.dueAt||0)-(b.dueAt||0)).slice(0,10);
    if(!due.length)return;
    startSession(due.map(x=>x.question),due.map(x=>x.id),'Повторение ошибок · грамматика','review');
  }
  function startMixed(){
    const pool=[];
    lessons.slice(12,18).forEach((lesson,lessonOffset)=>lesson.questions.forEach((question,index)=>pool.push({question,id:'mixed-'+(lessonOffset+12)+'-'+index})));
    const chosen=shuffle(pool).slice(0,12);
    startSession(chosen.map(x=>x.question),chosen.map(x=>x.id),'Смешанная тренировка времён A1','mixed');
  }
  function showQuestion(){
    const q=sessionQuestions[questionIndex];answered=false;
    $('grammar-qcount').textContent='Вопрос '+(questionIndex+1)+' из '+sessionQuestions.length;
    $('grammar-question').textContent=q[0];$('grammar-feedback').textContent='';
    const opts=$('grammar-options');opts.innerHTML='';
    q[1].forEach(option=>{
      const b=document.createElement('button');b.type='button';b.className='secondary';b.style.cssText='height:auto;min-height:44px;text-align:left;padding:10px;';
      b.textContent=option;b.addEventListener('click',()=>answer(option,b));opts.appendChild(b);
    });
    $('grammar-next').style.display='none';
    $('grammar-next').textContent='Следующий вопрос';
  }
  function answer(option,button){
    if(answered)return;answered=true;
    const q=sessionQuestions[questionIndex],ok=option===q[2];
    if(ok)correct++;
    updateReview(sessionIds[questionIndex],q,ok);
    Array.from($('grammar-options').children).forEach(b=>{b.disabled=true;if(b.textContent===q[2]){b.style.background='#16a34a';b.style.color='#fff';}});
    if(!ok){button.style.background='#dc2626';button.style.color='#fff';}
    $('grammar-feedback').textContent=(ok?'✓ Верно. ':'✗ Правильный ответ: '+q[2]+'. ')+q[3];
    $('grammar-next').style.display='block';
  }
  function finish(){
    resultShown=true;
    const total=sessionQuestions.length,passed=correct>=Math.ceil(total*.8);
    window.FamilyEnglishStats?.record({type:'grammar-test',title:sessionTitle,score:correct,total,passed});
    $('grammar-question').textContent='Результат: '+correct+' из '+total;
    $('grammar-options').innerHTML='';
    $('grammar-feedback').textContent=passed?(sessionMode==='lesson'?'Урок зачтён! Открыт следующий урок.':'Отлично! Повторение завершено.'):'Нужно не менее 80%. Разбери ошибки и попробуй ещё раз.';
    $('grammar-next').textContent=passed?'Завершить':'Повторить тест';
    $('grammar-next').style.display='block';
    if(passed&&sessionMode==='lesson'){progress[active]={done:true,score:correct,completedAt:new Date().toISOString()};save();render();}
  }
  function next(){
    if(questionIndex>=sessionQuestions.length-1){finish();return;}
    questionIndex++;showQuestion();
  }
  document.addEventListener('DOMContentLoaded',render);
  if($('grammar-list')){
    render();renderReviewControls();
    $('grammar-next').addEventListener('click',()=>{
      // A failed attempt also sets resultShown; handle its retry action first.
      if($('grammar-next').textContent==='Повторить тест'){questionIndex=0;correct=0;resultShown=false;showQuestion();return;}
      if(resultShown){$('grammar-quiz').style.display='none';$('grammar-stage').style.display='none';return;}
      if(questionIndex>=sessionQuestions.length-1){finish();return;}
      next();
    });
    $('grammar-close').addEventListener('click',()=>{$('grammar-stage').style.display='none';});
    $('grammar-review-start')?.addEventListener('click',startReview);
    $('grammar-mixed-start')?.addEventListener('click',startMixed);
    window.addEventListener('focus',renderReviewControls);
    document.addEventListener('visibilitychange',()=>{if(!document.hidden)renderReviewControls();});
  }
})();