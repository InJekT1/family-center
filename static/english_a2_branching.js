(() => {
'use strict';
const KEY='familyCenterEnglishA2Branching_v1';
const $=id=>document.getElementById(id);
const scenarios=[
{ id:'hotel', title:'В отеле: проблема с номером', level:'A2', nodes:{
start:{prompt:'I am afraid your room is not ready yet.',translation:'Боюсь, ваш номер ещё не готов.',task:'Ответь спокойно и уточни, сколько придётся ждать.',choices:[
{text:'Could you tell me how long I will have to wait?',reply:'About twenty minutes. Would you like to leave your bags here?',feedback:'Вежливый вопрос с Could you tell me…? помогает получить нужную информацию.',next:'wait'},
{text:'This is unacceptable! Give me another room now!',reply:'I understand you are upset. Let me check what I can do.',feedback:'Смысл понятен, но резкий тон может осложнить разговор. Попробуй спокойнее.',next:'complaint'},
{text:'It is OK. I will wait.',reply:'Thank you for understanding. Would you like to leave your bags here?',feedback:'Вежливо, но ты не уточнил время ожидания. Можно задать дополнительный вопрос.',next:'wait'}]},
wait:{prompt:'It should take about twenty minutes. Can I help you with anything else?',translation:'Это займёт около двадцати минут. Могу ли я ещё чем-то помочь?',task:'Спроси, где можно оставить багаж.',choices:[
{text:'Could I leave my bags here, please?',reply:'Of course. We will keep them behind the desk.',feedback:'Отлично: leave my bags — оставить багаж.',next:'close'},
{text:'Where is my room now?',reply:'I am sorry, the room is still being prepared. You can leave your bags here.',feedback:'Вопрос не совсем соответствует ситуации. Лучше спросить о багаже или удобствах.',next:'close'},
{text:'I want my bags.',reply:'Certainly. You can leave them with us while you wait.',feedback:'Фраза понятна, но не звучит как вежливая просьба.',next:'close'}]},
complaint:{prompt:'I understand. I can offer you a drink while you wait. Would that help?',translation:'Понимаю. Могу предложить вам напиток, пока вы ждёте. Это поможет?',task:'Прими предложение и попроси оставить багаж.',choices:[
{text:'Thank you. That would be helpful. Could you keep my bags?',reply:'Certainly. Please leave them behind the desk.',feedback:'Хорошо: ты смягчил конфликт и сформулировал просьбу.',next:'close'},
{text:'No. I do not want anything.',reply:'All right. I will let you know as soon as the room is ready.',feedback:'Грамматически нормально, но возможность решить вопрос с багажом упущена.',next:'close'},
{text:'Give me a free room!',reply:'I am afraid I cannot do that, but I can offer a drink.',feedback:'Требование звучит резко и не помогает договориться.',next:'close'}]},
close:{prompt:'Your room is ready. Here is your key. Is there anything else?',translation:'Ваш номер готов. Вот ключ. Вам ещё что-нибудь нужно?',task:'Поблагодари и уточни, во сколько завтрак.',choices:[
{text:'Thank you. What time is breakfast served?',reply:'Breakfast is served from seven until ten. Enjoy your stay!',feedback:'Отличное завершение: ты поблагодарил и задал полезный вопрос.',next:null},
{text:'Where is the airport?',reply:'The airport bus stops outside the hotel.',feedback:'Вопрос понятный, но не связан с тем, что ты хотел уточнить.',next:null},
{text:'No, give key.',reply:'Here you are. Enjoy your stay.',feedback:'Смысл можно понять, но лучше сказать: “No, thank you. That is all.”',next:null}]}
}},
{ id:'travel',title:'В поездке: опоздавший поезд',level:'A2',nodes:{
start:{prompt:'The train to Bristol has been delayed.',translation:'Поезд до Бристоля задерживается.',task:'Уточни причину задержки и новое время отправления.',choices:[
{text:'Could you tell me why it is delayed and when it will leave?',reply:'There is a technical problem. It should leave in forty minutes.',feedback:'Ты запросил обе нужные детали одним вежливым вопросом.',next:'plan'},
{text:'I want Bristol now!',reply:'I am sorry, but the train cannot leave yet.',feedback:'Требование не даст информации. Лучше спросить о причине и времени.',next:'help'},
{text:'When did it arrive yesterday?',reply:'I am not sure about yesterday. Today it should leave in forty minutes.',feedback:'Вопрос о прошлом не решает текущую проблему.',next:'plan'}]},
plan:{prompt:'It should leave in forty minutes. Do you have a connection to catch?',translation:'Он должен отправиться через сорок минут. Вам нужно успеть на пересадку?',task:'Объясни, что у тебя пересадка, и спроси о другом маршруте.',choices:[
{text:'Yes, I have a connection. Is there another route?',reply:'You can take a bus to the next town and catch a later train.',feedback:'Хорошо: ты объяснил проблему и попросил альтернативу.',next:'finish'},
{text:'No, I am connection.',reply:'I do not quite understand. Do you need to change trains?',feedback:'Нужна конструкция I have a connection — у меня пересадка.',next:'finish'},
{text:'I like trains very much.',reply:'That is nice. Do you need help with your connection?',feedback:'Ответ не отвечает на вопрос сотрудника.',next:'finish'}]},
help:{prompt:'I understand. Would you like me to check another route?',translation:'Понимаю. Хотите, я проверю другой маршрут?',task:'Согласись и уточни, сколько стоит альтернативный билет.',choices:[
{text:'Yes, please. How much does the alternative ticket cost?',reply:'It costs ten pounds. You can use your original ticket on the bus.',feedback:'Вежливое согласие и точный вопрос о цене.',next:'finish'},
{text:'No, you are bad.',reply:'I am sorry you feel that way. I am trying to help.',feedback:'Оскорбление не помогает решить задачу. Используй нейтральную просьбу.',next:'finish'},
{text:'Yes, how old are you?',reply:'I am afraid that is not relevant. Let me check the route.',feedback:'Вопрос не относится к маршруту и билету.',next:'finish'}]},
finish:{prompt:'The bus leaves from stop number six in ten minutes.',translation:'Автобус отправляется от остановки номер шесть через десять минут.',task:'Поблагодари и переспроси номер остановки.',choices:[
{text:'Thank you. Did you say stop number six?',reply:'Yes, that is right. Have a safe journey!',feedback:'Отлично: Did you say…? — удобная вежливая форма переспросить.',next:null},
{text:'I stop six yesterday.',reply:'The bus leaves from stop six now.',feedback:'Повтори: “Did you say stop number six?”',next:null},
{text:'Thank you. Goodbye yesterday.',reply:'Goodbye, and have a safe journey!',feedback:'Вместо yesterday здесь не нужно слово о прошлом.',next:null}]}
}},
{ id:'doctor',title:'У врача: уточнить лечение',level:'A2',nodes:{
start:{prompt:'How long have you had this cough?',translation:'Как давно у вас этот кашель?',task:'Скажи, что кашель уже три дня, и спроси, нужно ли волноваться.',choices:[
{text:'I have had it for three days. Should I be worried?',reply:'Not necessarily. I would like to ask you a few more questions.',feedback:'Present Perfect с for описывает состояние, которое продолжается.',next:'questions'},
{text:'I have it since three days.',reply:'I see. Do you mean it started three days ago?',feedback:'С duration используем for three days, а не since three days.',next:'questions'},
{text:'I had a cough tomorrow.',reply:'Do you mean you have a cough now?',feedback:'Tomorrow — будущее; здесь нужно сказать I have had it for three days.',next:'questions'}]},
questions:{prompt:'Do you have a fever or difficulty breathing?',translation:'У вас есть температура или затруднённое дыхание?',task:'Ответь, что температуры нет, но иногда болит горло.',choices:[
{text:'I do not have a fever, but I sometimes have a sore throat.',reply:'Thank you. Are you taking any medicine?',feedback:'Чёткий ответ с but для противопоставления.',next:'medicine'},
{text:'No fever yesterday, maybe tomorrow.',reply:'I am asking about how you feel now.',feedback:'Нужно описать текущее состояние, не вчерашний или завтрашний день.',next:'medicine'},
{text:'My throat is a train station.',reply:'I am sorry, I do not understand. Does your throat hurt?',feedback:'Sore throat означает боль в горле.',next:'medicine'}]},
medicine:{prompt:'Are you taking any medicine at the moment?',translation:'Вы сейчас принимаете какие-нибудь лекарства?',task:'Скажи, что принимаешь только таблетки от боли, и спроси, продолжать ли.',choices:[
{text:'I am only taking painkillers. Should I continue?',reply:'You can take them as directed on the packet. I will explain the next steps.',feedback:'Хорошо: Present Continuous описывает то, что принимаешь сейчас.',next:'finish'},
{text:'I take yesterday a medicine.',reply:'Do you mean you took some medicine yesterday?',feedback:'Для вчерашнего действия нужен Past Simple: I took…',next:'finish'},
{text:'Medicine is very beautiful.',reply:'I see. Let us talk about which medicine you are taking.',feedback:'Ответ не сообщает врачу нужную информацию.',next:'finish'}]},
finish:{prompt:'If the cough gets worse, please contact us again.',translation:'Если кашель усилится, пожалуйста, свяжитесь с нами снова.',task:'Поблагодари и уточни, когда нужно обратиться повторно.',choices:[
{text:'Thank you. When should I contact you again?',reply:'If it gets worse or does not improve in a few days.',feedback:'Ты уточнил условие и срок повторного обращения.',next:null},
{text:'I contact you last week.',reply:'Please contact us again if you need help.',feedback:'Нужен вопрос о будущем: When should I contact you again?',next:null},
{text:'You are contact me.',reply:'I will give you the clinic number.',feedback:'Вежливый вопрос поможет получить конкретную инструкцию.',next:null}]}
}},
{ id:'work',title:'На работе: согласовать сроки',level:'A2',nodes:{
start:{prompt:'Can you send me the report by Thursday?',translation:'Можешь отправить мне отчёт к четвергу?',task:'Скажи, что постараешься, но тебе нужны данные от коллеги.',choices:[
{text:'I will try, but I need the figures from my colleague first.',reply:'I understand. When do you think you can get them?',feedback:'Ты обозначил намерение и объяснил зависимость от коллеги.',next:'timing'},
{text:'I send report yesterday.',reply:'Do you mean you have already sent it?',feedback:'Вопрос о будущем сроке требует will или can.',next:'timing'},
{text:'Thursday is a person.',reply:'I am sorry, I do not understand. Can you send the report?',feedback:'Сосредоточься на сроке и том, что тебе нужно для работы.',next:'timing'}]},
timing:{prompt:'When do you think you can get the figures?',translation:'Как думаешь, когда ты сможешь получить данные?',task:'Скажи, что ожидаешь получить их завтра утром.',choices:[
{text:'I expect to get them tomorrow morning.',reply:'Great. Please let me know if there is a problem.',feedback:'Естественная формулировка: expect to get — рассчитывать получить.',next:'adjust'},
{text:'I get them tomorrow yesterday.',reply:'Do you mean tomorrow morning?',feedback:'Tomorrow и yesterday нельзя использовать вместе.',next:'adjust'},
{text:'I do not know your morning.',reply:'I am asking when you expect to receive the figures.',feedback:'Ответь о сроке получения данных.',next:'adjust'}]},
adjust:{prompt:'Would Friday morning be possible instead?',translation:'Вместо этого подойдёт утро пятницы?',task:'Согласись на пятницу и уточни точное время.',choices:[
{text:'Yes, Friday morning works. What time would you prefer?',reply:'Could you send it by ten, please?',feedback:'Хорошо: ты согласовал новый срок и уточнил время.',next:'finish'},
{text:'No, Friday is yesterday.',reply:'I mean this coming Friday.',feedback:'Friday — пятница; yesterday — вчера.',next:'finish'},
{text:'I prefer a blue report.',reply:'I am asking about the deadline, not the report colour.',feedback:'Здесь важно согласовать срок.',next:'finish'}]},
finish:{prompt:'Please send it by ten, and let me know if anything changes.',translation:'Пожалуйста, отправь его к десяти и сообщи, если что-то изменится.',task:'Подтверди договорённость и поблагодари.',choices:[
{text:'Of course. I will send it by ten. Thanks for your flexibility.',reply:'Thanks. I appreciate your help.',feedback:'Отличное завершение делового разговора.',next:null},
{text:'I sent it tomorrow.',reply:'Please send it by ten on Friday.',feedback:'Для будущего действия используй will send.',next:null},
{text:'You flexibility very nice.',reply:'Thank you. I look forward to receiving the report.',feedback:'Можно сказать: “Thanks for your flexibility.”',next:null}]}
}}
];
let scenario=null,nodeId=null,step=0,score=0,answered=false,sessionMistakes=[],completedView=false,currentChoices=[];
const read=()=>{try{const v=JSON.parse(localStorage.getItem(KEY)||'{}');return v&&typeof v==='object'?v:{}}catch(e){return {}}};
const write=v=>{try{localStorage.setItem(KEY,JSON.stringify(v))}catch(e){}};
function renderList(){
 const box=$('english-a2-branching-list');if(!box)return;const data=read();box.replaceChildren();
 scenarios.forEach(item=>{const row=document.createElement('div');row.style.cssText='display:grid;gap:4px;padding:9px;border:1px solid var(--border);border-radius:9px;';const title=document.createElement('b');title.textContent=item.title;const stats=document.createElement('small');stats.style.color='var(--muted)';const saved=data[item.id]||{};stats.textContent=saved.completed?'Завершено · лучший результат '+(saved.best||0)+'%':'Дополнительная разговорная практика · A2';const btn=document.createElement('button');btn.type='button';btn.className='secondary';btn.textContent='Начать разговор';btn.style.minHeight='42px';btn.addEventListener('click',()=>start(item.id));row.append(title,stats,btn);box.append(row)});
}
function start(id){scenario=scenarios.find(x=>x.id===id);if(!scenario)return;nodeId='start';step=1;score=0;answered=false;completedView=false;sessionMistakes=[];const panel=$('english-a2-branching-stage');panel.style.display='block';$('english-a2-branching-title').textContent=scenario.title;panel.scrollIntoView({behavior:'smooth',block:'start'});renderNode();}
function shuffleChoices(items){const copy=items.slice();for(let i=copy.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[copy[i],copy[j]]=[copy[j],copy[i]];}return copy;}
function renderNode(){
 const node=scenario.nodes[nodeId];if(!node){finish();return}answered=false;$('english-a2-branching-progress').textContent='Шаг '+step+' · '+scenario.title;$('english-a2-branching-prompt').textContent=node.prompt;$('english-a2-branching-translation').textContent=node.translation;$('english-a2-branching-task').textContent='Твоя задача: '+node.task;const choices=$('english-a2-branching-choices');choices.replaceChildren();currentChoices=shuffleChoices(node.choices.map((choice,index)=>({...choice,quality:index===0?2:index===2?1:0})));$('english-a2-branching-feedback').textContent='';$('english-a2-branching-next').style.display='none';
 currentChoices.forEach((choice,index)=>{const btn=document.createElement('button');btn.type='button';btn.className='secondary';btn.textContent=choice.text;btn.style.cssText='min-height:44px;height:auto;text-align:left;padding:10px;';btn.addEventListener('click',()=>choose(index,btn));choices.append(btn)});
}
function choose(index,button){
 if(answered)return;answered=true;const choice=currentChoices[index];score+=choice.quality;if(choice.quality<2)sessionMistakes.push({scenario:scenario.id,node:nodeId,quality:choice.quality,at:Date.now()});
 Array.from($('english-a2-branching-choices').children).forEach((el,i)=>{el.disabled=true;if(i===index)el.style.borderColor=choice.quality===2?'#16a34a':choice.quality===1?'#d97706':'#dc2626';});
 $('english-a2-branching-feedback').textContent=choice.feedback+'\nСобеседник отвечает: '+choice.reply;
 $('english-a2-branching-feedback').style.whiteSpace='pre-line';
 $('english-a2-branching-next').textContent=choice.next?'Продолжить разговор':'Завершить разговор';
 $('english-a2-branching-next').style.display='block';nodeId=choice.next;
}
function finish(){
 const pct=Math.round(score/(step*2)*100),data=read(),old=data[scenario.id]||{};data[scenario.id]={completed:true,best:Math.max(Number(old.best)||0,pct),last:pct,at:new Date().toISOString(),attempts:(Number(old.attempts)||0)+1};write(data);
 $('english-a2-branching-progress').textContent='Разговор завершён · '+score+' из '+(step*2)+' баллов ('+pct+'%)';
 $('english-a2-branching-prompt').textContent='Ты прошёл ситуацию: '+scenario.title;
 $('english-a2-branching-translation').textContent='Посмотри на свои ответы и обрати внимание на более естественные формулировки.';
 $('english-a2-branching-task').textContent='Ошибки этой попытки: '+sessionMistakes.length+'. Повтори ситуацию, чтобы попробовать другие варианты.';
 $('english-a2-branching-choices').replaceChildren();$('english-a2-branching-feedback').textContent='Дополнительная практика не меняет обязательный прогресс и допуск к экзамену A2.';
 $('english-a2-branching-next').textContent='К ситуациям';$('english-a2-branching-next').style.display='block';nodeId=null;completedView=true;renderList();
}
$('english-a2-branching-next')?.addEventListener('click',()=>{if(!scenario)return;if(completedView){$('english-a2-branching-stage').style.display='none';scenario=null;completedView=false}else if(nodeId){step++;renderNode()}else finish()});
$('english-a2-branching-close')?.addEventListener('click',()=>{$('english-a2-branching-stage').style.display='none';scenario=null;nodeId=null});
document.addEventListener('DOMContentLoaded',renderList);window.addEventListener('storage',renderList);renderList();
window.FamilyEnglishA2Branching={scenarios:()=>scenarios.map(x=>({id:x.id,title:x.title,nodes:Object.keys(x.nodes).length})),progress:read};
})();