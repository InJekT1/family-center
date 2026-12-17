(() => {
  'use strict';
  const KEY='familyCenterEnglishDailyPlan_v1';
  const $=id=>document.getElementById(id);
  const localDate=()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');};
  const read=k=>{try{return JSON.parse(localStorage.getItem(k)||'{}')||{};}catch(e){return {};}};
  const count=(obj,n)=>Array.from({length:n},(_,i)=>i).filter(i=>obj[i]&&obj[i].done).length;
  const stages=()=>{
    const a=read('familyCenterEnglishA0_v1'),r=read('familyCenterEnglishReading_v1'),f=read('familyCenterEnglishFoundationsA0_v1'),u=read('familyCenterEnglishUnitsA1_v1'),g=read('familyCenterEnglishGrammarA1_v1'),d=read('familyCenterEnglishDialogsA1_v1');
    return [
      {done:count(a,7),total:7,title:'Алфавит и названия букв',target:'english-course',detail:'Выучи и проговори буквы с аудио.'},
      {done:count(r,12),total:12,title:'Звуки и чтение',target:'english-reading-course',detail:'Разбери звуки и прочитай короткие слова.'},
      {done:count(f,10),total:10,title:'Первые фразы и общение A0',target:'english-foundations-a0',detail:'Научись знакомиться, задавать вопросы и строить первые предложения.'},
      {done:count(u,11),total:11,title:'Тематический словарь A1',target:'english-vocabulary-units',detail:'Изучи слова текущей темы и пройди мини-тест.'},
      {done:count(g,18),total:18,title:'Грамматика A1',target:'english-grammar-a1',detail:'Разбери правило и выполни упражнения.'},
      {done:count(d,10),total:10,title:'Диалоги и аудирование',target:'english-dialogues-a1',detail:'Послушай диалог, ответь на вопросы и повтори фразы.'}
    ];
  };
  function tasksForToday(){
    const s=stages(),next=s.find(x=>x.done<x.total)||s[s.length-1];
    const grammarReview=read('familyCenterEnglishGrammarReview_v1');
    const grammarDue=Array.isArray(grammarReview)?grammarReview.filter(item=>item&&Number(item.dueAt)<=Date.now()).length:0;
    const wordReview=read('familyCenterEnglishWordReview_v1');
    const legacyWordDue=Array.isArray(wordReview)?wordReview.filter(item=>item&&Number(item.dueAt)<=Date.now()).length:0;
    const wordDue=window.FamilyEnglishVocabulary?.getDueCount?.()??legacyWordDue;
    const a2WordReview=read('familyCenterEnglishA2WordReview_v1'),a2WordItems=Array.isArray(a2WordReview.items)?a2WordReview.items:[],a2WordDue=Math.max(0,(window.FamilyEnglishWordRegistry?.uniqueCount('a2')||0)-a2WordItems.length)+a2WordItems.filter(item=>item&&Number(item.dueAt)<=Date.now()).length;
    const a2MistakeState=read('familyCenterEnglishA2Mistakes_v1');
    const a2RoleplayMistakes=read('familyCenterEnglishA2RoleplayMistakes_v1');
    const a2PronunciationState=read('familyCenterEnglishA2Pronunciation_v1'),a2PronunciationDone=Object.keys(a2PronunciationState).filter(k=>a2PronunciationState[k]?.attempts>0).length;
    const a2SoundMistakes=read('familyCenterEnglishA2SoundMistakes_v1'),a2SoundMistakeCount=Array.isArray(a2SoundMistakes.items)?a2SoundMistakes.items.length:0;
    const a2Mistakes=(Array.isArray(a2RoleplayMistakes.items)?a2RoleplayMistakes.items.length:0)+(Array.isArray(a2MistakeState.items)?a2MistakeState.items.length:0)+((Array.isArray(read('familyCenterEnglishA2WritingMistakes_v1').items)?read('familyCenterEnglishA2WritingMistakes_v1').items.length:0))+((Array.isArray(read('familyCenterEnglishA2OpenMistakes_v1').items)?read('familyCenterEnglishA2OpenMistakes_v1').items.length:0))+((Array.isArray(read('familyCenterEnglishA2ListeningMistakes_v1').items)?read('familyCenterEnglishA2ListeningMistakes_v1').items.length:0));
    const foundationsDone=s[2].done===s[2].total,vocabDone=s[3].done===s[3].total,grammarDone=s[4].done===s[4].total;
    const a1Exam=(read('familyCenterEnglishExams_v1').a1||[]).some(x=>x.passed);
    const a2State=read('familyCenterEnglishA2_v1'),a2Progress=a2State.progress||{};
    const a2RequiredKeys=[...Array.from({length:8},(_,i)=>'g'+i),...Array.from({length:18},(_,i)=>'v'+i),...Array.from({length:3},(_,i)=>'r'+i),...Array.from({length:3},(_,i)=>'d'+i),'writing0','writing1','open-reading','open-roleplay','listening'];
    const a2Done=a2RequiredKeys.filter(k=>a2Progress[k]?.done===true).length;
    const a2ExamPassed=read('familyCenterEnglishA2Exam_v1').passed===true;
    const b1Progress=read('familyCenterEnglishB1_v1').progress||{},b1Done=Object.keys(b1Progress).filter(k=>b1Progress[k]?.done).length,b1ExamPassed=read('familyCenterEnglishB1Exam_v1').passed===true,b1Mistakes=read('familyCenterEnglishB1Mistakes_v1'),b1MistakeCount=Array.isArray(b1Mistakes.items)?b1Mistakes.items.length:0,b1WordData=read('familyCenterEnglishB1Words_v1'),b1WordItems=Object.values(b1WordData),b1WordDue=Math.max(0,(window.FamilyEnglishWordRegistry?.uniqueCount('b1')||0)-b1WordItems.length)+b1WordItems.filter(item=>item&&Number(item.dueAt)<=Date.now()).length;
    const b2Progress=read('familyCenterEnglishB2_v1').progress||{},b2Done=Object.keys(b2Progress).filter(k=>b2Progress[k]?.done).length,b2ExamPassed=read('familyCenterEnglishB2Exam_v1').passed===true,b2Mistakes=read('familyCenterEnglishB2Mistakes_v1'),b2MistakeCount=Array.isArray(b2Mistakes.items)?b2Mistakes.items.length:0,b2WordData=read('familyCenterEnglishB2Words_v1'),b2WordItems=Object.values(b2WordData),b2WordDue=Math.max(0,(window.FamilyEnglishWordRegistry?.uniqueCount('b2')||0)-b2WordItems.length)+b2WordItems.filter(item=>item&&Number(item.dueAt)<=Date.now()).length;
    const c1Progress=read('familyCenterEnglishC1_v1').progress||{},c1Done=Object.keys(c1Progress).filter(k=>c1Progress[k]?.done).length,c1ExamPassed=read('familyCenterEnglishC1Exam_v1').passed===true,c1Mistakes=read('familyCenterEnglishC1Mistakes_v1'),c1MistakeCount=Array.isArray(c1Mistakes.items)?c1Mistakes.items.length:0;const c1WordData=read('familyCenterEnglishC1Words_v1'),c1WordItems=Object.values(c1WordData),c1WordDue=Math.max(0,(window.FamilyEnglishWordRegistry?.uniqueCount('c1')||0)-c1WordItems.length)+c1WordItems.filter(item=>item&&Number(item.dueAt)<=Date.now()).length;
    const c2Progress=read('familyCenterEnglishC2_v1').progress||{},c2Done=Object.keys(c2Progress).filter(k=>c2Progress[k]?.done).length,c2ExamPassed=read('familyCenterEnglishC2Exam_v1').passed===true,c2Mistakes=read('familyCenterEnglishC2Mistakes_v1'),c2MistakeCount=Array.isArray(c2Mistakes.items)?c2Mistakes.items.length:0;const c2WordData=read('familyCenterEnglishC2Words_v1'),c2WordItems=Object.values(c2WordData),c2WordDue=Math.max(0,(window.FamilyEnglishWordRegistry?.uniqueCount('c2')||0)-c2WordItems.length)+c2WordItems.filter(item=>item&&Number(item.dueAt)<=Date.now()).length;
    const dialoguesDone=s[5].done===s[5].total,courseComplete=s.every(x=>x.done===x.total),a2ReviewAvailable=courseComplete&&a1Exam;
    const newTask=courseComplete&&a1Exam&&a2ExamPassed&&b1ExamPassed&&b2ExamPassed&&c1ExamPassed&&c2ExamPassed
      ?{title:'Уровень C2 пройден',detail:'Поддерживай экспертный уровень: анализируй сложные тексты, аргументируй и повторяй ошибки.',target:'english-c2'}
      :courseComplete&&a1Exam&&a2ExamPassed&&b1ExamPassed&&b2ExamPassed&&c1ExamPassed&&!c2ExamPassed
      ?{title:c2Done===54?'Итоговый экзамен C2':'Новый материал C2',detail:c2Done===54?'Все 54 блока C2 пройдены. Проверь знания на итоговом экзамене.':'Продолжи программу C2: точность, нюансы, сложная аргументация, чтение, аудирование, речь и письмо.',target:c2MistakeCount?'english-c2-review':'english-c2'}
      :courseComplete&&a1Exam&&a2ExamPassed&&b1ExamPassed&&b2ExamPassed&&!c1ExamPassed
      ?{title:c1Done===54?'Итоговый экзамен C1':'Новый материал C1',detail:c1Done===54?'Все 54 блока C1 пройдены. Проверь знания на итоговом экзамене.':'Продолжи программу C1: академическая аргументация, сложные тексты и профессиональная речь.',target:c1MistakeCount?'english-c1-review':'english-c1'}
      :courseComplete&&a1Exam&&a2ExamPassed&&b1ExamPassed&&!b2ExamPassed
      ?{title:b2Done===54?'Итоговый экзамен B2':'Новый материал B2',detail:b2Done===54?'Все 54 блока B2 пройдены. Проверь знания на итоговом экзамене.':'Продолжи программу B2: продвинутая грамматика, академический словарь, чтение, аудирование, речь и письмо.',target:b2MistakeCount?'english-b2-review':'english-b2'}
      :courseComplete&&a1Exam&&a2ExamPassed&&!b1ExamPassed
      ?{title:b1Done===69?'Итоговый экзамен B1':'Новый материал B1',detail:b1Done===69?'Все 69 блоков B1 пройдены. Проверь знания на итоговом экзамене.':'Продолжи программу B1: грамматика, словарь, чтение, аудирование, говорение и письмо.',target:b1MistakeCount?'english-b1-review':'english-b1'}
      :courseComplete&&a1Exam&&(!a2ExamPassed)
      ?{title:a2Done===37?'Итоговый экзамен A2':'Новый материал A2',detail:a2Done===37?'Все 37 обязательных блоков A2 пройдены. Проверь знания на итоговом экзамене.':'Продолжи следующий урок уровня A2: грамматика, словарь, чтение или диалог.',target:a2Mistakes?'english-a2-review-start':'english-a2'}
      :courseComplete
      ?{title:'Подготовка к экзамену',detail:'Повтори основные темы и пройди итоговую проверку A0 или A1.',target:'english-final-exams'}
      :{title:'Новый материал',detail:next.detail,target:next.target};
    const reinforcement=a2ExamPassed&&b1ExamPassed&&b2ExamPassed&&c1ExamPassed&&c2ExamPassed
      ?{title:'Закрепление уровня C2',detail:'Повтори лексику C2 и потренируй сложную аргументацию.',target:'english-c2'}
      :a2ExamPassed&&b1ExamPassed&&b2ExamPassed&&c1ExamPassed&&!c2ExamPassed
      ?{title:c2MistakeCount?'Повторение ошибок C2':'Практика уровня C2',detail:c2MistakeCount?'Вернись к заданиям C2, в которых ошибался.':'Закрепляй точность, идиомы и сложные речевые конструкции C2.',target:c2MistakeCount?'english-c2-review':'english-c2'}
      :a2ExamPassed&&b1ExamPassed&&b2ExamPassed&&!c1ExamPassed
      ?{title:c1MistakeCount?'Повторение ошибок C1':'Практика уровня C1',detail:c1MistakeCount?'Вернись к заданиям C1, в которых ошибался.':'Закрепляй академическую аргументацию и профессиональную речь C1.',target:c1MistakeCount?'english-c1-review':'english-c1'}
      :a2ExamPassed&&b1ExamPassed&&b2ExamPassed
      ?{title:'Закрепление уровня B2',detail:'Повтори продвинутую лексику и выбери сложную тему B2.',target:'english-b2'}
      :a2ExamPassed&&b1ExamPassed&&!b2ExamPassed
      ?{title:b2MistakeCount?'Повторение ошибок B2':'Практика уровня B2',detail:b2MistakeCount?'Вернись к заданиям B2, в которых ошибался.':'Закрепляй продвинутую грамматику, лексику и навыки B2.',target:b2MistakeCount?'english-b2-review':'english-b2'}
      :a2ExamPassed&&!b1ExamPassed
      ?{title:b1MistakeCount?'Повторение ошибок B1':'Практика уровня B1',detail:b1MistakeCount?'Вернись к заданиям B1, в которых ошибался.':'Закрепляй грамматику, лексику и навыки уровня B1.',target:b1MistakeCount?'english-b1-review':'english-b1'}
      :!foundationsDone
      ?{title:'Закрепление первых фраз',detail:'Повтори приветствия, вопросы и простые предложения A0.',target:'english-foundations-a0'}
      :!vocabDone
      ?{title:'Закрепление слов',detail:'Продолжи текущую тему словаря; грамматика откроется после словаря.',target:'english-vocabulary-units'}
      :!grammarDone
        ?{title:'Грамматика и предложения',detail:'Разбери одно правило и закрепи его на примерах.',target:'english-grammar-a1'}
        :!dialoguesDone
          ?{title:'Практика диалогов',detail:'Пройди следующий диалог и ответь на вопросы по нему.',target:'english-dialogues-a1'}
          :a2ReviewAvailable
            ?{title:'Смешанная грамматика A2',detail:'Закрепи 30 вопросов по основным грамматическим темам A2. Ошибки попадут в очередь повторения.',target:'english-a2-grammar-workshop'}
            :{title:'Повторение перед экзаменом',detail:'Повтори сложные темы и подготовься к итоговой проверке.',target:'english-final-exams'};
    return [
      {id:'warmup',minutes:4,title:c2MistakeCount&&c1ExamPassed?'Повторение ошибок C2':c2WordDue&&c1ExamPassed?'Повторение слов C2':c1MistakeCount&&b2ExamPassed?'Повторение ошибок C1':c1WordDue&&b2ExamPassed?'Повторение слов C1':b2MistakeCount&&b1ExamPassed?'Повторение ошибок B2':b2WordDue&&b1ExamPassed?'Повторение слов B2':b1MistakeCount&&a2ExamPassed?'Повторение ошибок B1':b1WordDue&&a2ExamPassed?'Повторение слов B1':grammarDue?'Повторение грамматики':wordDue?'Повторение слов A1':a2WordDue&&a2ReviewAvailable?'Повторение слов A2':a2SoundMistakeCount?'Повторение звуков A2':a2Mistakes?'Работа над ошибками A2':'Повторение материала',detail:c2MistakeCount&&c1ExamPassed?'Вернись к заданиям C2, в которых ошибался.':c2WordDue&&c1ExamPassed?'Повтори новые или уже наступившие слова C2.':c1MistakeCount&&b2ExamPassed?'Вернись к заданиям C1, в которых ошибался.':c1WordDue&&b2ExamPassed?'Повтори новые или уже наступившие слова C1.':b2MistakeCount&&b1ExamPassed?'Вернись к заданиям B2, в которых ошибался.':b2WordDue&&b1ExamPassed?'Повтори новые или уже наступившие слова B2.':b1MistakeCount&&a2ExamPassed?'Вернись к заданиям B1, в которых ошибался.':b1WordDue&&a2ExamPassed?'Повтори новые или уже наступившие слова уровня B1.':grammarDue?'Вернись к грамматическим вопросам, которые пора повторить.':wordDue?'Повтори слова A1, срок повторения которых уже наступил.':a2WordDue&&a2ReviewAvailable?'Повтори новые или уже наступившие слова A2.':a2SoundMistakeCount?'Повтори пары английских звуков, которые пока трудно различать.':a2Mistakes?'Вернись к заданиям A2, в которых ошибался.':'Закрепи знакомые слова и фразы.',target:c2MistakeCount&&c1ExamPassed?'english-c2-review':c2WordDue&&c1ExamPassed?'english-c2-word-review':c1MistakeCount&&b2ExamPassed?'english-c1-review':c1WordDue&&b2ExamPassed?'english-c1-word-review':b2MistakeCount&&b1ExamPassed?'english-b2-review':b2WordDue&&b1ExamPassed?'english-b2-word-review':b1MistakeCount&&a2ExamPassed?'english-b1-review':b1WordDue&&a2ExamPassed?'english-b1-word-review':grammarDue?'english-grammar-a1':wordDue?'english-vocabulary-review':a2WordDue&&a2ReviewAvailable?'english-a2-words-review-start':a2SoundMistakeCount?'english-a2-sound-review':a2Mistakes?'english-a2-review-start':'english-vocabulary-units',action:c2MistakeCount&&c1ExamPassed?'Повторить ошибки C2':c2WordDue&&c1ExamPassed?'Повторить слова C2':c1MistakeCount&&b2ExamPassed?'Повторить ошибки C1':c1WordDue&&b2ExamPassed?'Повторить слова C1':b2MistakeCount&&b1ExamPassed?'Повторить ошибки B2':b2WordDue&&b1ExamPassed?'Повторить слова B2':b1MistakeCount&&a2ExamPassed?'Повторить ошибки B1':b1WordDue&&a2ExamPassed?'Повторить слова B1':grammarDue?'Повторить правила':wordDue||(a2WordDue&&a2ReviewAvailable)?'Повторить слова':a2SoundMistakeCount?'Повторить звуки':a2Mistakes?'Повторить ошибки':'Открыть словарь'},
      {id:'new',minutes:5,title:newTask.title,detail:newTask.detail,target:newTask.target,action:a2ExamPassed?(b1ExamPassed?'Закрепить B1':'Продолжить B1'):courseComplete?'Открыть экзамены':'Перейти к уроку'},
      {id:'rule',minutes:4,title:reinforcement.title,detail:reinforcement.detail,target:reinforcement.target,action:'Продолжить'},
      {id:'listen',minutes:4,title:b1ExamPassed?'Аудирование B2':a2ExamPassed?'Аудирование B1':a2ReviewAvailable?'Произношение A2':'Аудирование и произношение',detail:b1ExamPassed?'Послушай сложный диалог B2 и ответь на вопросы о деталях и причинах.':a2ExamPassed?'Послушай диалог B1 и ответь на вопросы о деталях и причинах.':a2ReviewAvailable?'Потренируй сложные английские звуки и повтори короткие фразы с микрофоном. Уже опробовано: '+a2PronunciationDone+' из 20.':'Послушай короткие фразы, проверь понимание и повтори их вслух.',target:b1ExamPassed?'english-b2-listening-list':a2ExamPassed?'english-b1-listening-list':a2ReviewAvailable?'english-a2-pronunciation-list':'english-listening-lab',action:b1ExamPassed?'Открыть аудирование B2':a2ExamPassed?'Открыть аудирование B1':a2ReviewAvailable?'Тренировать звуки':'Открыть тренажёр'},
      {id:'finish',minutes:3,title:b1ExamPassed?'Письменная практика B2':a2ExamPassed?'Письменная практика B1':'Письменная практика',detail:b1ExamPassed?'Продолжи аналитический текст B2 или отредактируй черновик.':a2ExamPassed?'Продолжи короткий текст B1 или отредактируй черновик.':'Самостоятельно переведи 2–3 короткие фразы на английский.',target:b1ExamPassed?'english-b2-writing-list':a2ExamPassed?'english-b1-writing-list':'english-writing',action:b1ExamPassed?'Открыть письмо B2':a2ExamPassed?'Открыть письмо B1':'Составить фразы'}
    ];
  }
  let state={date:localDate(),done:{}};
  function load(){const saved=read(KEY);state=saved.date===localDate()?saved:{date:localDate(),done:{}};if(!state.done||typeof state.done!=='object')state.done={};}
  function save(){
    try{
      localStorage.setItem(KEY,JSON.stringify(state));
      const tasks=tasksForToday(),minutes=tasks.filter(x=>state.done[x.id]).reduce((n,x)=>n+x.minutes,0);
      const history=read('familyCenterEnglishDailyHistory_v1');
      history[state.date]={minutes,completedTasks:tasks.filter(x=>state.done[x.id]).length,totalTasks:tasks.length,updatedAt:new Date().toISOString()};
      localStorage.setItem('familyCenterEnglishDailyHistory_v1',JSON.stringify(history));
    }catch(e){}
  }
  function render(){
    const host=$('english-daily-tasks');if(!host)return;
    const tasks=tasksForToday();const total=tasks.reduce((n,x)=>n+x.minutes,0);
    const done=tasks.filter(x=>state.done[x.id]).reduce((n,x)=>n+x.minutes,0);
    $('english-daily-date').textContent=new Date().toLocaleDateString('ru-RU',{day:'numeric',month:'long'});
    $('english-daily-progress').textContent='Выполнено: '+done+' из '+total+' минут';
    $('english-daily-percent').textContent=Math.round(done/total*100)+'%';
    $('english-daily-bar').style.width=Math.round(done/total*100)+'%';
    $('english-daily-complete').style.display=done===total?'block':'none';
    host.innerHTML='';
    tasks.forEach((task,index)=>{
      const row=document.createElement('div');row.style.cssText='display:flex;gap:10px;align-items:flex-start;padding:10px;border:1px solid var(--border);border-radius:12px;';
      const check=document.createElement('input');check.type='checkbox';check.checked=!!state.done[task.id];check.setAttribute('aria-label','Отметить: '+task.title);check.style.cssText='width:20px;height:20px;flex-shrink:0;margin-top:3px;';
      check.addEventListener('change',()=>{state.done[task.id]=check.checked;save();render();window.dispatchEvent(new CustomEvent('family-english-progress'));});
      const body=document.createElement('div');body.style.cssText='flex:1;min-width:0;';
      const title=document.createElement('b');title.textContent=(index+1)+'. '+task.title;
      const duration=document.createElement('span');duration.textContent=' • '+task.minutes+' мин';duration.style.cssText='font-size:12px;color:var(--muted);';
      const detail=document.createElement('div');detail.textContent=task.detail;detail.style.cssText='font-size:12px;color:var(--muted);margin:3px 0 7px;';
      const go=document.createElement('button');go.type='button';go.className='secondary small';go.textContent=task.action;
      go.addEventListener('click',()=>{const target=$(task.target);if(target){const panel=target.closest('details');if(panel)panel.open=true;target.scrollIntoView({behavior:'smooth',block:'start'});}else{const path=$('english-learning-path');if(path)path.scrollIntoView({behavior:'smooth',block:'start'});}});
      body.append(title,duration,detail,go);row.append(check,body);host.appendChild(row);
    });
  }
  load();
  document.addEventListener('DOMContentLoaded',render);render();
  window.addEventListener('family-english-progress',render);
  window.addEventListener('storage',()=>{load();render();});
  window.addEventListener('focus',render);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)render();});
})();
