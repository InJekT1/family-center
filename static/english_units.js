(() => {
  'use strict';
  const API=window.FamilyEnglishVocabulary,Vocabulary=window.FamilyEnglishWordRegistry;
  const $=id=>document.getElementById(id);
  const KEY='familyCenterEnglishUnitsA1_v1';
  const categories=['Базовые слова','Семья','Дом','Работа','Покупки','Еда','Числа','Даты и время','Каждый день','Места и транспорт','Описание и общение'];
  let state={};try{state=JSON.parse(localStorage.getItem(KEY)||'{}')||{};}catch(e){state={};}
  let active=0,cardIndex=0,chunkStart=0,quiz=[],quizIndex=0,score=0,phase='cards',revealed=false;
  const REVIEW_KEY='familyCenterEnglishWordReview_v1',reviewIntervals=[1,3,7,14];
  let reviewItems=[],reviewSession=false,reviewQueue=[];
  function readWordReview(){try{const value=JSON.parse(localStorage.getItem(REVIEW_KEY)||'[]');return Array.isArray(value)?value.filter(x=>x&&x.id&&x.word):[];}catch(e){return [];}}
  reviewItems=readWordReview();
  const wordId=word=>word&&word.canonicalId||(Vocabulary&&Vocabulary.identity(word&&word.word,word&&word.translation))||'';
  function migrateReviewItems(){
    if(!Vocabulary||!API)return;
    const merged=new Map();
    reviewItems.forEach(item=>{
      const source=words().find(w=>w.word===item.word&&(!item.translation||w.translation===item.translation))||words().find(w=>w.word===item.word);
      if(!source)return;
      const id=wordId(source);if(!id)return;
      const previous=merged.get(id);
      if(!previous||String(item.updatedAt||'')>String(previous.updatedAt||'')){
        merged.set(id,{...item,id,canonicalId:id,sourceLevel:'a1'});
      }else{
        previous.attempts=(previous.attempts||0)+(item.attempts||0);
        previous.streak=Math.max(previous.streak||0,item.streak||0);
        previous.dueAt=Math.min(previous.dueAt||Infinity,item.dueAt||Infinity);
      }
    });
    reviewItems=Array.from(merged.values());
    try{localStorage.setItem(REVIEW_KEY,JSON.stringify(reviewItems));}catch(e){}
  }
  
  function saveWordReview(){try{localStorage.setItem(REVIEW_KEY,JSON.stringify(reviewItems));}catch(e){}renderReviewControls();window.dispatchEvent(new CustomEvent('family-english-progress'));}
  function renderReviewControls(){
    const button=$('english-units-review-start'),status=$('english-units-review-status');
    const due=window.FamilyEnglishSRS?.dueCount('a1')??reviewItems.filter(item=>(item.dueAt||0)<=Date.now()).length;
    if(button){button.textContent='Повторить слова ('+due+')';button.disabled=!due;}
    if(status){const stats=window.FamilyEnglishSRS?.stats('a1');status.textContent=stats?'К повторению сейчас: '+due+' · изучено: '+stats.learned+' из '+stats.total+'.':'К повторению сейчас: '+due+'.';}
  }
  function updateWordReview(word,known){
    if(!word)return;
    const id=wordId(word),shared=window.FamilyEnglishSRS?.rate(word,known),index=reviewItems.findIndex(item=>(item.canonicalId||item.id)===id);
    const item=index>=0?reviewItems[index]:{id,canonicalId:id,sourceLevel:'a1',word:word.word,hint:word.hint,translation:word.translation,category:word.category,interval:0,streak:0,attempts:0};
    item.word=word.word;item.hint=word.hint;item.translation=word.translation;item.category=word.category;item.attempts=shared?.attempts??((item.attempts||0)+1);
    if(shared){item.interval=shared.step;item.streak=shared.streak;item.dueAt=shared.dueAt;}
    else if(known){
      const step=Math.min(reviewIntervals.length-1,item.interval||0);
      item.dueAt=Date.now()+reviewIntervals[step]*86400000;
      item.interval=Math.min(reviewIntervals.length-1,step+1);item.streak=(item.streak||0)+1;
    }else{
      item.interval=0;item.streak=0;item.dueAt=Date.now()+10*60*1000;
    }
    item.updatedAt=new Date().toISOString();
    if(index>=0)reviewItems[index]=item;else reviewItems.push(item);
    saveWordReview();
  }
  function startWordReview(){
    const due=window.FamilyEnglishSRS?.due(words())||reviewItems.filter(item=>(item.dueAt||0)<=Date.now()).map(item=>({...item,index:words().findIndex(w=>wordId(w)===(item.canonicalId||item.id))})).sort((a,b)=>(a.dueAt||0)-(b.dueAt||0)).slice(0,20);
    if(!due.length)return;
    reviewSession=true;reviewQueue=due.map(item=>({...item,index:words().findIndex(w=>wordId(w)===wordId(item))})).filter(item=>item.index>=0);
    if(!reviewQueue.length){reviewSession=false;return;}
    active=0;cardIndex=0;chunkStart=0;phase='cards';revealed=false;
    $('english-units-stage').style.display='block';$('english-units-title').textContent='Повторение слов A1';
    showCard();$('english-units-stage').scrollIntoView({behavior:'smooth',block:'start'});
  }
  const EXAMPLES={
    "classroom":["Our classroom is bright.","Наш класс светлый."],
    "lesson":["The lesson starts at nine.","Урок начинается в девять."],
    "teacher":["The teacher is kind.","Учитель добрый."],
    "student":["I am a student.","Я ученик."],
    "desk":["My book is on the desk.","Моя книга на парте."],
    "board":["Look at the board.","Посмотри на доску."],
    "chalk":["The teacher has white chalk.","У учителя белый мел."],
    "eraser":["Can I borrow your eraser?","Можно взять твой ластик?"],
    "ruler":["I need a ruler.","Мне нужна линейка."],
    "pencil":["This pencil is short.","Этот карандаш короткий."],
    "pen":["Write with a blue pen.","Пиши синей ручкой."],
    "backpack":["My backpack is heavy.","Мой рюкзак тяжёлый."],
    "page":["Open page five.","Открой пятую страницу."],
    "story":["This is a funny story.","Это смешной рассказ."],
    "picture":["I like this picture.","Мне нравится эта картинка."],
    "toy":["The baby has a new toy.","У малыша новая игрушка."],
    "ball":["Let's play with the ball.","Давай поиграем с мячом."],
    "doll":["The girl has a doll.","У девочки есть кукла."],
    "teddy bear":["The teddy bear is soft.","Плюшевый медведь мягкий."],
    "game":["This game is easy.","Эта игра простая."],
    "playground":["The children are at the playground.","Дети на площадке."],
    "swing":["She is on the swing.","Она на качелях."],
    "slide":["The boy likes the slide.","Мальчику нравится горка."],
    "draw":["I draw a house.","Я рисую дом."],
    "paint":["We paint flowers.","Мы рисуем цветы."],
    "sing":["They sing a song.","Они поют песню."],
    "dance":["Let's dance together.","Давай танцевать вместе."],
    "jump":["The children jump high.","Дети высоко прыгают."],
    "clap":["Clap your hands.","Хлопни в ладоши."],
    "smile":["Please smile for the photo.","Улыбнись для фотографии."],
    "laugh":["The children laugh a lot.","Дети много смеются."],
    "cry":["The baby starts to cry.","Малыш начинает плакать."],
    "close":["Close the door, please.","Закрой дверь, пожалуйста."],
    "cut":["Cut the apple in half.","Разрежь яблоко пополам."],
    "wear":["I wear a uniform at school.","Я ношу форму в школе."],
    "like":["I like this song.","Мне нравится эта песня."],
    "hate":["I hate cold weather.","Я ненавижу холодную погоду."],
    "teach":["She teaches English.","Она преподаёт английский."],
    "spell":["Can you spell your name?","Можешь произнести своё имя по буквам?"],
    "count":["Let's count to ten.","Давай посчитаем до десяти."],
    "check":["Check your answer.","Проверь свой ответ."],
    "repeat":["Repeat after me.","Повторяй за мной."],
    "stop":["Stop here, please.","Остановись здесь, пожалуйста."],
    "put":["Put it on the table.","Положи это на стол."],
    "keep":["Keep the ticket.","Сохрани билет."],
    "tell":["Tell me your name.","Скажи мне своё имя."],
    "say":["Say it again, please.","Скажи это ещё раз, пожалуйста."],
    "call":["Call me tonight.","Позвони мне сегодня вечером."],
    "sell":["They sell fruit here.","Здесь продают фрукты."],
    "ride":["I ride my bike to school.","Я езжу в школу на велосипеде."],
    "follow":["Follow me, please.","Следуй за мной, пожалуйста."],
    "long":["The road is long.","Дорога длинная."],
    "short":["Her hair is short.","У неё короткие волосы."],
    "high":["The mountain is high.","Гора высокая."],
    "low":["The table is low.","Стол низкий."],
    "wrong":["This number is wrong.","Это число неправильное."],
    "last":["This is the last page.","Это последняя страница."],
    "next":["See you next week.","Увидимся на следующей неделе."],
    "again":["Try again, please.","Попробуй ещё раз, пожалуйста."],
    "alone":["I am home alone.","Я дома один."],
    "maybe":["Maybe it will rain.","Может быть, будет дождь."],
    "party":["We have a birthday party.","У нас день рождения."],
    "snow":["The snow is white.","Снег белый."],
    "ice":["The ice is cold.","Лёд холодный."],
    "fire":["Don't touch the fire.","Не трогай огонь."],
    "earth":["The earth is round.","Земля круглая."],
    "star":["I see a star.","Я вижу звезду."],
    "moon":["The moon is bright.","Луна яркая."],
    "tree":["There is a tree in the garden.","В саду есть дерево."],
    "flower":["This flower is red.","Этот цветок красный."],
    "grass":["The grass is green.","Трава зелёная."],
    "leaf":["A leaf falls from the tree.","Лист падает с дерева."],
    "sea":["I love the sea.","Я люблю море."],
    "beach":["We play on the beach.","Мы играем на пляже."],
    "mountain":["The mountain is tall.","Гора высокая."],
    "island":["The island is small.","Остров маленький."],
    "country":["What country are you from?","Из какой ты страны?"],
    "village":["My grandma lives in a village.","Моя бабушка живёт в деревне."],
    "farm":["The animals live on the farm.","Животные живут на ферме."],
    "horse":["The horse is brown.","Лошадь коричневая."],
    "stepsister":["My stepsister is two years older than me.","Моя сводная сестра на два года старше меня."],
    "stepbrother":["My stepbrother lives with us.","Мой сводный брат живёт с нами."],
    "grandchildren":["They have four grandchildren.","У них четверо внуков."],
    "relatives":["Our relatives are coming for dinner.","Наши родственники придут на ужин."],
    "bride":["The bride is wearing a white dress.","Невеста в белом платье."],
    "groom":["The groom is waiting outside.","Жених ждёт снаружи."],
    "engaged":["They are engaged.","Они помолвлены."],
    "surname":["What is your surname?","Какая у вас фамилия?"],
    "postcode":["Please write your postcode here.","Пожалуйста, напишите здесь свой почтовый индекс."],
    "hometown":["My hometown is quite small.","Мой родной город довольно маленький."],
    "terrace":["We have breakfast on the terrace.","Мы завтракаем на террасе."],
    "driveway":["The car is on the driveway.","Машина стоит на подъездной дорожке."],
    "shed":["The garden tools are in the shed.","Садовые инструменты в сарае."],
    "attic":["We keep old boxes in the attic.","Мы храним старые коробки на чердаке."],
    "cellar":["The potatoes are in the cellar.","Картофель в погребе."],
    "chimney":["Smoke is coming from the chimney.","Из трубы идёт дым."],
    "fence":["There is a wooden fence around the garden.","Вокруг сада деревянный забор."],
    "gate":["Please close the gate.","Пожалуйста, закрой калитку."],
    "lawn":["The children are playing on the lawn.","Дети играют на газоне."],
    "flowerbed":["There are roses in the flowerbed.","На клумбе растут розы."],
    "hedge":["A green hedge grows by the road.","У дороги растёт зелёная изгородь."],
    "bush":["The cat is hiding behind the bush.","Кошка прячется за кустом."],
    "branch":["A bird is sitting on a branch.","Птица сидит на ветке."],
    "trunk":["The tree has a thick trunk.","У дерева толстый ствол."],
    "seed":["Put the seed in the soil.","Положи семя в землю."],
    "watering can":["I need the watering can for the flowers.","Мне нужна лейка для цветов."],
    "hose":["The garden hose is near the door.","Садовый шланг возле двери."],
    "spade":["He uses a spade in the garden.","Он пользуется лопатой в саду."],
    "rake":["Use the rake to collect the leaves.","Используй грабли, чтобы собрать листья."],
    "broom":["The broom is behind the kitchen door.","Метла за кухонной дверью."],
    "mop":["I clean the floor with a mop.","Я мою пол шваброй."],
    "bucket":["Fill the bucket with water.","Наполни ведро водой."],
    "dustpan":["Put the dust into the dustpan.","Смети мусор в совок."],
    "duster":["Use a duster on the shelves.","Протри полки тряпкой."],
    "iron":["The iron is hot. Be careful.","Утюг горячий. Будь осторожен."],
    "ironing board":["The ironing board is in the cupboard.","Гладильная доска в шкафу."],
    "clothesline":["The towels are on the clothesline.","Полотенца висят на верёвке."],
    "detergent":["Add some detergent to the washing machine.","Добавь моющее средство в стиральную машину."],
    "kettle":["The kettle is boiling.","Чайник кипит."],
    "toaster":["Put the bread in the toaster.","Положи хлеб в тостер."],
    "blender":["I use a blender to make a smoothie.","Я использую блендер, чтобы приготовить смузи."],
    "frying pan":["Heat the oil in a frying pan.","Разогрей масло на сковороде."],
    "saucepan":["The soup is in the saucepan.","Суп в кастрюле."],
    "lid":["Put the lid on the pot.","Накрой кастрюлю крышкой."],
    "chopping board":["Cut the carrots on the chopping board.","Нарежь морковь на разделочной доске."],
    "grater":["Use a grater for the cheese.","Используй тёрку для сыра."],
    "peeler":["This peeler is very sharp.","Эта овощечистка очень острая."],
    "can opener":["Where is the can opener?","Где консервный нож?"],
    "tea towel":["Dry the cups with a tea towel.","Вытри чашки кухонным полотенцем."],
    "oven gloves":["Wear oven gloves when you take out the cake.","Надень прихватки, когда будешь доставать пирог."],
    "napkin":["Here is a clean napkin.","Вот чистая салфетка."],
    "tablecloth":["The tablecloth is white.","Скатерть белая."],
    "tray":["Bring the cups on a tray.","Принеси чашки на подносе."],
    "jug":["There is water in the jug.","В кувшине есть вода."],
    "thermos":["Take a thermos of tea with you.","Возьми с собой термос с чаем."],
    "flask":["He carries a water flask.","Он носит с собой флягу для воды."],
    "underwear":["I need to buy some underwear.","Мне нужно купить нижнее бельё."],
    "pyjamas":["I put on my pyjamas before bed.","Я надеваю пижаму перед сном."],
    "slippers":["Put on your slippers at home.","Дома надень тапочки."],
    "sandals":["I wear sandals in summer.","Летом я ношу сандалии."],
    "suit":["He wears a suit to work.","Он носит костюм на работу."],
    "tie":["This tie is blue.","Этот галстук синий."],
    "bow tie":["He has a black bow tie.","На нём чёрная бабочка."],
    "belt":["My belt is too long.","Мой ремень слишком длинный."],
    "sunglasses":["Take your sunglasses. It is sunny.","Возьми солнцезащитные очки. Солнечно."],
    "necklace":["She wears a silver necklace.","Она носит серебряное ожерелье."],
    "earrings":["These earrings are beautiful.","Эти серьги красивые."],
    "bracelet":["This bracelet is a gift.","Этот браслет — подарок."],
    "handbag":["Her keys are in her handbag.","Её ключи в дамской сумке."],
    "purse":["She keeps money in her purse.","Она хранит деньги в кошельке."],
    "neck":["My neck hurts today.","Сегодня у меня болит шея."],
    "shoulder":["He has a bag on his shoulder.","У него сумка на плече."],
    "chest":["Put your hand on your chest.","Положи руку на грудь."],
    "stomach":["My stomach hurts.","У меня болит живот."],
    "tummy":["The baby has a full tummy.","У малыша полный животик."],
    "waist":["This dress is tight around the waist.","Это платье тесное в талии."],
    "knee":["I hurt my knee yesterday.","Вчера я повредил колено."],
    "ankle":["My ankle hurts after the walk.","После прогулки у меня болит лодыжка."],
    "elbow":["He hurt his elbow at football.","Он повредил локоть на футболе."],
    "finger":["I cut my finger.","Я порезал палец."],
    "twins":["The twins go to the same school.","Близнецы ходят в одну школу."],
    "guest":["We have a guest today.","Сегодня у нас гость."],
    "soap":["We need more soap.","Нам нужно ещё мыла."],
    "toothbrush":["Where is my toothbrush?","Где моя зубная щётка?"],
    "toothpaste":["This toothpaste is for children.","Эта зубная паста для детей."],
    "shampoo":["I need a bottle of shampoo.","Мне нужна бутылка шампуня."],
    "microwave":["Heat the soup in the microwave.","Разогрей суп в микроволновке."],
    "umbrella":["Take an umbrella. It may rain.","Возьми зонт. Может пойти дождь."],
    "gloves":["I wear gloves in winter.","Зимой я ношу перчатки."],
    "scarf":["This scarf is very warm.","Этот шарф очень тёплый."],
    "boots":["Her boots are new.","Её ботинки новые."],
    "trainers":["I wear trainers for walking.","Для прогулок я ношу кроссовки."],
    "shop assistant":["Ask the shop assistant for help.","Попроси продавца помочь."],
    "ill":["I feel ill today.","Сегодня я плохо себя чувствую."],
    "ugly":["The old building looks ugly.","Старое здание выглядит некрасиво."],
    "always":["She always drinks tea.","Она всегда пьёт чай."],
    "usually":["We usually walk to work.","Обычно мы ходим на работу пешком."],
    "sometimes":["I sometimes cook dinner.","Я иногда готовлю ужин."],
    "never":["He never drinks coffee.","Он никогда не пьёт кофе."],
    "often":["They often visit us.","Они часто нас навещают."],
    "before":["Wash your hands before lunch.","Вымой руки перед обедом."],
    "after":["We play after school.","Мы играем после школы."],
    "birthday":["My birthday is in May.","Мой день рождения в мае."],
    "holiday":["We are on holiday next week.","На следующей неделе мы в отпуске."],
    "weather":["The weather is nice today.","Сегодня хорошая погода."],
    "snowy":["It is snowy in January.","В январе снежно."],
    "foggy":["It is foggy this morning.","Сегодня утром туманно."],
    "cloud":["There is a big cloud in the sky.","В небе большое облако."],
    "sky":["The sky is blue.","Небо голубое."],
    "map":["Look at the map.","Посмотри на карту."],
    "get dressed":["I get dressed after breakfast.","Я одеваюсь после завтрака."],
    "go to bed":["The children go to bed at nine.","Дети ложатся спать в девять."],
    "have a shower":["I have a shower in the morning.","Я принимаю душ утром."],
    "brush your teeth":["Brush your teeth before bed.","Почисти зубы перед сном."],
    "wash your hands":["Wash your hands before lunch.","Вымой руки перед обедом."],
    "make the bed":["I make the bed every morning.","Я заправляю кровать каждое утро."],
    "do the washing":["I do the washing on Sunday.","Я стираю бельё в воскресенье."],
    "do the dishes":["We do the dishes after dinner.","Мы моем посуду после ужина."],
    "turn on the light":["Turn on the light, please.","Включи свет, пожалуйста."],
    "turn off the TV":["Turn off the TV now.","Выключи телевизор сейчас."],
    "go shopping":["We go shopping on Saturday.","Мы ходим за покупками в субботу."],
    "try it on":["Can I try it on?","Можно это примерить?"],
    "How much is it?":["How much is this bag?","Сколько стоит эта сумка?"],
    "a bottle of water":["I'd like a bottle of water.","Я бы хотел бутылку воды."],
    "a cup of tea":["Would you like a cup of tea?","Хочешь чашку чая?"],
    "for breakfast":["I usually eat eggs for breakfast.","Обычно я ем яйца на завтрак."],
    "for lunch":["We have soup for lunch.","На обед у нас суп."],
    "at home":["I'm at home today.","Сегодня я дома."],
    "at work":["My father is at work.","Мой отец на работе."],
    "at school":["The children are at school.","Дети в школе."],
    "in town":["There is a new cafe in town.","В городе есть новое кафе."],
    "on the left":["The bank is on the left.","Банк находится слева."],
    "on the right":["The shop is on the right.","Магазин находится справа."],
    "next to":["The school is next to the park.","Школа рядом с парком."],
    "in front of":["The car is in front of the house.","Машина перед домом."],
    "behind the house":["The garden is behind the house.","Сад находится за домом."],
    "by bus":["I go to work by bus.","Я езжу на работу на автобусе."],
    "on foot":["I go to school on foot.","Я хожу в школу пешком."],
    "go straight":["Go straight and turn left.","Иди прямо и поверни налево."],
    "turn left":["Turn left at the bank.","Поверни налево у банка."],
    "turn right":["Turn right after the bridge.","Поверни направо после моста."],
    "right now":["I am busy right now.","Я сейчас занят."],
    "every day":["I study English every day.","Я учу английский каждый день."],
    "at the weekend":["We visit our friends at the weekend.","Мы навещаем друзей на выходных."],
    "in the morning":["I drink coffee in the morning.","Я пью кофе утром."],
    "in the evening":["We watch a film in the evening.","Мы смотрим фильм вечером."],
    "at night":["The baby sleeps at night.","Младенец спит ночью."],
    "what time":["What time does the bus leave?","Во сколько отправляется автобус?"],
    "what day":["What day is it today?","Какой сегодня день?"],
    "how old":["How old is your daughter?","Сколько лет твоей дочери?"],
    "a little":["I speak a little English.","Я немного говорю по-английски."],
    "a lot of":["We have a lot of books.","У нас много книг."],
    "not very":["This exercise is not very difficult.","Это упражнение не очень сложное."],
    "very well":["She speaks English very well.","Она очень хорошо говорит по-английски."],
    "of course":["Of course, I can help you.","Конечно, я могу тебе помочь."],
    "no problem":["No problem. See you tomorrow.","Без проблем. Увидимся завтра."],
    "see you later":["See you later, Sam!","До встречи, Сэм!"],
    "good luck":["Good luck with your test!","Удачи на тесте!"],
    "well done":["Well done! Your answer is correct.","Молодец! Твой ответ правильный."],
    "here you are":["Here you are. Your coffee.","Вот, держи. Твой кофе."],
    "come in":["Come in and sit down.","Входи и садись."],
    "sit down":["Please sit down.","Пожалуйста, садись."],
    "stand up":["Stand up, please.","Встань, пожалуйста."],
    "come back":["Please come back at six.","Пожалуйста, возвращайся в шесть."],
    "look at":["Look at the picture.","Посмотри на картинку."],
    "listen to":["Listen to the teacher.","Слушай учителя."],
    "wait for":["Wait for me here.","Подожди меня здесь."],
    "talk to":["I want to talk to you.","Я хочу поговорить с тобой."],
    "ask for":["You can ask for help.","Ты можешь попросить о помощи."],
    "take a photo":["Let's take a photo together.","Давай сделаем фото вместе."],
    "living room":["We read books in the living room.","Мы читаем книги в гостиной."],
    "toilet":["The toilet is downstairs.","Туалет внизу."],
    "cup":["I would like a cup of tea.","Я бы хотел чашку чая."],
    "plate":["Put the plate on the table.","Поставь тарелку на стол."],
    "bowl":["The salad is in the bowl.","Салат в миске."],
    "spoon":["Can I have a spoon, please?","Можно мне ложку, пожалуйста?"],
    "fork":["Use a fork for the pasta.","Ешь макароны вилкой."],
    "knife":["Be careful with this knife.","Будь осторожен с этим ножом."],
    "glass":["There is a glass of water here.","Здесь стоит стакан воды."],
    "mug":["This mug is very old.","Эта кружка очень старая."],
    "notebook":["Write the words in your notebook.","Запиши слова в блокнот."],
    "letter":["I got a letter from my friend.","Я получил письмо от друга."],
    "clothes":["Her clothes are always clean.","Её одежда всегда чистая."],
    "shirt":["He is wearing a blue shirt.","На нём синяя рубашка."],
    "T-shirt":["I need a clean T-shirt.","Мне нужна чистая футболка."],
    "trousers":["These trousers are too long.","Эти брюки слишком длинные."],
    "dress":["She has a red dress.","У неё красное платье."],
    "skirt":["The skirt is black.","Юбка чёрная."],
    "shoes":["My shoes are under the bed.","Моя обувь под кроватью."],
    "jacket":["Take your jacket. It is cold.","Возьми куртку. Холодно."],
    "coat":["I wear a warm coat in winter.","Зимой я ношу тёплое пальто."],
    "hat":["Put on your hat.","Надень шапку."],
    "socks":["I need clean socks.","Мне нужны чистые носки."],
    "orange":["Would you like an orange?","Хочешь апельсин?"],
    "lunch":["We have lunch at work.","Мы обедаем на работе."],
    "arm":["My arm hurts.","У меня болит рука."],
    "leg":["He has a pain in his leg.","У него болит нога."],
    "hand":["Wash your hands before dinner.","Вымой руки перед ужином."],
    "foot":["My left foot is cold.","Моя левая ступня замёрзла."],
    "head":["My head hurts today.","Сегодня у меня болит голова."],
    "face":["Wash your face in the morning.","Умывай лицо утром."],
    "eye":["I have something in my eye.","Мне что-то попало в глаз."],
    "ear":["My ear hurts.","У меня болит ухо."],
    "nose":["The baby has a small nose.","У младенца маленький нос."],
    "mouth":["Open your mouth, please.","Открой рот, пожалуйста."],
    "hair":["Her hair is long.","У неё длинные волосы."],
    "back":["My back hurts after work.","После работы у меня болит спина."],
    "tooth":["I have a bad tooth.","У меня болит зуб."],
    "teeth":["Brush your teeth twice a day.","Чисти зубы два раза в день."],
    "rainy":["It is rainy in autumn.","Осенью дождливо."],
    "cool":["It is cool in the evening.","Вечером прохладно."],
    "grandson":["My grandson is two years old.","Моему внуку два года."],
    "granddaughter":["Their granddaughter lives nearby.","Их внучка живёт неподалёку."],
    "stepfather":["My stepfather is very kind.","Мой отчим очень добрый."],
    "stepmother":["Her stepmother works at a school.","Её мачеха работает в школе."],
    "carpet":["The carpet is under the table.","Ковёр лежит под столом."],
    "washing machine":["The washing machine is in the bathroom.","Стиральная машина находится в ванной."],
    "dishwasher":["Please put the plates in the dishwasher.","Пожалуйста, поставь тарелки в посудомоечную машину."],
    "freezer":["The ice cream is in the freezer.","Мороженое в морозильнике."],
    "bin":["Put the paper in the bin.","Положи бумагу в мусорное ведро."],
    "plug":["The plug is next to the wall.","Вилка находится рядом со стеной."],
    "socket":["There is a socket by the desk.","Рядом со столом есть розетка."],
    "switch":["Turn off the light switch.","Выключи выключатель света."],
    "tap":["The tap is open.","Кран открыт."],
    "basement":["The boxes are in the basement.","Коробки находятся в подвале."],
    "interview":["I have a job interview today.","Сегодня у меня собеседование."],
    "contract":["Please read the contract.","Пожалуйста, прочитай договор."],
    "deadline":["The deadline is Friday.","Срок выполнения — пятница."],
    "uniform":["The workers wear a uniform.","Работники носят форму."],
    "shift":["My shift starts at eight.","Моя смена начинается в восемь."],
    "printer":["The printer is in the office.","Принтер находится в офисе."],
    "keyboard":["My keyboard is black.","Моя клавиатура чёрная."],
    "screen":["The screen is very bright.","Экран очень яркий."],
    "queue":["There is a long queue at the shop.","В магазине длинная очередь."],
    "fitting room":["The fitting room is over there.","Примерочная вон там."],
    "brand":["What is your favourite shoe brand?","Какой твой любимый бренд обуви?"],
    "exchange":["Can I exchange this shirt?","Могу я обменять эту рубашку?"],
    "return":["I want to return this bag.","Я хочу вернуть эту сумку."],
    "label":["Read the label, please.","Пожалуйста, прочитай этикетку."],
    "jam":["I like jam on toast.","Я люблю варенье на тосте."],
    "sausage":["He eats a sausage for breakfast.","Он ест сосиску на завтрак."],
    "mushroom":["There is a mushroom in the soup.","В супе есть гриб."],
    "garlic":["Add some garlic to the sauce.","Добавь немного чеснока в соус."],
    "lemon":["I put lemon in my tea.","Я кладу лимон в чай."],
    "peach":["She eats a peach every day.","Она ест персик каждый день."],
    "pear":["This pear is sweet.","Эта груша сладкая."],
    "watermelon":["We eat watermelon in summer.","Мы едим арбуз летом."],
    "cream":["Would you like cream in your coffee?","Хочешь сливки в кофе?"],
    "yoghurt":["The children like yoghurt.","Дети любят йогурт."],
    "borrow":["Can I borrow your pen?","Можно взять твою ручку?"],
    "lend":["Can you lend me a book?","Можешь одолжить мне книгу?"],
    "hello":["Hello, Anna!","Привет, Анна!"],
    "family":["My family is big.","У меня большая семья."],
    "water":["I drink water every day.","Я пью воду каждый день."],
    "home":["I am at home.","Я дома."],
    "mother":["My mother is kind.","Моя мама добрая."],
    "father":["My father is at work.","Мой папа на работе."],
    "child":["The child is happy.","Ребёнок счастлив."],
    "friend":["She is my friend.","Она моя подруга."],
    "house":["This is our house.","Это наш дом."],
    "kitchen":["The kitchen is clean.","Кухня чистая."],
    "bedroom":["The bedroom is small.","Спальня маленькая."],
    "door":["Please close the door.","Пожалуйста, закрой дверь."],
    "window":["Open the window, please.","Открой окно, пожалуйста."],
    "table":["The book is on the table.","Книга на столе."],
    "work":["I go to work at eight.","Я иду на работу в восемь."],
    "office":["My office is near the station.","Мой офис рядом со станцией."],
    "meeting":["The meeting starts at ten.","Встреча начинается в десять."],
    "phone":["My phone is in my bag.","Мой телефон в сумке."],
    "buy":["I want to buy some bread.","Я хочу купить хлеб."],
    "price":["What is the price?","Какая цена?"],
    "money":["I need some money.","Мне нужны деньги."],
    "cheap":["This bag is cheap.","Эта сумка дешёвая."],
    "bread":["I eat bread for breakfast.","Я ем хлеб на завтрак."],
    "milk":["The children drink milk.","Дети пьют молоко."],
    "apple":["I have an apple.","У меня есть яблоко."],
    "breakfast":["Breakfast is ready.","Завтрак готов."],
    "today":["Today is Monday.","Сегодня понедельник."],
    "tomorrow":["See you tomorrow!","До завтра!"],
    "morning":["I get up in the morning.","Я встаю утром."],
    "night":["Good night!","Спокойной ночи!"],
    "time":["What time is it?","Который час?"],
    "want":["I want a cup of tea.","Я хочу чашку чая."],
    "need":["I need your help.","Мне нужна твоя помощь."],
    "have":["I have two daughters.","У меня две дочери."],
    "go":["We go to school by bus.","Мы ездим в школу на автобусе."],
    "come":["Come here, please.","Подойди сюда, пожалуйста."],
    "learn":["I learn English every day.","Я изучаю английский каждый день."],
    "speak":["Do you speak English?","Ты говоришь по-английски?"],
    "help":["Can you help me?","Ты можешь мне помочь?"],
    "hospital":["The hospital is near my home.","Больница рядом с моим домом."],
    "car":["My car is new.","Моя машина новая."],
    "safe":["This place is safe.","Это место безопасное."],
    "important":["English is important for me.","Английский важен для меня."],
    "happy":["I am happy today.","Я сегодня счастлив."],
    "busy":["I am busy now.","Я сейчас занят."],
    "free":["Are you free tomorrow?","Ты свободен завтра?"],
    "goodbye":["Goodbye! See you tomorrow.","До свидания! Увидимся завтра."],
    "please":["Please sit down.","Пожалуйста, садись."],
    "thank you":["Thank you for your help.","Спасибо за помощь."],
    "yes":["Yes, I understand.","Да, я понимаю."],
    "no":["No, I am not busy.","Нет, я не занят."],
    "sorry":["I am sorry I am late.","Извини, что я опоздал."],
    "food":["The food is ready.","Еда готова."],
    "good":["This is a good idea.","Это хорошая идея."],
    "bad":["The weather is bad today.","Сегодня плохая погода."],
    "big":["They have a big house.","У них большой дом."],
    "small":["I have a small bag.","У меня маленькая сумка."],
    "I":["I am at home.","Я дома."],
    "you":["You are my friend.","Ты мой друг."],
    "we":["We are ready.","Мы готовы."],
    "they":["They are at school.","Они в школе."],
    "love":["I love my family.","Я люблю свою семью."],
    "wife":["His wife is a doctor.","Его жена — врач."],
    "husband":["Her husband works here.","Её муж работает здесь."],
    "daughter":["Their daughter is three.","Их дочери три года."],
    "son":["My son likes books.","Моему сыну нравятся книги."],
    "sister":["My sister lives in London.","Моя сестра живёт в Лондоне."],
    "brother":["His brother is tall.","Его брат высокий."],
    "parents":["My parents live nearby.","Мои родители живут неподалёку."],
    "grandmother":["My grandmother makes good soup.","Моя бабушка готовит вкусный суп."],
    "grandfather":["My grandfather likes to walk.","Мой дедушка любит гулять."],
    "baby":["The baby is sleeping.","Малыш спит."],
    "people":["Many people work here.","Многие люди работают здесь."],
    "name":["What is your name?","Как тебя зовут?"],
    "room":["The room is warm.","В комнате тепло."],
    "bathroom":["The bathroom is upstairs.","Ванная комната наверху."],
    "chair":["Please take a chair.","Пожалуйста, возьми стул."],
    "bed":["The child is in bed.","Ребёнок в кровати."],
    "sofa":["The cat is on the sofa.","Кошка на диване."],
    "key":["I cannot find my key.","Я не могу найти ключ."],
    "job":["She has a new job.","У неё новая работа."],
    "boss":["My boss is very kind.","Мой начальник очень добрый."],
    "colleague":["I have lunch with my colleague.","Я обедаю с коллегой."],
    "computer":["The computer is on the desk.","Компьютер на столе."],
    "email":["I sent you an email.","Я отправил тебе электронное письмо."],
    "break":["Let's take a short break.","Давай сделаем небольшой перерыв."],
    "shop":["The shop is open.","Магазин открыт."],
    "store":["This store sells clothes.","В этом магазине продают одежду."],
    "pay":["Can I pay by card?","Можно оплатить картой?"],
    "cash":["I do not have cash.","У меня нет наличных."],
    "card":["Here is my bank card.","Вот моя банковская карта."],
    "expensive":["This phone is too expensive.","Этот телефон слишком дорогой."],
    "size":["What size do you need?","Какой размер тебе нужен?"],
    "receipt":["Keep the receipt, please.","Пожалуйста, сохрани чек."],
    "cheese":["Would you like some cheese?","Хочешь немного сыра?"],
    "egg":["I eat an egg for breakfast.","Я ем яйцо на завтрак."],
    "meat":["We need meat for dinner.","Нам нужно мясо на ужин."],
    "fish":["I cook fish with rice.","Я готовлю рыбу с рисом."],
    "chicken":["The chicken is in the oven.","Курица в духовке."],
    "rice":["We have rice for lunch.","На обед у нас рис."],
    "banana":["She eats a banana every morning.","Она ест банан каждое утро."],
    "dinner":["Dinner is at seven.","Ужин в семь."],
    "one":["I have one brother.","У меня один брат."],
    "two":["Two children are playing.","Двое детей играют."],
    "three":["The lesson starts in three minutes.","Урок начнётся через три минуты."],
    "four":["There are four chairs in the room.","В комнате четыре стула."],
    "five":["I get up at five.","Я встаю в пять."],
    "six":["The shop closes at six.","Магазин закрывается в шесть."],
    "seven":["We have dinner at seven.","Мы ужинаем в семь."],
    "eight":["The bus comes at eight.","Автобус приходит в восемь."],
    "nine":["The meeting is at nine.","Встреча в девять."],
    "ten":["Please wait ten minutes.","Пожалуйста, подожди десять минут."],
    "twenty":["The ticket costs twenty euros.","Билет стоит двадцать евро."],
    "hundred":["The book has one hundred pages.","В книге сто страниц."],
    "yesterday":["I was at home yesterday.","Вчера я был дома."],
    "afternoon":["I work in the afternoon.","Я работаю днём."],
    "evening":["We watch a film in the evening.","Вечером мы смотрим фильм."],
    "hour":["The journey takes one hour.","Поездка занимает один час."],
    "minute":["Wait a minute, please.","Подожди минуту, пожалуйста."],
    "Monday":["I work on Monday.","Я работаю в понедельник."],
    "Sunday":["We visit our parents on Sunday.","В воскресенье мы навещаем родителей."],
    "wake up":["I wake up at seven.","Я просыпаюсь в семь."],
    "get up":["I get up and make breakfast.","Я встаю и готовлю завтрак."],
    "wash":["Wash your hands, please.","Пожалуйста, вымой руки."],
    "eat":["We eat dinner together.","Мы ужинаем вместе."],
    "drink":["Drink some water.","Выпей немного воды."],
    "write":["Please write your name here.","Пожалуйста, напиши здесь своё имя."],
    "walk":["We walk in the park every day.","Мы гуляем в парке каждый день."],
    "clean":["I clean the kitchen after dinner.","Я убираю кухню после ужина."],
    "kindergarten":["The children go to kindergarten.","Дети ходят в детский сад."],
    "city":["This city is very beautiful.","Этот город очень красивый."],
    "left":["Turn left at the next street.","На следующей улице поверни налево."],
    "right":["The bank is on the right.","Банк справа."],
    "hot":["The tea is too hot.","Чай слишком горячий."],
    "where":["Where is the nearest shop?","Где ближайший магазин?"],
    "when":["When does the train leave?","Когда отправляется поезд?"],
    "forty":["My father is forty years old.","Моему отцу сорок лет."],
    "fifty":["The room has fifty chairs.","В комнате пятьдесят стульев."],
    "sixty":["The bus leaves in sixty minutes.","Автобус отправится через шестьдесят минут."],
    "seventy":["The book costs seventy euros.","Книга стоит семьдесят евро."],
    "eighty":["There are eighty people here.","Здесь восемьдесят человек."],
    "ninety":["The lesson lasts ninety minutes.","Урок длится девяносто минут."],
    "thousand":["The city has one thousand new homes.","В городе тысяча новых домов."],
    "April":["My birthday is in April.","Мой день рождения в апреле."],
    "May":["The weather is warm in May.","В мае тёплая погода."],
    "June":["We have a holiday in June.","В июне у нас отпуск."],
    "July":["July is usually hot here.","Здесь в июле обычно жарко."],
    "August":["We travel in August.","Мы путешествуем в августе."],
    "September":["School starts in September.","Школа начинается в сентябре."],
    "October":["The leaves are yellow in October.","В октябре листья жёлтые."],
    "November":["It is often cold in November.","В ноябре часто холодно."],
    "December":["December is the last month of the year.","Декабрь — последний месяц года."],
    "date":["What is the date today?","Какое сегодня число?"],
    "year":["This year is very busy.","Этот год очень насыщенный."],
    "week":["I work four days a week.","Я работаю четыре дня в неделю."],
    "weekend":["We relax at the weekend.","На выходных мы отдыхаем."],
    "excuse me":["Excuse me, where is the station?","Извините, где находится станция?"],
    "welcome":["You are welcome.","Пожалуйста (в ответ на благодарность)."],
    "aunt":["My aunt lives near us.","Моя тётя живёт рядом с нами."],
    "uncle":["My uncle drives a bus.","Мой дядя водит автобус."],
    "cousin":["My cousin is the same age as me.","Мой двоюродный брат одного со мной возраста."],
    "grandparents":["My grandparents live in a small house.","Мои бабушка и дедушка живут в небольшом доме."],
    "children":["The children are playing outside.","Дети играют на улице."],
    "married":["They are married.","Они женаты."],
    "relative":["A relative is visiting us today.","Сегодня нас навещает родственник."],
    "floor":["The keys are on the floor.","Ключи на полу."],
    "wall":["There is a clock on the wall.","На стене висят часы."],
    "lamp":["Turn on the lamp, please.","Включи лампу, пожалуйста."],
    "fridge":["The milk is in the fridge.","Молоко в холодильнике."],
    "mirror":["Look in the mirror.","Посмотри в зеркало."],
    "garden":["The children play in the garden.","Дети играют в саду."],
    "manager":["The manager will call you.","Менеджер тебе позвонит."],
    "customer":["The customer needs help.","Клиенту нужна помощь."],
    "start":["The film starts at eight.","Фильм начинается в восемь."],
    "finish":["I finish work at five.","Я заканчиваю работу в пять."],
    "early":["We arrived early.","Мы приехали рано."],
    "late":["Sorry, I am late.","Извини, я опоздал."],
    "schedule":["My schedule is different every week.","Моё расписание меняется каждую неделю."],
    "supermarket":["I buy food at the supermarket.","Я покупаю продукты в супермаркете."],
    "basket":["Put the apples in the basket.","Положи яблоки в корзину."],
    "bottle":["Can I have a bottle of water?","Можно мне бутылку воды?"],
    "kilo":["I need a kilo of potatoes.","Мне нужен килограмм картофеля."],
    "try":["Can I try this jacket on?","Можно примерить эту куртку?"],
    "change":["Here is your change.","Вот ваша сдача."],
    "open":["The supermarket is open now.","Супермаркет сейчас открыт."],
    "tea":["Would you like tea or coffee?","Ты хочешь чай или кофе?"],
    "coffee":["I drink coffee in the morning.","Я пью кофе утром."],
    "juice":["The children want orange juice.","Дети хотят апельсиновый сок."],
    "potato":["We need potatoes for dinner.","Нам нужен картофель на ужин."],
    "tomato":["Cut the tomato into pieces.","Нарежь помидор на кусочки."],
    "soup":["The soup is hot.","Суп горячий."],
    "fruit":["Eat more fresh fruit.","Ешь больше свежих фруктов."],
    "eleven":["The train leaves at eleven.","Поезд отправляется в одиннадцать."],
    "twelve":["It is twelve o'clock.","Сейчас двенадцать часов."],
    "Tuesday":["We have English on Tuesday.","У нас английский во вторник."],
    "Wednesday":["The shop is closed on Wednesday.","Магазин закрыт в среду."],
    "sleep":["The baby sleeps well at night.","Малыш хорошо спит ночью."],
    "cook":["I cook dinner every evening.","Я готовлю ужин каждый вечер."],
    "read":["I read a book before bed.","Я читаю книгу перед сном."],
    "drive":["I drive to work.","Я езжу на работу на машине."],
    "play":["The children play together.","Дети играют вместе."],
    "listen":["Listen to this short dialogue.","Послушай этот короткий диалог."],
    "street":["Our house is on this street.","Наш дом на этой улице."],
    "road":["The road is busy today.","Сегодня на дороге оживлённое движение."],
    "station":["The station is near the city centre.","Станция находится рядом с центром города."],
    "airport":["We arrived at the airport early.","Мы приехали в аэропорт рано."],
    "train":["The train is late today.","Сегодня поезд опаздывает."],
    "bus":["I take the bus to work.","Я езжу на работу на автобусе."],
    "ticket":["I need two tickets, please.","Мне нужны два билета, пожалуйста."],
    "tired":["I am tired after work.","Я устал после работы."],
    "hungry":["Are you hungry?","Ты голоден?"],
    "thirsty":["The children are thirsty.","Дети хотят пить."],
    "easy":["This exercise is easy.","Это упражнение лёгкое."],
    "difficult":["This question is difficult.","Этот вопрос трудный."],
    "slow":["Please speak slowly.","Пожалуйста, говори медленно."],
    "fast":["This train is very fast.","Этот поезд очень быстрый."],
    "ceiling":["The lamp is on the ceiling.","Лампа находится на потолке."],
    "stairs":["Be careful on the stairs.","Будь осторожен на лестнице."],
    "thirteen":["She is thirteen years old.","Ей тринадцать лет."],
    "fourteen":["The bus arrives in fourteen minutes.","Автобус прибудет через четырнадцать минут."],
    "fifteen":["The lesson starts in fifteen minutes.","Урок начнётся через пятнадцать минут."],
    "thirty":["My mother is thirty years old.","Моей маме тридцать лет."],
    "Thursday":["I have a meeting on Thursday.","У меня встреча в четверг."],
    "Friday":["We finish early on Friday.","В пятницу мы заканчиваем рано."],
    "Saturday":["The children are at home on Saturday.","В субботу дети дома."],
    "run":["I run in the park.","Я бегаю в парке."],
    "swim":["We swim in the summer.","Летом мы плаваем."],
    "watch":["We watch TV after dinner.","Мы смотрим телевизор после ужина."],
    "hotel":["Our hotel is near the beach.","Наш отель рядом с пляжем."],
    "bank":["The bank opens at nine.","Банк открывается в девять."],
    "park":["Let's meet in the park.","Давай встретимся в парке."],
    "school":["The school is near our house.","Школа находится рядом с нашим домом."],
    "beautiful":["It is a beautiful day.","Сегодня прекрасный день."],
    "cold":["It is cold outside.","На улице холодно."],
    "sixteen":["My brother is sixteen.","Моему брату шестнадцать лет."],
    "seventeen":["There are seventeen students in the class.","В классе семнадцать учеников."],
    "eighteen":["My sister is eighteen years old.","Моей сестре восемнадцать лет."],
    "nineteen":["There are nineteen books on the shelf.","На полке девятнадцать книг."],
    "January":["January is a cold month here.","Здесь январь — холодный месяц."],
    "February":["February has twenty-eight days.","В феврале двадцать восемь дней."],
    "March":["Spring starts in March.","Весна начинается в марте."],
    "museum":["We visited the museum yesterday.","Вчера мы посетили музей."],
    "restaurant":["The restaurant is full tonight.","Сегодня вечером ресторан полон."],
    "pharmacy":["The pharmacy is next to the bank.","Аптека рядом с банком."],
    "young":["My sister is young.","Моя сестра молодая."],
    "old":["This house is very old.","Этот дом очень старый."],
    "study":["I study English every day.","Я изучаю английский каждый день."],
    "travel":["We love to travel by train.","Мы любим путешествовать на поезде."],
    "library":["I borrow books from the library.","Я беру книги в библиотеке."],
    "cinema":["Let's go to the cinema.","Давай пойдём в кино."],
    "strong":["He is strong and healthy.","Он сильный и здоровый."],
    "weak":["I feel weak today.","Сегодня я чувствую слабость."],
    "warm":["The room is warm and quiet.","В комнате тепло и тихо."],
    "man":["The man is waiting outside.","Мужчина ждёт снаружи."],
    "woman":["The woman is talking on the phone.","Женщина разговаривает по телефону."],
    "together":["We cook dinner together.","Мы вместе готовим ужин."],
    "nephew":["My nephew is five years old.","Моему племяннику пять лет."],
    "niece":["My niece likes drawing.","Моя племянница любит рисовать."],
    "adult":["Every adult needs rest.","Каждому взрослому нужен отдых."],
    "roof":["The roof is covered with snow.","Крыша покрыта снегом."],
    "balcony":["We have flowers on the balcony.","У нас на балконе цветы."],
    "light":["Turn off the light, please.","Выключи свет, пожалуйста."],
    "cupboard":["The cups are in the cupboard.","Чашки в шкафу."],
    "shower":["I take a shower in the morning.","Я принимаю душ утром."],
    "towel":["Here is a clean towel.","Вот чистое полотенце."],
    "blanket":["The baby needs a warm blanket.","Малышу нужно тёплое одеяло."],
    "shelf":["The books are on the shelf.","Книги на полке."],
    "drawer":["The keys are in the drawer.","Ключи в выдвижном ящике."],
    "pillow":["I need another pillow.","Мне нужна ещё одна подушка."],
    "curtain":["Please open the curtain.","Пожалуйста, открой занавеску."],
    "sink":["The plates are in the sink.","Тарелки в раковине."],
    "oven":["The bread is in the oven.","Хлеб в духовке."],
    "worker":["The worker is fixing the door.","Рабочий чинит дверь."],
    "team":["Our team works well together.","Наша команда хорошо работает вместе."],
    "task":["This task is easy.","Эта задача простая."],
    "plan":["We have a plan for today.","У нас есть план на сегодня."],
    "answer":["I know the answer.","Я знаю ответ."],
    "question":["Can I ask a question?","Можно задать вопрос?"],
    "problem":["We have a small problem.","У нас небольшая проблема."],
    "ready":["Dinner is ready.","Ужин готов."],
    "salary":["My salary comes at the end of the month.","Зарплата приходит в конце месяца."],
    "document":["Please sign this document.","Пожалуйста, подпиши этот документ."],
    "report":["I finished the report.","Я закончил отчёт."],
    "cashier":["The cashier gave me a receipt.","Кассир дал мне чек."],
    "discount":["This shop has a discount today.","Сегодня в этом магазине скидка."],
    "sale":["These shoes are on sale.","Эта обувь продаётся со скидкой."],
    "wallet":["My wallet is in my bag.","Мой кошелёк в сумке."],
    "weight":["What is the weight of this bag?","Какой вес у этой сумки?"],
    "fresh":["We buy fresh vegetables.","Мы покупаем свежие овощи."],
    "market":["The market is busy on Saturday.","По субботам на рынке много людей."],
    "list":["I made a shopping list.","Я составил список покупок."],
    "total":["The total is ten euros.","Итого десять евро."],
    "piece":["Can I have one piece of cake?","Можно мне один кусочек торта?"],
    "closed":["The bank is closed today.","Сегодня банк закрыт."],
    "available":["This size is not available.","Этого размера нет в наличии."],
    "onion":["Cut the onion, please.","Пожалуйста, нарежь лук."],
    "carrot":["The soup needs a carrot.","Для супа нужна морковь."],
    "pot":["The soup is in the pot.","Суп в кастрюле."],
    "salad":["I make a fresh salad.","Я готовлю свежий салат."],
    "butter":["Put some butter on the bread.","Намажь немного масла на хлеб."],
    "sugar":["I take tea without sugar.","Я пью чай без сахара."],
    "salt":["Add a little salt.","Добавь немного соли."],
    "delicious":["This soup is delicious.","Этот суп очень вкусный."],
    "beef":["We have beef for dinner.","На ужин у нас говядина."],
    "pork":["He does not eat pork.","Он не ест свинину."],
    "flour":["We need flour to make bread.","Для приготовления хлеба нужна мука."],
    "honey":["I like honey in my tea.","Я люблю мёд в чае."],
    "pepper":["Add black pepper to the soup.","Добавь в суп чёрный перец."],
    "cucumber":["Cut the cucumber into slices.","Нарежь огурец кружочками."],
    "grape":["This grape is very sweet.","Эта виноградина очень сладкая."],
    "strawberry":["The children like strawberries.","Дети любят клубнику."],
    "pasta":["We have pasta for lunch.","На обед у нас макароны."],
    "meal":["Breakfast is my favourite meal.","Завтрак — мой любимый приём пищи."],
    "twenty-one":["She is twenty-one years old.","Ей двадцать один год."],
    "thirty-one":["My brother is thirty-one.","Моему брату тридцать один год."],
    "first":["This is my first lesson.","Это мой первый урок."],
    "second":["Wait a second, please.","Подожди секунду, пожалуйста."],
    "zero":["The temperature is zero today.","Сегодня температура ноль градусов."],
    "half":["I need half an hour.","Мне нужно полчаса."],
    "month":["We have a holiday next month.","В следующем месяце у нас отпуск."],
    "calendar":["Write the date on the calendar.","Запиши дату в календаре."],
    "now":["I am busy now.","Я сейчас занят."],
    "soon":["The bus will arrive soon.","Автобус скоро приедет."],
    "make":["I make breakfast for my family.","Я готовлю завтрак для семьи."],
    "take":["Take your phone with you.","Возьми телефон с собой."],
    "give":["Please give me the key.","Пожалуйста, дай мне ключ."],
    "bring":["Bring your book tomorrow.","Принеси свою книгу завтра."],
    "remember":["Remember to call your mother.","Не забудь позвонить маме."],
    "forget":["Do not forget your keys.","Не забудь ключи."],
    "wait":["Please wait here.","Пожалуйста, подожди здесь."],
    "carry":["Can you carry this bag?","Ты можешь нести эту сумку?"],
    "choose":["Choose a colour you like.","Выбери цвет, который тебе нравится."],
    "find":["I cannot find my phone.","Я не могу найти телефон."],
    "leave":["We leave home at eight.","Мы выходим из дома в восемь."],
    "meet":["Let's meet after work.","Давай встретимся после работы."],
    "move":["We want to move to a new house.","Мы хотим переехать в новый дом."],
    "show":["Can you show me the way?","Можешь показать мне дорогу?"],
    "use":["I use this app every day.","Я пользуюсь этим приложением каждый день."],
    "visit":["We visit our friends on Sunday.","В воскресенье мы навещаем друзей."],
    "corner":["The shop is on the corner.","Магазин находится на углу."],
    "crossing":["Use the crossing to cross the road.","Переходи дорогу по пешеходному переходу."],
    "bridge":["The bridge is over the river.","Мост проходит над рекой."],
    "traffic":["There is a lot of traffic today.","Сегодня на дорогах много машин."],
    "subway":["We take the subway to work.","Мы ездим на работу на метро."],
    "entrance":["The entrance is on the left.","Вход слева."],
    "exit":["Where is the exit?","Где выход?"],
    "address":["What is your address?","Какой у тебя адрес?"],
    "trip":["We are planning a trip.","Мы планируем поездку."],
    "journey":["The journey takes two hours.","Путь занимает два часа."],
    "near":["The school is near my home.","Школа рядом с моим домом."],
    "far":["The airport is far from here.","Аэропорт далеко отсюда."],
    "between":["The bank is between the shop and the cafe.","Банк находится между магазином и кафе."],
    "behind":["The car is behind the house.","Машина находится за домом."],
    "sad":["She is sad today.","Сегодня ей грустно."],
    "angry":["Please do not be angry.","Пожалуйста, не сердись."],
    "afraid":["The child is afraid of dogs.","Ребёнок боится собак."],
    "nice":["It is nice to meet you.","Приятно познакомиться."],
    "kind":["Our neighbour is very kind.","Наш сосед очень добрый."],
    "different":["We have different ideas.","У нас разные идеи."],
    "same":["We live in the same city.","Мы живём в одном городе."],
    "dirty":["Your shoes are dirty.","Твои ботинки грязные."],
    "excited":["The children are excited about the trip.","Дети в восторге от поездки."],
    "worried":["I am worried about my friend.","Я беспокоюсь о своём друге."],
    "bored":["The children are bored at home.","Детям скучно дома."],
    "comfortable":["This chair is very comfortable.","Этот стул очень удобный."],
    "careful":["Be careful with the hot tea.","Осторожно с горячим чаем."],
    "dangerous":["This road is dangerous at night.","Эта дорога опасна ночью."],
    "quiet":["The room is quiet now.","Сейчас в комнате тихо."],
    "noisy":["The street is noisy in the morning.","Утром на улице шумно."],
    "broom":["I keep the broom behind the kitchen door.","Я храню метлу за кухонной дверью."],
    "dustpan":["Use the dustpan to collect the dust.","Используй совок, чтобы собрать пыль."],
    "hammer":["He used a hammer to fix the chair.","Он использовал молоток, чтобы починить стул."],
    "kettle":["The kettle is boiling in the kitchen.","Чайник кипит на кухне."],
    "ladle":["She served the soup with a ladle.","Она разлила суп половником."],
    "mop":["Please wash the floor with a mop.","Пожалуйста, вымой пол шваброй."],
    "sponge":["I cleaned the table with a wet sponge.","Я вытер стол влажной губкой."],
    "whisk":["Beat the eggs with a whisk.","Взбей яйца венчиком."],
    "bucket":["The bucket is full of clean water.","Ведро наполнено чистой водой."]
,
    "scissors":["These scissors are very sharp.","Эти ножницы очень острые."],
    "screwdriver":["I need a screwdriver to fix the handle.","Мне нужна отвёртка, чтобы починить ручку."],
    "paintbrush":["She used a paintbrush to paint the wall.","Она использовала кисть, чтобы покрасить стену."],
    "stapler":["The stapler is next to the computer.","Степлер лежит рядом с компьютером."],
    "tape":["Use some tape to close the box.","Используй скотч, чтобы заклеить коробку."]
,
    "apron":["She put on an apron before cooking.","Она надела фартук перед приготовлением еды."]
  };
  const CHUNK_SIZE=8;
  const words=()=>API?API.words:[];
  if(Vocabulary&&API){Vocabulary.registerLevel('a1',API.words);migrateReviewItems();window.FamilyEnglishSRS?.importLegacy('a1',API.words,reviewItems);window.FamilyEnglishSRS?.importLegacy('a1-course',API.words,API.getProgress());}
  const groupWords=i=>words().filter(w=>w.category===categories[i]);
  const sessionWords=()=>reviewSession?reviewQueue:groupWords(active).slice(chunkStart,chunkStart+CHUNK_SIZE);
  const read=k=>{try{return JSON.parse(localStorage.getItem(k)||'{}')||{};}catch(e){return {}; }};
  const readingDone=()=>{const p=read('familyCenterEnglishReading_v1');return Array.from({length:12},(_,i)=>p[i]&&p[i].done).every(Boolean);};
  const allDone=()=>categories.every((_,i)=>state[i]&&state[i].done);
  const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(state));}catch(e){}window.dispatchEvent(new CustomEvent('family-english-progress'));};
  const speak=value=>{if(!('speechSynthesis'in window))return;window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(value);u.lang='en-US';u.rate=.8;const v=speechSynthesis.getVoices().find(x=>/^en(-|_)/i.test(x.lang));if(v)u.voice=v;speechSynthesis.speak(u);};
  function render(){
    const list=$('english-units-list');if(!list)return;
    const done=categories.filter((_,i)=>state[i]&&state[i].done).length;
    $('english-units-progress').textContent='Темы пройдены: '+done+' из '+categories.length;
    $('english-units-bar').style.width=Math.round(done/categories.length*100)+'%';
    $('english-units-lock').textContent=readingDone()?'Темы открываются по порядку. Сначала изучаем слова, затем проверяем их в коротком тесте.':'Сначала заверши 12 уроков этапа «Звуки и чтение». После этого тематические уроки откроются.';
    list.innerHTML='';
    categories.forEach((name,i)=>{
      const complete=!!(state[i]&&state[i].done);
      const unlocked=readingDone()&&(i===0||categories.slice(0,i).every((_,n)=>state[n]&&state[n].done));
      const b=document.createElement('button');b.type='button';b.className=complete?'success':'secondary';b.disabled=!unlocked;
      b.style.cssText='height:auto;min-height:48px;padding:10px;text-align:left;display:flex;justify-content:space-between;align-items:center;gap:8px;';
      const left=document.createElement('span'),right=document.createElement('small');
      left.textContent=(complete?'✓ ':unlocked?'▶ ':'🔒 ')+(i+1)+'. '+name;
      const offset=state[i]&&state[i].offset||0;
      right.textContent=complete?'Пройдено':unlocked?(offset?Math.min(offset,groupWords(i).length)+'/'+groupWords(i).length+' слов':'Начать • '+groupWords(i).length+' слов'):'Закрыто';
      b.append(left,right);b.addEventListener('click',()=>open(i));list.appendChild(b);
    });
  }
  function open(i){
    reviewSession=false;reviewQueue=[];active=i;cardIndex=0;chunkStart=state[i]&&state[i].offset||0;phase='cards';revealed=false;
    $('english-units-stage').style.display='block';
    $('english-units-title').textContent=categories[i];
    showCard();$('english-units-stage').scrollIntoView({behavior:'smooth',block:'start'});
  }
  function showCard(){
    const group=sessionWords(),w=group[cardIndex];
    $('english-units-status').textContent='Слова '+(cardIndex+1)+' из '+group.length;
    $('english-units-word').textContent=w.word;$('english-units-hint').textContent='['+w.hint+']';
    $('english-units-translation').textContent=w.translation;$('english-units-translation').style.display='none';
    const example=EXAMPLES[w.word.toLowerCase()];
    let exampleNode=document.getElementById('english-units-example');
    if(!exampleNode){exampleNode=document.createElement('p');exampleNode.id='english-units-example';exampleNode.style.cssText='font-size:13px;line-height:1.45;margin:8px 0;color:var(--muted);';$('english-units-translation').insertAdjacentElement('afterend',exampleNode);}
    exampleNode.textContent=example?'Пример: '+example[0]+' — '+example[1]:'';
    exampleNode.style.display='none';
    $('english-units-actions').innerHTML='';
    $('english-units-audio').onclick=()=>speak(w.word);
    const reveal=document.createElement('button');reveal.type='button';reveal.className='primary';reveal.textContent='Показать перевод';
    reveal.onclick=()=>{if(revealed)return;revealed=true;$('english-units-translation').style.display='block';if(example)$('english-units-example').style.display='block';$('english-units-actions').innerHTML='';rating('🔁 Повторить',false);rating('✓ Знаю',true);};
    $('english-units-actions').appendChild(reveal);
  }
  function rating(label,known){
    const b=document.createElement('button');b.type='button';b.className=known?'success':'secondary';b.textContent=label;
    b.onclick=()=>{const w=sessionWords()[cardIndex];API.markKnown(w.index,known);updateWordReview(w,known);cardIndex++;revealed=false;if(cardIndex>=sessionWords().length)startQuiz();else showCard();};
    $('english-units-actions').appendChild(b);
  }
  function startQuiz(){
    phase='quiz';
    const currentChunk=sessionWords();
    quiz=currentChunk.slice();
    // Keep every vocabulary checkpoint meaningful: a short final chunk is
    // tested together with words from the immediately preceding chunk.
    if(!reviewSession&&quiz.length<5&&chunkStart>0){
      const reviewCount=Math.min(5-quiz.length,chunkStart);
      quiz=groupWords(active).slice(chunkStart-reviewCount,chunkStart).concat(quiz);
    }
    quiz=quiz.sort(()=>Math.random()-.5).slice(0,5);
    quizIndex=0;score=0;question();
  }
  function question(){
    const body=$('english-units-actions');body.innerHTML='';
    if(quizIndex>=quiz.length){finish();return;}
    const current=quiz[quizIndex];$('english-units-status').textContent='Проверка: вопрос '+(quizIndex+1)+' из '+quiz.length;
    $('english-units-word').textContent=current.word;$('english-units-hint').textContent='Выбери правильный перевод';$('english-units-translation').style.display='none';
    const options=[current.translation];
    (reviewSession?words():groupWords(active)).filter(x=>x.index!==current.index).sort(()=>Math.random()-.5).forEach(x=>{if(options.length<Math.min(4,quiz.length+1)&&!options.includes(x.translation))options.push(x.translation);});
    options.sort(()=>Math.random()-.5);
    options.forEach(value=>{const b=document.createElement('button');b.type='button';b.className='secondary';b.textContent=value;b.onclick=()=>{const ok=value===current.translation;if(ok)score++;else updateWordReview(current,false);Array.from(body.querySelectorAll('button')).forEach(x=>x.disabled=true);b.style.background=ok?'#16a34a':'#dc2626';b.style.color='white';const feedback=document.createElement('p');feedback.textContent=ok?'Верно!':'Правильный ответ: '+current.translation;body.appendChild(feedback);const next=document.createElement('button');next.type='button';next.className='primary';next.textContent='Дальше';next.onclick=()=>{quizIndex++;question();};body.appendChild(next);};body.appendChild(b);});
    $('english-units-audio').onclick=()=>speak(current.word);
  }
  function finish(){
    const passed=score>=Math.ceil(quiz.length*.8);
    if(reviewSession){
      window.FamilyEnglishStats?.record({type:'vocabulary-review',title:'Повторение слов A1',score,total:quiz.length,passed});
      $('english-units-status').textContent='Повторение завершено';$('english-units-word').textContent=score+' из '+quiz.length;
      $('english-units-hint').textContent=passed?'Отлично! Повторение пройдено.':'Ошибочные слова вернутся через 10 минут. Продолжай небольшими шагами.';
      $('english-units-translation').style.display='none';$('english-units-actions').innerHTML='';
      const close=document.createElement('button');close.type='button';close.className='primary';close.textContent='Завершить повторение';close.onclick=()=>{$('english-units-stage').style.display='none';reviewSession=false;reviewQueue=[];renderReviewControls();};
      $('english-units-actions').appendChild(close);renderReviewControls();return;
    }
    window.FamilyEnglishStats?.record({type:'vocabulary-test',title:categories[active],score,total:quiz.length,passed});
    $('english-units-status').textContent='Результат теста';
    $('english-units-word').textContent=score+' из '+quiz.length;
    $('english-units-hint').textContent=passed?'Тема зачтена! Следующая тема открыта.':'Нужно не менее 80%. Повтори слова и попробуй ещё раз.';
    $('english-units-translation').style.display='none';$('english-units-actions').innerHTML='';
    const b=document.createElement('button');b.type='button';b.className=passed?'success':'secondary';b.textContent=passed?(active===categories.length-1?'Завершить словарь A1':'Следующая тема →'):'Повторить тест';
    b.onclick=()=>{if(passed){const nextOffset=chunkStart+sessionWords().length;const complete=nextOffset>=groupWords(active).length;state[active]=complete?{done:true,score,completedAt:new Date().toISOString()}:{done:false,offset:nextOffset};save();render();if(complete){if(active<categories.length-1)open(active+1);else{$('english-units-stage').style.display='none';}}else{open(active);}}else{startQuiz();}};
    $('english-units-actions').appendChild(b);
  }
  $('english-units-close')?.addEventListener('click',()=>{$('english-units-stage').style.display='none';reviewSession=false;reviewQueue=[];});
  $('english-units-review-start')?.addEventListener('click',startWordReview);
  document.addEventListener('DOMContentLoaded',()=>{render();renderReviewControls();});render();renderReviewControls();
  window.addEventListener('focus',renderReviewControls);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)renderReviewControls();});
  window.addEventListener('storage',render);window.addEventListener('family-english-progress',render);
  window.FamilyEnglishUnits={allDone,completed:()=>categories.filter((_,i)=>state[i]&&state[i].done).length,total:categories.length};
})();