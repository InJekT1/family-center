(() => {
  const app = document.getElementById("english-app");
  if (!app) return;
  const $ = (selector) => app.querySelector(selector);
  const storageKey = "fc-v2-english-progress-v2";
  const levels = ["A1","A2","B1","B2","C1","C2"];
  const alphabet = [
    ["A","эй","apple","яблоко"],["B","би","book","книга"],["C","си","cat","кот"],["D","ди","dog","собака"],
    ["E","и","egg","яйцо"],["F","эф","fish","рыба"],["G","джи","girl","девочка"],["H","эйч","house","дом"],
    ["I","ай","ice","лёд"],["J","джей","juice","сок"],["K","кей","key","ключ"],["L","эл","lion","лев"],
    ["M","эм","mother","мама"],["N","эн","name","имя"],["O","оу","orange","апельсин"],["P","пи","pen","ручка"],
    ["Q","кью","queen","королева"],["R","ар","red","красный"],["S","эс","sun","солнце"],["T","ти","tree","дерево"],
    ["U","ю","umbrella","зонт"],["V","ви","van","фургон"],["W","дабл-ю","water","вода"],["X","экс","box","коробка"],
    ["Y","уай","yellow","жёлтый"],["Z","зэд","zebra","зебра"]
  ].map(([letter,pronunciation,example,translation],i)=>({id:100+i,en:letter,ru:"Буква "+letter,pronunciation,example:example+" — "+translation,level:"A1"}));
  const words = [
    ["hello","привет","хэлоу","Hello, Anna!"],["goodbye","до свидания","гудбай","Goodbye, see you!"],
    ["please","пожалуйста","плиз","Please help me."],["thank you","спасибо","сэнк ю","Thank you very much."],
    ["yes","да","йес","Yes, I understand."],["no","нет","ноу","No, thank you."],
    ["water","вода","уотэр","I drink water."],["food","еда","фуд","The food is good."],
    ["home","дом","хоум","This is my home."],["family","семья","фэмили","My family is here."],
    ["mother","мама","мазэр","My mother is kind."],["father","папа","фазэр","My father is at home."],
    ["child","ребёнок","чайлд","The child is happy."],["book","книга","бук","I read a book."],
    ["friend","друг","фрэнд","She is my friend."],["work","работа","уорк","I go to work."],
    ["school","школа","скул","The school is big."],["house","дом","хаус","Our house is warm."],
    ["car","машина","кар","This is our car."],["today","сегодня","тудэй","Today is Monday."],
    ["tomorrow","завтра","тумороу","See you tomorrow."],["beautiful","красивый","бьютифул","A beautiful day."],
    ["because","потому что","бикоз","I smile because I am happy."],["usually","обычно","южуэли","I usually walk."],
    ["although","хотя","олзоу","Although it rains, we go."],["environment","окружающая среда","инвайронмент","We protect the environment."],
    ["achievement","достижение","эчивмент","It was a great achievement."],["reliable","надёжный","рилайэбл","This source is reliable."]
  ].map(([en,ru,pronunciation,example],i)=>({id:i,en,ru,pronunciation,example,level:i<22?"A1":i<24?"A2":"B1"}));
  const questions = [
    ["A1","Choose the correct word: «яблоко»",["apple","apply","April"],0],
    ["A1","Complete: I ___ a student.",["am","is","are"],0],
    ["A1","What is the plural of «book»?",["books","bookes","book"],0],
    ["A1","Choose the opposite of «big».",["small","long","high"],0],
    ["A2","She ___ to work every day.",["go","goes","going"],1],
    ["A2","We have lived here ___ 2020.",["for","since","from"],1],
    ["A2","Choose the correct question.",["Where you live?","Where do you live?","Where does you live?"],1],
    ["A2","I was tired, ___ I went to bed early.",["so","because","although"],0],
    ["B1","If I ___ more time, I would travel.",["have","had","will have"],1],
    ["B1","She said she ___ busy.",["is","was","be"],1],
    ["B1","The report ___ yesterday.",["was written","wrote","has write"],0],
    ["B1","I look forward to ___ you.",["see","seeing","saw"],1],
    ["B2","Hardly ___ arrived when it started raining.",["we had","had we","we have"],1],
    ["B2","The proposal was rejected, ___ surprised nobody.",["that","what","which"],2],
    ["B2","You ___ have told me earlier; I could have helped.",["should","must","can"],0],
    ["B2","Choose the closest meaning to «meticulous».",["careless","very careful","quick"],1],
    ["C1","The findings are broadly ___ with previous research.",["consistent","consisting","consisted"],0],
    ["C1","Were it not for her help, we ___ failed.",["would have","will have","had"],0],
    ["C1","His argument is persuasive, albeit somewhat ___.",["flawed","flaw","flawing"],0],
    ["C1","Choose the best synonym for «ubiquitous».",["rare","found everywhere","temporary"],1],
    ["C2","The wording was deliberately ___, allowing two interpretations.",["equivocal","equivalent","equitable"],0],
    ["C2","Her response was so ___ that it revealed nothing.",["circumspect","candid","explicit"],0],
    ["C2","Choose the correct phrase.",["a foregone conclusion","a forgone conclude","a forego conclusion"],0],
    ["C2","«To gainsay» most nearly means:",["to deny or contradict","to praise","to postpone"],0]
  ];
  let state = {level:null,mode:"level",known:[],favorites:[],lessons:0,correct:0,answered:0,placement:null};
  try {
    const saved=JSON.parse(localStorage.getItem(storageKey)||"null");
    if(saved&&typeof saved==="object"){
      state={...state,...saved};
      state.level=levels.includes(state.level)?state.level:null;
      state.known=Array.isArray(state.known)?state.known.filter(Number.isInteger):[];
      state.favorites=Array.isArray(state.favorites)?state.favorites.filter(Number.isInteger):[];
    }
  } catch (_) {}
  const persist=()=>{try{localStorage.setItem(storageKey,JSON.stringify(state));}catch(_){}; updateStats();};
  const speak=(value)=>{if(!("speechSynthesis" in window))return; speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(value);u.lang="en-US";u.rate=.82;speechSynthesis.speak(u);};
  const showView=(name)=>{app.querySelectorAll("[data-english-view]").forEach(v=>v.hidden=v.dataset.englishView!==name);app.querySelectorAll("[data-english-tab]").forEach(b=>{if(b.dataset.englishTab===name)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current");});};
  const updateLevel=()=>{$("#english-current-level").textContent=state.level?"Уровень "+state.level:"Английский";$("#english-level-badge").textContent=state.level||"Не начат";};
  const updateStats=()=>{const accuracy=state.answered?Math.round(state.correct/state.answered*100)+"%":"—";$("#english-stat-words").textContent=state.known.length;$("#english-stat-accuracy").textContent=accuracy;$("#english-stat-lessons").textContent=state.lessons;$("#english-stat-level").textContent=state.level||"—";$("#english-words-count").textContent=state.known.length+" изучено · "+state.favorites.length+" в избранном";$("#english-stat-note").textContent=state.placement?"Входной тест: "+state.placement.score+" из 24, ориентир "+state.placement.level+".":"Уровень можно определить тестом или выбрать вручную.";updateLevel();};
  const setLevel=(level,mode="level")=>{state.level=levels.includes(level)?level:"A1";state.mode=mode;persist();$("#english-onboarding").hidden=true;$("#english-placement").hidden=true;$("#english-placement-result").hidden=true;$("#english-lesson").hidden=false;lessonIndex=0;renderLesson();};
  let lessonIndex=0,wordIndex=0,gameIndex=0,placementIndex=0,placementScore=0,placementCorrectByLevel={},selectedAnswer=null;
  const lessonWords=()=>{const list=words.filter(w=>levels.indexOf(w.level)<=levels.indexOf(state.level||"A1"));return state.level==="A1"&&state.mode==="zero"?alphabet.concat(list):list;};
  const renderLesson=()=>{const list=lessonWords();if(!list.length)return;lessonIndex%=list.length;const w=list[lessonIndex];$("#english-lesson-level").textContent=(state.level||"A1")+" · Урок "+(Math.floor(lessonIndex/10)+1);$("#english-lesson-progress").textContent=state.known.length+" из "+list.length;$("#english-lesson-bar").style.width=Math.min(100,state.known.length/list.length*100)+"%";$("#english-lesson-term").textContent=w.en;$("#english-lesson-translation").textContent=w.ru;$("#english-lesson-pronunciation").textContent=w.pronunciation;$("#english-lesson-example").textContent=w.example;$("#english-lesson-feedback").textContent="";};
  const renderWord=()=>{const pool=words.filter(w=>levels.indexOf(w.level)<=levels.indexOf(state.level||"A1"));const w=pool[wordIndex%pool.length];$("#english-word-term").textContent=w.en;$("#english-word-translation").textContent=w.ru;$("#english-word-pronunciation").textContent=w.pronunciation;$("#english-word-favorite").textContent=state.favorites.includes(w.id)?"★ В избранном":"☆ В избранное";};
  const renderGame=()=>{const pool=words.filter(w=>levels.indexOf(w.level)<=levels.indexOf(state.level||"A1"));const w=pool[(gameIndex*7+3)%pool.length];$("#english-game-term").textContent=w.en;$("#english-game-feedback").textContent="";const choices=[w,pool[(gameIndex+4)%pool.length],pool[(gameIndex+9)%pool.length]].sort((a,b)=>a.ru.localeCompare(b.ru));const area=$("#english-game-answers");area.replaceChildren();choices.forEach(choice=>{const btn=document.createElement("button");btn.type="button";btn.className="fc-small-button";btn.textContent=choice.ru;btn.addEventListener("click",()=>{area.querySelectorAll("button").forEach(x=>x.disabled=true);state.answered++;if(choice.id===w.id){state.correct++;$("#english-game-feedback").textContent="Верно! Отличная работа.";if(!state.known.includes(w.id))state.known.push(w.id);}else{$("#english-game-feedback").textContent="Почти. Правильный ответ: "+w.ru+".";}persist();});area.append(btn);});};
  const finishPlacement=()=>{const score=placementScore;let level="A1";for(const candidate of levels){if((placementCorrectByLevel[candidate]||0)>=2)level=candidate;else break;}state.placement={score,level};state.level=level;persist();$("#english-placement").hidden=true;$("#english-placement-result").hidden=false;$("#english-result-title").textContent="Предварительный уровень "+level;$("#english-result-description").textContent="Результат "+score+" из 24. Это ориентировочная оценка по короткому тесту, а не официальный экзамен. Начните с этого уровня — его можно изменить в любой момент.";};
  const renderQuestion=()=>{const q=questions[placementIndex];selectedAnswer=null;$("#english-test-progress").textContent="Вопрос "+(placementIndex+1)+" из "+questions.length+" · "+q[0];$("#english-test-bar").style.width=(placementIndex/questions.length*100)+"%";$("#english-question").textContent=q[1];$("#english-test-feedback").textContent="";$("#english-test-next").hidden=true;const area=$("#english-answers");area.replaceChildren();q[2].forEach((answer,i)=>{const btn=document.createElement("button");btn.type="button";btn.className="fc-english-answer";btn.textContent=answer;btn.addEventListener("click",()=>{if(selectedAnswer!==null)return;selectedAnswer=i;area.querySelectorAll("button").forEach(x=>x.disabled=true);state.answered++;if(i===q[3]){placementScore++;state.correct++;placementCorrectByLevel[q[0]]=(placementCorrectByLevel[q[0]]||0)+1;}persist();$("#english-test-feedback").textContent=i===q[3]?"Верно.":"Правильный ответ: "+q[2][q[3]]+".";$("#english-test-next").hidden=false;});area.append(btn);});};
  $("#english-open").addEventListener("click",()=>{app.hidden=false;document.getElementById("english-card").hidden=true;showView("learn");$("#english-onboarding").hidden=!!state.level;$("#english-lesson").hidden=!state.level;$("#english-placement").hidden=true;$("#english-placement-result").hidden=true;updateStats();if(state.level)renderLesson();});
  $("#english-close").addEventListener("click",()=>{app.hidden=true;document.getElementById("english-card").hidden=false;});
  document.querySelectorAll("[data-section-target]").forEach(button=>button.addEventListener("click",()=>{if(button.dataset.sectionTarget!=="development")app.hidden=true;}));
  app.querySelectorAll("[data-english-tab]").forEach(btn=>btn.addEventListener("click",()=>{showView(btn.dataset.englishTab);if(btn.dataset.englishTab==="words")renderWord();if(btn.dataset.englishTab==="games")renderGame();updateStats();}));
  $("#english-start-zero").addEventListener("click",()=>setLevel("A1","zero"));
  $("#english-start-test").addEventListener("click",()=>{placementIndex=0;placementScore=0;placementCorrectByLevel={};$("#english-onboarding").hidden=true;$("#english-placement").hidden=false;renderQuestion();});
  $("#english-test-cancel").addEventListener("click",()=>{$("#english-placement").hidden=true;$("#english-onboarding").hidden=false;});
  $("#english-test-next").addEventListener("click",()=>{placementIndex++;if(placementIndex>=questions.length)finishPlacement();else renderQuestion();});
  $("#english-result-start").addEventListener("click",()=>setLevel(state.level||"A1","placement"));
  $("#english-set-level").addEventListener("click",()=>setLevel($("#english-manual-level").value));
  $("#english-change-level").addEventListener("click",()=>{state.level=null;state.mode="level";persist();showView("learn");$("#english-lesson").hidden=true;$("#english-onboarding").hidden=false;});
  $("#english-lesson-speak").addEventListener("click",()=>speak(lessonWords()[lessonIndex%lessonWords().length].en));
  $("#english-lesson-known").addEventListener("click",()=>{const w=lessonWords()[lessonIndex%lessonWords().length];if(!state.known.includes(w.id))state.known.push(w.id);state.lessons++;persist();lessonIndex++;renderLesson();$("#english-lesson-feedback").textContent="Сохранено в изученные слова.";});
  $("#english-lesson-again").addEventListener("click",()=>speak(lessonWords()[lessonIndex%lessonWords().length].en));
  $("#english-words-next").addEventListener("click",()=>{wordIndex++;renderWord();});
  $("#english-word-speak").addEventListener("click",()=>speak(words.find(w=>w.en===$("#english-word-term").textContent)?.en||""));
  $("#english-word-known").addEventListener("click",()=>{const w=words.find(x=>x.en===$("#english-word-term").textContent);if(w&&!state.known.includes(w.id))state.known.push(w.id);persist();$("#english-word-feedback").textContent="Слово добавлено в изученные.";});
  $("#english-word-favorite").addEventListener("click",()=>{const w=words.find(x=>x.en===$("#english-word-term").textContent);if(!w)return;state.favorites=state.favorites.includes(w.id)?state.favorites.filter(x=>x!==w.id):[...state.favorites,w.id];persist();renderWord();});
  $("#english-game-speak").addEventListener("click",()=>speak($("#english-game-term").textContent));
  $("#english-game-next").addEventListener("click",()=>{gameIndex++;renderGame();});
  updateStats();
})();
