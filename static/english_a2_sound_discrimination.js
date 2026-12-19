(() => {
'use strict';
const KEY='familyCenterEnglishA2SoundDiscrimination_v1';
const MISTAKES='familyCenterEnglishA2SoundMistakes_v1';
const pairs=[{"id":"ship-sheep","a":"ship","b":"sheep","ipa":"/ɪ/ и /iː/","ru":"корабль / овца","example":"The sheep is near the ship."},{"id":"bit-beat","a":"bit","b":"beat","ipa":"/ɪ/ и /iː/","ru":"кусочек / ритм, удар","example":"I heard the beat for a bit."},{"id":"live-leave","a":"live","b":"leave","ipa":"/ɪ/ и /iː/","ru":"жить / уходить","example":"I live here, but I must leave."},{"id":"full-fool","a":"full","b":"fool","ipa":"/ʊ/ и /uː/","ru":"полный / глупец","example":"The fool's bag is full."},{"id":"pull-pool","a":"pull","b":"pool","ipa":"/ʊ/ и /uː/","ru":"тянуть / бассейн","example":"Pull the chair near the pool."},{"id":"bed-bad","a":"bed","b":"bad","ipa":"/e/ и /æ/","ru":"кровать / плохой","example":"The bed is not bad."},{"id":"pen-pan","a":"pen","b":"pan","ipa":"/e/ и /æ/","ru":"ручка / сковорода","example":"Put the pen near the pan."},{"id":"cat-cut","a":"cat","b":"cut","ipa":"/æ/ и /ʌ/","ru":"кот / резать","example":"The cat can cut the paper."},{"id":"think-sink","a":"think","b":"sink","ipa":"/θ/ и /s/","ru":"думать / раковина","example":"I think the cup is in the sink."},{"id":"three-tree","a":"three","b":"tree","ipa":"/θ/ и /t/","ru":"три / дерево","example":"Three birds sit in the tree."},{"id":"vest-west","a":"vest","b":"west","ipa":"/v/ и /w/","ru":"жилет / запад","example":"The vest is in the west room."},{"id":"vine-wine","a":"vine","b":"wine","ipa":"/v/ и /w/","ru":"виноградная лоза / вино","example":"The wine is made from grapes on the vine."}];
const questions=pairs.flatMap(pair=>[
{id:pair.id+'-a',pair:pair.id,target:pair.a,other:pair.b,ipa:pair.ipa,ru:pair.ru,example:pair.example},
{id:pair.id+'-b',pair:pair.id,target:pair.b,other:pair.a,ipa:pair.ipa,ru:pair.ru,example:pair.example}
]);
const $=id=>document.getElementById(id);
const read=(key,fallback)=>{try{const v=JSON.parse(localStorage.getItem(key)||'null');return v??fallback}catch(e){return fallback}};
const write=(key,value)=>{try{localStorage.setItem(key,JSON.stringify(value))}catch(e){}};
const shuffle=items=>{const out=items.slice();for(let i=out.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[out[i],out[j]]=[out[j],out[i]]}return out};
let queue=[],position=0,score=0,review=false,answered=false,current=null;
function mistakes(){const v=read(MISTAKES,{items:[]});return Array.isArray(v.items)?v.items:[]}
function renderSummary(){
const state=read(KEY,{attempts:0,correct:0,best:0}),errors=mistakes();
const summary=$('english-a2-sound-summary'),reviewButton=$('english-a2-sound-review');
if(summary)summary.textContent='Попыток: '+(state.attempts||0)+' · верных ответов: '+(state.correct||0)+' · в очереди повторения: '+errors.length;
if(reviewButton){reviewButton.textContent='Повторить ошибки ('+errors.length+')';reviewButton.disabled=!errors.length;}
}
function start(isReview=false){
review=isReview;const errors=mistakes(),ids=new Set(errors.map(x=>x.id));
queue=shuffle(isReview?questions.filter(x=>ids.has(x.id)):questions).slice(0,isReview?Math.min(12,ids.size):12);
if(!queue.length){renderSummary();return}
position=0;score=0;answered=false;$('english-a2-sound-stage').style.display='block';$('english-a2-sound-stage').scrollIntoView({behavior:'smooth',block:'start'});renderQuestion();
}
function speak(word){
if(!('speechSynthesis'in window)){$('english-a2-sound-status').textContent='Озвучивание не поддерживается этим браузером.';return}
window.speechSynthesis.cancel();const utterance=new SpeechSynthesisUtterance(word);utterance.lang='en-US';utterance.rate=.78;
const voices=window.speechSynthesis.getVoices();utterance.voice=voices.find(v=>/^en-US/i.test(v.lang))||voices.find(v=>/^en/i.test(v.lang))||null;window.speechSynthesis.speak(utterance);
}
function renderQuestion(){
if(position>=queue.length){finish();return}
current=queue[position];answered=false;
$('english-a2-sound-progress').textContent=(review?'Повторение ошибок · ':'Вопрос ')+(position+1)+' из '+queue.length;
$('english-a2-sound-ipa').textContent='Слушай внимательно · '+current.ipa;
$('english-a2-sound-example').textContent='Контекст: '+current.example;
$('english-a2-sound-status').textContent='Нажми «Прослушать», затем выбери услышанное слово.';
$('english-a2-sound-options').replaceChildren();
shuffle([current.target,current.other]).forEach(word=>{const button=document.createElement('button');button.type='button';button.className='secondary';button.textContent=word;button.addEventListener('click',()=>answer(word));$('english-a2-sound-options').append(button)});
$('english-a2-sound-play').disabled=false;$('english-a2-sound-next').style.display='none';
}
function answer(word){
if(answered||!current)return;answered=true;const correct=word===current.target;if(correct)score++;
const state=read(KEY,{attempts:0,correct:0,best:0});state.attempts=(state.attempts||0)+1;state.correct=(state.correct||0)+(correct?1:0);write(KEY,state);
const errors=mistakes().filter(x=>x.id!==current.id);if(!correct)errors.push({id:current.id,at:new Date().toISOString()});write(MISTAKES,{items:errors.slice(-100)});
$('english-a2-sound-status').textContent=(correct?'Верно! ':'Пока нет. Правильный ответ: '+current.target+'. ')+'Перевод пары: '+current.ru+'. Сравни звуки и прослушай оба слова ещё раз.';
$('english-a2-sound-options').querySelectorAll('button').forEach(button=>{button.disabled=true;if(button.textContent===current.target)button.classList.add('primary')});
$('english-a2-sound-play').disabled=false;$('english-a2-sound-next').style.display='inline-flex';$('english-a2-sound-next').textContent=position===queue.length-1?'Завершить':'Дальше';renderSummary();
}
function finish(){
if('speechSynthesis'in window)window.speechSynthesis.cancel();current=null;const pct=queue.length?Math.round(score/queue.length*100):0;
$('english-a2-sound-progress').textContent='Тренировка завершена';$('english-a2-sound-ipa').textContent='Результат: '+score+' из '+queue.length+' ('+pct+'%)';
$('english-a2-sound-example').textContent='Ошибки можно повторить отдельно. Следующая тренировка перемешает слова заново.';
$('english-a2-sound-status').textContent='Это упражнение проверяет распознавание слов на слух, а не произношение.';
$('english-a2-sound-options').replaceChildren();$('english-a2-sound-play').disabled=true;$('english-a2-sound-next').style.display='none';renderSummary();
}
$('english-a2-sound-start')?.addEventListener('click',()=>start(false));
$('english-a2-sound-review')?.addEventListener('click',()=>start(true));
$('english-a2-sound-play')?.addEventListener('click',()=>{if(current)speak(current.target)});
$('english-a2-sound-next')?.addEventListener('click',()=>{position++;renderQuestion()});
$('english-a2-sound-close')?.addEventListener('click',()=>{if('speechSynthesis'in window)window.speechSynthesis.cancel();current=null;$('english-a2-sound-stage').style.display='none'});
document.addEventListener('DOMContentLoaded',renderSummary);renderSummary();
window.FamilyEnglishA2SoundDiscrimination={count:()=>questions.length,pairs:()=>pairs.length,mistakes};
})();