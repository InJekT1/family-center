(()=>{'use strict';
const KEY='familyCenterEnglishB2_v1',EXAM='familyCenterEnglishB2Exam_v1',MISTAKES='familyCenterEnglishB2Mistakes_v1',DRAFTS='familyCenterEnglishB2Drafts_v1',WORDS='familyCenterEnglishB2Words_v1';
const $=id=>document.getElementById(id),read=(k,f={})=>{try{return JSON.parse(localStorage.getItem(k)||'null')??f}catch(e){return f}},write=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}},shuffle=a=>{const x=a.slice();for(let i=x.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[x[i],x[j]]=[x[j],x[i]]}return x};
const grammar=[
 {
  "title": "Mixed conditionals",
  "goal": "Связывай прошлое условие с нынешним результатом и наоборот.",
  "theory": "Связывай прошлое условие с нынешним результатом и наоборот.",
  "examples": [
   [
    "If the supplier had confirmed the figures, we would have approved the budget by now.",
    "Если бы поставщик подтвердил цифры, мы бы уже утвердили бюджет."
   ],
   [
    "If the team were better prepared, it would not have missed yesterday’s deadline.",
    "Если бы команда была подготовлена лучше, она бы не пропустила вчерашний срок."
   ]
  ],
  "qs": [
   [
    "If I had taken that job, I ___ in London now.",
    [
     "would live",
     "would have lived",
     "will live"
    ],
    "would live",
    "Прошлое условие — нынешний результат."
   ],
   [
    "If she were more careful, she ___ the mistake yesterday.",
    [
     "would not have made",
     "will not make",
     "did not make"
    ],
    "would not have made",
    "Нынешняя характеристика — гипотетическое прошлое."
   ],
   [
    "If he ___ the train, he would be here now.",
    [
     "had caught",
     "caught",
     "would catch"
    ],
    "had caught",
    "Past Perfect в условной части."
   ],
   [
    "If I were less shy, I ___ for the role last month.",
    [
     "would have applied",
     "will apply",
     "applied"
    ],
    "would have applied",
    "Настоящая черта влияет на гипотетическое прошлое."
   ],
   [
    "I would feel better now if I ___ more yesterday.",
    [
     "had slept",
     "sleep",
     "would sleep"
    ],
    "had slept",
    "Past Perfect обозначает прошлое условие."
   ]
  ]
 },
 {
  "title": "Inversion for emphasis",
  "goal": "В формальном стиле Never/Rarely/Not only/Hardly в начале вызывают инверсию вспомогательного глагола.",
  "theory": "В формальном стиле Never/Rarely/Not only/Hardly в начале вызывают инверсию вспомогательного глагола.",
  "examples": [
   [
    "Rarely do local authorities publish such detailed evaluation criteria.",
    "Муниципальные органы редко публикуют настолько подробные критерии оценки."
   ],
   [
    "Not only did the review identify weaknesses, but it also proposed workable safeguards.",
    "Проверка не только выявила слабые места, но и предложила действенные меры защиты."
   ]
  ],
  "qs": [
   [
    "Never ___ such a convincing argument.",
    [
     "have I heard",
     "I have heard",
     "did I heard"
    ],
    "have I heard",
    "Never + auxiliary + subject."
   ],
   [
    "Not only ___ the report, but she presented it.",
    [
     "did she write",
     "she wrote",
     "has she wrote"
    ],
    "did she write",
    "Not only did + subject + base verb."
   ],
   [
    "Hardly ___ when the alarm went off.",
    [
     "had we arrived",
     "we had arrived",
     "did we arrived"
    ],
    "had we arrived",
    "Hardly had + subject + V3."
   ],
   [
    "Rarely ___ so much pressure.",
    [
     "do they face",
     "they face",
     "they are face"
    ],
    "do they face",
    "Rarely требует инверсии."
   ],
   [
    "No sooner had he left ___ the phone rang.",
    [
     "than",
     "when",
     "then"
    ],
    "than",
    "No sooner… than."
   ]
  ]
 },
 {
  "title": "Cleft sentences",
  "goal": "It-cleft и What-cleft выделяют ключевую часть мысли.",
  "theory": "It-cleft и What-cleft выделяют ключевую часть мысли.",
  "examples": [
   [
    "What the committee needs is a clearer account of the long-term costs.",
    "Комитету нужно более ясное описание долгосрочных расходов."
   ],
   [
    "It was the lack of consultation that caused most of the opposition.",
    "Именно отсутствие консультаций вызвало большую часть возражений."
   ]
  ],
  "qs": [
   [
    "___ I need is more time.",
    [
     "What",
     "Which",
     "That what"
    ],
    "What",
    "What-clause выделяет объект."
   ],
   [
    "It was Maya ___ suggested the solution.",
    [
     "who",
     "which",
     "whose"
    ],
    "who",
    "Who относится к человеку."
   ],
   [
    "The reason ___ I left was the noise.",
    [
     "why",
     "which",
     "what"
    ],
    "why",
    "Reason + why."
   ],
   [
    "It was yesterday ___ they announced the result.",
    [
     "that",
     "who",
     "where"
    ],
    "that",
    "It was + focus + that."
   ],
   [
    "What impressed me most ___ his honesty.",
    [
     "was",
     "were",
     "have been"
    ],
    "was",
    "What-clause как единственное подлежащее."
   ]
  ]
 },
 {
  "title": "Advanced passive structures",
  "goal": "Reporting passive, perfect passive infinitive и have/get something done.",
  "theory": "Reporting passive, perfect passive infinitive и have/get something done.",
  "examples": [
   [
    "The contractor is believed to have overstated the expected savings.",
    "Считается, что подрядчик преувеличил ожидаемую экономию."
   ],
   [
    "The archive had its damaged records restored by specialists.",
    "Архив поручил специалистам восстановить повреждённые записи."
   ]
  ],
  "qs": [
   [
    "The painting is believed ___ in the 17th century.",
    [
     "to have been created",
     "to create",
     "being created"
    ],
    "to have been created",
    "Perfect passive infinitive."
   ],
   [
    "I had my laptop ___ yesterday.",
    [
     "repaired",
     "repair",
     "to repair"
    ],
    "repaired",
    "Have + object + V3."
   ],
   [
    "The CEO is said ___ abroad.",
    [
     "to be living",
     "live",
     "living"
    ],
    "to be living",
    "Is said to + infinitive."
   ],
   [
    "They got the windows ___.",
    [
     "replaced",
     "replace",
     "to replacing"
    ],
    "replaced",
    "Get something done."
   ],
   [
    "It ___ that the policy will change.",
    [
     "is expected",
     "expects",
     "is expecting"
    ],
    "is expected",
    "Reporting passive."
   ]
  ]
 },
 {
  "title": "Modal perfects",
  "goal": "Must/might/can’t/should/needn’t have + V3 описывают выводы и сожаления о прошлом.",
  "theory": "Must/might/can’t/should/needn’t have + V3 описывают выводы и сожаления о прошлом.",
  "examples": [
   [
    "The figures must have been checked before publication.",
    "Цифры, должно быть, проверили до публикации."
   ],
   [
    "The team needn’t have booked a larger room; half the seats remained empty.",
    "Команде не нужно было бронировать зал побольше: половина мест осталась пустой."
   ]
  ],
  "qs": [
   [
    "She ___ forgotten the meeting; it is possible.",
    [
     "might have",
     "must to have",
     "can have"
    ],
    "might have",
    "Возможность в прошлом."
   ],
   [
    "You ___ told me earlier.",
    [
     "should have",
     "must have to",
     "need"
    ],
    "should have",
    "Сожаление о прошлом."
   ],
   [
    "He ___ taken the keys: he was abroad.",
    [
     "can’t have",
     "must have",
     "should have"
    ],
    "can’t have",
    "Логически невозможно."
   ],
   [
    "We ___ booked a taxi; the bus was free.",
    [
     "needn’t have",
     "mustn’t have",
     "couldn’t have"
    ],
    "needn’t have",
    "Сделали, но не требовалось."
   ],
   [
    "They ___ reached home by now.",
    [
     "must have",
     "should to have",
     "might to"
    ],
    "must have",
    "Сильный вывод."
   ]
  ]
 },
 {
  "title": "Participle clauses",
  "goal": "Причастные обороты с Having done, being done и V-ing сокращают придаточные.",
  "theory": "Причастные обороты с Having done, being done и V-ing сокращают придаточные.",
  "examples": [
   [
    "Having reviewed the evidence, the panel postponed its decision.",
    "Изучив доказательства, комиссия отложила решение."
   ],
   [
    "The documents submitted after the deadline were excluded from the assessment.",
    "Документы, поданные после срока, не включили в оценку."
   ]
  ],
  "qs": [
   [
    "___ the report, he sent it to the client.",
    [
     "Having finished",
     "Have finished",
     "Finished having"
    ],
    "Having finished",
    "Завершённое ранее действие."
   ],
   [
    "___ by the news, she called her family.",
    [
     "Shocked",
     "Shocking",
     "Having shock"
    ],
    "Shocked",
    "Пассивное значение."
   ],
   [
    "The man ___ at reception is our manager.",
    [
     "waiting",
     "waited",
     "wait"
    ],
    "waiting",
    "Активное причастие."
   ],
   [
    "___ no time, we took a taxi.",
    [
     "There being",
     "Having",
     "Being have"
    ],
    "There being",
    "Формальная конструкция причины."
   ],
   [
    "The files ___ last night are missing.",
    [
     "uploaded",
     "uploading",
     "were upload"
    ],
    "uploaded",
    "Причастие пассивно описывает файлы."
   ]
  ]
 },
 {
  "title": "Reporting verbs",
  "goal": "Admit/deny/recommend + -ing; persuade + object + to; accuse + of; insist that.",
  "theory": "Admit/deny/recommend + -ing; persuade + object + to; accuse + of; insist that.",
  "examples": [
   [
    "The director admitted having overlooked an important warning.",
    "Директор признал, что упустил важное предупреждение."
   ],
   [
    "The residents were persuaded to take part in the consultation.",
    "Жителей убедили принять участие в консультации."
   ]
  ],
  "qs": [
   [
    "He denied ___ the confidential file.",
    [
     "having opened",
     "to open",
     "open"
    ],
    "having opened",
    "Deny + gerund."
   ],
   [
    "They persuaded us ___ another day.",
    [
     "to stay",
     "staying",
     "stay"
    ],
    "to stay",
    "Persuade someone to do."
   ],
   [
    "She accused him ___ the truth.",
    [
     "of hiding",
     "to hide",
     "hide"
    ],
    "of hiding",
    "Accuse of + gerund."
   ],
   [
    "I recommend ___ the instructions first.",
    [
     "reading",
     "to read",
     "read"
    ],
    "reading",
    "Recommend + gerund."
   ],
   [
    "The witness insisted that he ___ innocent.",
    [
     "was",
     "is being",
     "be to"
    ],
    "was",
    "Insist that + clause."
   ]
  ]
 },
 {
  "title": "Articles and abstract nouns",
  "goal": "Нулевой артикль для абстрактных понятий в общем смысле; the — для конкретного; a/an — единичный представитель.",
  "theory": "Нулевой артикль для абстрактных понятий в общем смысле; the — для конкретного; a/an — единичный представитель.",
  "examples": [
   [
    "Reliable information is essential when public decisions affect vulnerable groups.",
    "Надёжная информация необходима, когда государственные решения затрагивают уязвимые группы."
   ],
   [
    "The evidence presented at yesterday’s hearing changed the committee’s position.",
    "Доказательства, представленные на вчерашнем слушании, изменили позицию комитета."
   ]
  ],
  "qs": [
   [
    "___ information you sent was useful.",
    [
     "The",
     "An",
     "—"
    ],
    "The",
    "Конкретная информация."
   ],
   [
    "___ patience is essential.",
    [
     "—",
     "A",
     "The"
    ],
    "—",
    "Общее абстрактное понятие."
   ],
   [
    "She has ___ excellent understanding of economics.",
    [
     "an",
     "a",
     "the"
    ],
    "an",
    "Understanding употреблено исчисляемо."
   ],
   [
    "We visited ___ Netherlands.",
    [
     "the",
     "—",
     "a"
    ],
    "the",
    "Страна во множественном числе."
   ],
   [
    "He was appointed ___ chair of the committee.",
    [
     "—",
     "the",
     "a"
    ],
    "—",
    "Chair как должность."
   ]
  ]
 },
 {
  "title": "Concession and contrast",
  "goal": "Although + clause; despite/in spite of + noun/-ing; however/nevertheless между самостоятельными предложениями.",
  "theory": "Although + clause; despite/in spite of + noun/-ing; however/nevertheless между самостоятельными предложениями.",
  "examples": [
   [
    "Despite considerable opposition, the council approved the revised plan.",
    "Несмотря на серьёзное сопротивление, совет утвердил пересмотренный план."
   ],
   [
    "Although the proposal is expensive, its long-term benefits may justify the investment.",
    "Хотя предложение дорогостоящее, долгосрочная польза может оправдать вложения."
   ]
  ],
  "qs": [
   [
    "___ the heavy rain, the event went ahead.",
    [
     "Despite",
     "Although",
     "However"
    ],
    "Despite",
    "Despite + noun."
   ],
   [
    "Although ___ exhausted, she finished.",
    [
     "she was",
     "was she",
     "being she"
    ],
    "she was",
    "Although + clause."
   ],
   [
    "He is qualified; ___, he lacks experience.",
    [
     "however",
     "although",
     "despite"
    ],
    "however",
    "However связывает предложения."
   ],
   [
    "Whereas I work alone, my partner ___ teamwork.",
    [
     "values",
     "although values",
     "despite value"
    ],
    "values",
    "Whereas + clause."
   ],
   [
    "In spite of ___ late, they let us in.",
    [
     "arriving",
     "we arrived",
     "arrive"
    ],
    "arriving",
    "In spite of + gerund."
   ]
  ]
 },
 {
  "title": "Future in the past and time clauses",
  "goal": "Was due to/was about to/would; после once, until, as soon as в придаточном времени не ставим will.",
  "theory": "Was due to/was about to/would; после once, until, as soon as в придаточном времени не ставим will.",
  "examples": [
   [
    "The scheme was due to begin in April, but the funding was delayed.",
    "Программа должна была начаться в апреле, но финансирование задержали."
   ],
   [
    "Once the inspection has been completed, the building can reopen.",
    "После завершения проверки здание можно будет вновь открыть."
   ]
  ],
  "qs": [
   [
    "The train ___ leave at six, but it was delayed.",
    [
     "was due to",
     "will due to",
     "is due"
    ],
    "was due to",
    "План в прошлом."
   ],
   [
    "I was about to call when you ___.",
    [
     "texted",
     "will text",
     "had text"
    ],
    "texted",
    "Past Simple прерывает действие."
   ],
   [
    "Once you ___ the form, submit it.",
    [
     "have completed",
     "will complete",
     "completed tomorrow"
    ],
    "have completed",
    "Present Perfect в future time clause."
   ],
   [
    "She said she ___ help the following day.",
    [
     "would",
     "will",
     "is going"
    ],
    "would",
    "Future in the past."
   ],
   [
    "Wait until the manager ___.",
    [
     "arrives",
     "will arrive",
     "arrived"
    ],
    "arrives",
    "После until — Present Simple."
   ]
  ]
 }],themes=[["Leadership & strategy",[["delegate","делегировать","The director decided to delegate routine tasks so that the team could focus on the launch.","Директор решил делегировать текущие задачи, чтобы команда могла сосредоточиться на запуске."],["vision","стратегическое видение","Her vision is to make the service accessible to every resident.","Её стратегическая цель — сделать услугу доступной каждому жителю."],["stakeholder","заинтересованная сторона","Each stakeholder was invited to comment before the final decision.","Каждую заинтересованную сторону пригласили высказаться до принятия окончательного решения."],["accountability","ответственность за результат","Clear accountability makes it easier to understand who is responsible for each result.","Чёткая ответственность за результат помогает понять, кто отвечает за каждый итог."],["consensus","согласие","After two hours of discussion, the board finally reached a consensus.","После двух часов обсуждения совет наконец пришёл к согласию."],["benchmark","ориентир","The previous year's figures provide a useful benchmark for measuring progress.","Показатели прошлого года служат полезным ориентиром для оценки прогресса."],["prioritise","расставлять приоритеты","We must prioritise urgent repairs before spending money on decoration.","Нам нужно расставить приоритеты и сначала выполнить срочный ремонт."],["oversee","руководить","A senior engineer will oversee the installation and check its safety.","Старший инженер будет руководить установкой и проверять её безопасность."],["initiative","инициатива","The new recycling initiative has already attracted support from local schools.","Новая инициатива по переработке отходов уже получила поддержку местных школ."],["sustainable","устойчивый","The company needs a sustainable plan rather than a quick temporary fix.","Компании нужен устойчивый план, а не быстрое временное решение."],["succession pipeline","кадровый резерв преемников","The firm built a succession pipeline for senior leadership roles.","Компания создала кадровый резерв для будущих руководителей."],["organisational resilience","устойчивость организации","Organisational resilience depends on adaptable teams.","Устойчивость организации зависит от способности команд адаптироваться."],["resource allocation","распределение ресурсов","Resource allocation should reflect the project's priorities.","Распределение ресурсов должно соответствовать приоритетам проекта."],["decision-making authority","полномочия по принятию решений","The department has decision-making authority over its budget.","Отдел уполномочен принимать решения по своему бюджету."],["stakeholder engagement","взаимодействие с заинтересованными сторонами","Stakeholder engagement began before the policy was drafted.","Взаимодействие с заинтересованными сторонами началось до подготовки проекта политики."]]],["Science & research",[["hypothesis","гипотеза","The researchers tested their hypothesis with a second independent experiment.","Исследователи проверили свою гипотезу с помощью второго независимого эксперимента."],["evidence","доказательства","There is not enough evidence to support such a strong conclusion.","Недостаточно доказательств, чтобы поддержать столь категоричный вывод."],["peer review","экспертная оценка","The article was revised after peer review identified a weakness in the method.","Статью пересмотрели после того, как экспертная оценка выявила слабое место метода."],["findings","результаты","The findings suggest that regular practice improves long-term memory.","Результаты показывают, что регулярная практика улучшает долговременную память."],["bias","предвзятость","The survey may contain bias because only satisfied customers responded.","В опросе может быть предвзятость, поскольку ответили только довольные клиенты."],["replicate","повторить эксперимент","Another laboratory will replicate the experiment to check the results.","Другая лаборатория повторит эксперимент, чтобы проверить результаты."],["variable","переменная","Temperature was the only variable that changed during the trial.","Температура была единственной переменной, которая менялась во время испытания."],["reliable","надёжный","We need a reliable source before sharing this information publicly.","Нам нужен надёжный источник, прежде чем публиковать эту информацию."],["conclusive","окончательный","The available data are not conclusive, so further research is necessary.","Имеющиеся данные не являются окончательными, поэтому нужны дальнейшие исследования."],["sample","образец","The team selected a larger sample to make the survey more representative.","Команда выбрала более крупную выборку, чтобы сделать опрос репрезентативнее."],["longitudinal study","долгосрочное исследование","A longitudinal study followed participants for ten years.","Долгосрочное исследование отслеживало участников в течение десяти лет."],["statistical significance","статистическая значимость","The results did not reach statistical significance.","Результаты не достигли статистической значимости."],["margin of error","предел погрешности","The poll has a margin of error of three percentage points.","Погрешность опроса составляет три процентных пункта."],["empirical evidence","эмпирические данные","The claim needs stronger empirical evidence.","Для подтверждения утверждения нужны более убедительные эмпирические данные."],["research methodology","методология исследования","The paper explains its research methodology in detail.","В статье подробно объясняется методология исследования."]]],["Media & persuasion",[["misleading","вводящий в заблуждение","The headline is misleading because it leaves out the most important detail.","Заголовок вводит в заблуждение, потому что опускает самую важную деталь."],["credible","достоверный","The witness gave a credible account supported by independent records.","Свидетель дал достоверные показания, подтверждённые независимыми документами."],["endorse","публично поддерживать","Several well-known athletes agreed to endorse the safety campaign.","Несколько известных спортсменов согласились публично поддержать кампанию безопасности."],["portray","изображать","The documentary tries to portray rural life without idealising it.","Документальный фильм пытается изобразить сельскую жизнь без идеализации."],["viral","вирусный","The short video went viral after a popular creator shared it.","Короткое видео стало вирусным после того, как им поделился популярный автор."],["scrutiny","тщательная проверка","The proposal came under scrutiny when its costs doubled.","Предложение подверглось тщательной проверке, когда его стоимость удвоилась."],["outlet","издание","The local outlet published a correction the following morning.","Местное издание опубликовало исправление на следующее утро."],["rumour","слух","A rumour about the closure spread before the company made an announcement.","Слух о закрытии распространился ещё до официального заявления компании."],["perspective","точка зрения","From a parent's perspective, the new timetable is much easier to manage.","С точки зрения родителя, новым расписанием гораздо проще управлять."],["substantiate","подтверждать","The investigators could not substantiate the claim with documentary evidence.","Следователи не смогли подтвердить это утверждение документальными доказательствами."],["misleading claim","вводящее в заблуждение утверждение","The article repeated a misleading claim about the figures.","В статье повторили вводящее в заблуждение утверждение о цифрах."],["media literacy","медиаграмотность","Media literacy helps readers evaluate online sources.","Медиаграмотность помогает читателям оценивать интернет-источники."],["information disorder","информационный хаос","The report examines how information disorder spreads.","В отчёте рассматривается распространение информационного хаоса."],["editorial independence","редакционная независимость","Editorial independence is essential to public trust.","Редакционная независимость необходима для общественного доверия."],["algorithmic amplification","алгоритмическое усиление охвата","Algorithmic amplification can make extreme content more visible.","Алгоритмическое усиление охвата может делать экстремальный контент заметнее."]]],["Law & ethics",[["consent","согласие","The form asks for consent before any personal data are collected.","В форме запрашивается согласие до сбора каких-либо персональных данных."],["liable","ответственный по закону","The landlord may be liable for repairs that were ignored for months.","Арендодатель может нести юридическую ответственность за ремонт, который месяцами откладывали."],["legislation","законодательство","New legislation will require employers to publish clearer pay information.","Новое законодательство обяжет работодателей публиковать более понятные сведения об оплате."],["violation","нарушение","The inspection found a serious violation of workplace safety rules.","Проверка выявила серьёзное нарушение правил безопасности на рабочем месте."],["enforce","обеспечивать соблюдение","The agency has the authority to enforce the new standards.","Агентство уполномочено обеспечивать соблюдение новых стандартов."],["ethical","этичный","It would be unethical to use the interview without the participant's permission.","Использовать интервью без разрешения участника было бы неэтично."],["prosecution","обвинение","The prosecution presented documents that contradicted the defendant's account.","Обвинение представило документы, противоречившие версии обвиняемого."],["jurisdiction","юрисдикция","The court questioned whether the case fell within its jurisdiction.","Суд усомнился, относится ли это дело к его юрисдикции."],["amendment","поправка","The amendment clarifies how the existing rule should be applied.","Поправка разъясняет, как следует применять действующее правило."],["precedent","прецедент","The earlier ruling set a precedent for similar disputes.","Предыдущее решение создало прецедент для аналогичных споров."],["statutory requirement","требование закона","The organisation must comply with every statutory requirement.","Организация обязана соблюдать все требования закона."],["legal liability","юридическая ответственность","The contract clarifies legal liability for damages.","Договор разъясняет юридическую ответственность за ущерб."],["regulatory oversight","регуляторный надзор","The sector operates under strict regulatory oversight.","Сектор работает под строгим регуляторным надзором."],["procedural fairness","процессуальная справедливость","Procedural fairness requires consistent decision-making and clear reasons for every outcome.","Процессуальная справедливость требует последовательных решений и понятного обоснования каждого результата."],["enforce a ruling","обеспечить исполнение решения","The authorities are responsible for enforcing the ruling.","Власти отвечают за обеспечение исполнения решения."]]],["Economy & markets",[["revenue","доход","Online sales account for most of the company's annual revenue.","На онлайн-продажи приходится большая часть годового дохода компании."],["expenditure","расходы","The finance team reduced unnecessary expenditure without cutting essential services.","Финансовая команда сократила ненужные расходы, не урезая важные услуги."],["inflation","инфляция","Rising inflation has made everyday shopping more expensive.","Рост инфляции сделал повседневные покупки дороже."],["recession","рецессия","During a recession, households often postpone major purchases.","Во время рецессии семьи часто откладывают крупные покупки."],["incentive","стимул","A tax incentive encouraged businesses to invest in cleaner technology.","Налоговый стимул побудил компании инвестировать в более чистые технологии."],["volatile","нестабильный","The currency remains volatile, so the forecast may change quickly.","Валюта остаётся нестабильной, поэтому прогноз может быстро измениться."],["equity","собственный капитал","The firm raised equity to finance its expansion into new markets.","Компания привлекла собственный капитал для выхода на новые рынки."],["yield","доходность","Investors compared the bond's yield with the return on savings accounts.","Инвесторы сравнили доходность облигации с доходом по сберегательным счетам."],["allocate","распределять","The council will allocate more funds to public transport next year.","В следующем году совет распределит больше средств на общественный транспорт."],["shortfall","дефицит","A shortfall in tax receipts forced the department to revise its budget.","Дефицит налоговых поступлений заставил ведомство пересмотреть бюджет."],["monetary tightening","ужесточение денежно-кредитной политики","Monetary tightening can reduce inflationary pressure.","Ужесточение денежно-кредитной политики может снизить инфляционное давление."],["market volatility","волатильность рынка","Market volatility increased after the announcement.","После объявления волатильность рынка выросла."],["supply-side constraint","ограничение со стороны предложения","A shortage of skilled workers is a supply-side constraint.","Нехватка квалифицированных работников является ограничением со стороны предложения."],["purchasing power","покупательная способность","Higher prices have weakened household purchasing power.","Рост цен ослабил покупательную способность домохозяйств."],["economic downturn","экономический спад","The region is preparing for a possible economic downturn.","Регион готовится к возможному экономическому спаду."]]],["Environment & policy",[["mitigate","смягчать","Planting trees can mitigate the effects of extreme heat in cities.","Посадка деревьев может смягчить последствия сильной жары в городах."],["biodiversity","биоразнообразие","The reserve protects biodiversity by providing habitats for rare species.","Заповедник защищает биоразнообразие, сохраняя места обитания редких видов."],["carbon footprint","углеродный след","Taking the train instead of flying can reduce your carbon footprint.","Поездка на поезде вместо перелёта может уменьшить ваш углеродный след."],["renewable","возобновляемый","The island plans to generate more electricity from renewable sources.","Остров планирует производить больше электроэнергии из возобновляемых источников."],["conservation","охрана природы","Conservation efforts helped the bird population recover.","Меры по охране природы помогли восстановить популяцию птиц."],["degradation","деградация","Soil degradation has reduced the amount of land suitable for farming.","Деградация почвы сократила площадь земель, пригодных для сельского хозяйства."],["resilience","устойчивость","Coastal resilience depends on wetlands, planning and early warnings.","Устойчивость побережья зависит от водно-болотных угодий, планирования и ранних предупреждений."],["regulation","регулирование","The new regulation limits pollution near protected rivers.","Новое регулирование ограничивает загрязнение возле охраняемых рек."],["offset","компенсировать","The company will offset its remaining emissions by funding forest projects.","Компания компенсирует оставшиеся выбросы, финансируя лесные проекты."],["ecosystem","экосистема","A healthy ecosystem depends on the balance between many species.","Здоровая экосистема зависит от баланса между множеством видов."],["biodiversity loss","утрата биоразнообразия","Biodiversity loss threatens the stability of ecosystems.","Утрата биоразнообразия угрожает устойчивости экосистем."],["circular economy","экономика замкнутого цикла","A circular economy aims to reduce waste and reuse materials.","Экономика замкнутого цикла направлена на сокращение отходов и повторное использование материалов."],["ecological footprint","экологический след","The company is measuring its ecological footprint.","Компания измеряет свой экологический след."],["renewable capacity","мощности возобновляемой энергетики","The country plans to expand its renewable capacity.","Страна планирует расширить мощности возобновляемой энергетики."],["mitigation measure","мера по снижению последствий","The report recommends several mitigation measures.","В отчёте рекомендован ряд мер по снижению последствий."]]],["Psychology & behaviour",[["cognitive","когнитивный","Cognitive development is influenced by sleep, nutrition and experience.","На когнитивное развитие влияют сон, питание и жизненный опыт."],["self-regulation","саморегуляция","Self-regulation helps people pause before reacting to a stressful situation.","Саморегуляция помогает людям сделать паузу, прежде чем реагировать на стрессовую ситуацию."],["trigger","вызывать","Loud notifications can trigger stress when someone is trying to concentrate.","Громкие уведомления могут вызывать стресс, когда человек пытается сосредоточиться."],["perception","восприятие","Our perception of risk changes when information is presented emotionally.","Наше восприятие риска меняется, когда информацию подают эмоционально."],["compulsion","навязчивое побуждение","He described the compulsion to check his phone every few minutes.","Он описал навязчивое побуждение проверять телефон каждые несколько минут."],["empathy","эмпатия","Empathy allows a manager to understand how a decision affects the team.","Эмпатия позволяет руководителю понять, как решение влияет на команду."],["habitual","привычный","A habitual late-night routine made it difficult for her to sleep early.","Привычный поздний распорядок мешал ей рано ложиться спать."],["subconscious","подсознательный","The study explored how subconscious associations influence choices.","Исследование изучало, как подсознательные ассоциации влияют на выбор."],["impulse","импульс","He acted on impulse and later regretted sending the message.","Он действовал импульсивно и позже пожалел, что отправил сообщение."],["well-being","благополучие","Regular exercise can improve both physical health and mental well-being.","Регулярные упражнения могут улучшить и физическое здоровье, и психологическое благополучие."],["self-serving bias","эгоцентрическое искажение","Self-serving bias can affect how people explain success.","Эгоцентрическое искажение может влиять на то, как люди объясняют успех."],["cognitive dissonance","когнитивный диссонанс","Cognitive dissonance may lead people to change their beliefs.","Когнитивный диссонанс может побуждать людей менять убеждения."],["intrinsic motivation","внутренняя мотивация","Intrinsic motivation often supports long-term learning.","Внутренняя мотивация часто помогает учиться в долгосрочной перспективе."],["risk perception","восприятие риска","Risk perception differs across age groups.","Восприятие риска различается между возрастными группами."],["group dynamics","групповая динамика","The facilitator observed the group's dynamics.","Ведущий наблюдал за групповой динамикой."]]],["Technology & innovation",[["breakthrough","прорыв","The battery breakthrough could make electric buses cheaper to operate.","Прорыв в разработке аккумуляторов может удешевить эксплуатацию электробусов."],["deployment","внедрение","The deployment of the new system will take place in three stages.","Внедрение новой системы пройдёт в три этапа."],["algorithm","алгоритм","The algorithm ranks results according to relevance and date.","Алгоритм ранжирует результаты по релевантности и дате."],["encryption","шифрование","End-to-end encryption protects messages while they are being transmitted.","Сквозное шифрование защищает сообщения во время передачи."],["scalable","масштабируемый","The platform is scalable and can support twice as many users.","Платформа масштабируема и может обслуживать вдвое больше пользователей."],["obsolete","устаревший","The software became obsolete when the manufacturer stopped supporting it.","Программное обеспечение устарело, когда производитель прекратил его поддержку."],["disrupt","нарушать устоявшееся","A sudden price change could disrupt the supply chain.","Резкое изменение цены может нарушить работу цепочки поставок."],["prototype","прототип","The engineers built a prototype before ordering the expensive components.","Инженеры создали прототип до заказа дорогих компонентов."],["vulnerability","уязвимость","The audit revealed a vulnerability in the account recovery process.","Аудит выявил уязвимость в процессе восстановления учётной записи."],["interoperability","совместимость","Interoperability allows devices from different manufacturers to exchange data.","Совместимость позволяет устройствам разных производителей обмениваться данными."],["machine learning model","модель машинного обучения","The machine learning model was trained on anonymised data.","Модель машинного обучения обучалась на обезличенных данных."],["system architecture","архитектура системы","The revised system architecture is easier to maintain.","Обновлённую архитектуру системы проще поддерживать."],["scalability constraint","ограничение масштабируемости","Storage capacity became a scalability constraint.","Ёмкость хранилища стала ограничением масштабируемости."],["end-to-end encryption","сквозное шифрование","The messaging service uses end-to-end encryption.","Сервис обмена сообщениями использует сквозное шифрование."],["algorithmic accountability","подотчётность алгоритмов","Algorithmic accountability requires transparent oversight of automated decisions.","Подотчётность алгоритмов требует прозрачного контроля за автоматизированными решениями."]]],["Academic discourse",[["subsequently","впоследствии","The team subsequently changed its approach after reviewing the feedback.","Впоследствии команда изменила подход после изучения отзывов."],["nevertheless","тем не менее","The deadline was tight; nevertheless, the researchers completed the analysis.","Срок был сжатым, тем не менее исследователи завершили анализ."],["notwithstanding","несмотря на","Notwithstanding the initial cost, the upgrade should reduce maintenance expenses.","Несмотря на первоначальную стоимость, модернизация должна сократить расходы на обслуживание."],["whereby","посредством чего","The contract sets out a procedure whereby either party can request a review.","В договоре описана процедура, посредством которой любая сторона может запросить пересмотр."],["inherent","присущий","Uncertainty is inherent in any forecast about future demand.","Неопределённость присуща любому прогнозу будущего спроса."],["predominantly","преимущественно","The audience was predominantly made up of local residents.","Аудитория преимущественно состояла из местных жителей."],["assumption","предположение","The report challenges the assumption that all users have reliable internet access.","Отчёт ставит под сомнение предположение, что у всех пользователей есть надёжный интернет."],["implication","следствие","One implication of the change is that smaller suppliers may need extra support.","Одно из последствий изменения — небольшим поставщикам может понадобиться дополнительная поддержка."],["ambiguity","неоднозначность","The wording creates ambiguity about who must approve the request.","Формулировка создаёт неоднозначность относительно того, кто должен одобрить запрос."],["infer","делать вывод","We can infer from the results that the second method is more effective.","Из результатов можно сделать вывод, что второй метод эффективнее."],["analytical framework","аналитическая структура","The authors apply an analytical framework to the case.","Авторы применяют аналитическую структуру к этому случаю."],["conceptual ambiguity","концептуальная неоднозначность","The paper suffers from conceptual ambiguity.","Статья страдает от концептуальной неоднозначности."],["explanatory power","объяснительная сила","The theory has limited explanatory power.","Эта теория обладает ограниченной объяснительной силой."],["methodological limitation","методологическое ограничение","The authors acknowledge a methodological limitation.","Авторы признают методологическое ограничение."],["body of evidence","совокупность доказательств","A growing body of evidence supports the approach.","Растущая совокупность доказательств подтверждает этот подход."]]],["Conflict & negotiation",[["compromise","компромисс","Both sides accepted a compromise to avoid a lengthy court case.","Обе стороны приняли компромисс, чтобы избежать долгого судебного разбирательства."],["mediate","посредничать","An independent expert was asked to mediate between the two departments.","Независимого эксперта попросили посредничать между двумя отделами."],["confront","противостоять","The union decided to confront management about the unsafe conditions.","Профсоюз решил выступить против руководства из-за небезопасных условий."],["resolution","урегулирование","The agreement offers a peaceful resolution to the dispute.","Соглашение предлагает мирное урегулирование спора."],["concede","уступать","The minister refused to concede that the policy had failed.","Министр отказался признать, что политика провалилась."],["assertive","уверенный и прямой","An assertive response can be firm without being aggressive.","Уверенный и прямой ответ может быть твёрдым, не становясь агрессивным."],["dispute","спор","The dispute began over the interpretation of one clause in the contract.","Спор начался из-за толкования одного пункта договора."],["reconcile","примирять","The two communities worked together to reconcile their differences.","Две общины работали вместе, чтобы примирить свои разногласия."],["mutual","взаимный","The agreement requires mutual respect and regular communication.","Соглашение требует взаимного уважения и регулярного общения."],["grievance","жалоба","The employee submitted a formal grievance about unfair treatment.","Сотрудник подал официальную жалобу на несправедливое обращение."],["negotiating mandate","переговорный мандат","The delegation received a clear negotiating mandate.","Делегация получила чёткий переговорный мандат."],["good-faith negotiation","добросовестные переговоры","Both parties committed to good-faith negotiation.","Обе стороны обязались вести добросовестные переговоры."],["break the deadlock","выйти из тупика","A neutral mediator helped break the deadlock.","Нейтральный посредник помог выйти из тупика."],["terms of settlement","условия урегулирования","The lawyers discussed the terms of settlement.","Юристы обсудили условия урегулирования."],["concede a point","признать аргумент","She conceded a point but challenged the conclusion.","Она признала один аргумент, но оспорила вывод."]]],["Project delivery",[["milestone","ключевой этап","The pilot reached its first milestone.","Пилотный проект достиг первого ключевого этапа."],["deliverable","сдаваемый результат","The contract lists every deliverable and the date when the client must receive it.","В договоре перечислен каждый результат работы и дата его передачи заказчику."],["procurement","закупки","The procurement team compared three suppliers before placing the order.","Отдел закупок сравнил трёх поставщиков."],["outsource","передавать на аутсорсинг","They outsource routine technical support to a specialist provider.","Они передают техническую поддержку на аутсорсинг."],["capacity","пропускная способность","The clinic increased its capacity by adding two consultation rooms and extra staff.","Поликлиника увеличила пропускную способность, открыв два кабинета и расширив штат."],["backlog","накопившиеся задачи","The team cleared its backlog after introducing a simpler review process.","Команда разобрала накопившиеся задачи после внедрения более простой процедуры проверки."],["workflow","рабочий процесс","A clear workflow prevents duplicated work.","Понятный рабочий процесс предотвращает дублирование работы."],["contingency","резервный план","We prepared a contingency plan in case the main supplier could not deliver.","Мы подготовили запасной план на случай, если основной поставщик не сможет выполнить заказ."],["implementation","внедрение","Implementation will take three months because every department needs staff training.","Внедрение займёт три месяца, поскольку сотрудникам каждого отдела потребуется обучение."],["rollout","поэтапный запуск","The rollout begins next spring, starting with the largest regional offices.","Поэтапный запуск начнётся следующей весной с крупнейших региональных отделений."],["delivery bottleneck","узкое место при выполнении","A shortage of staff created a delivery bottleneck.","Нехватка персонала создала узкое место при выполнении проекта."],["dependency mapping","картирование зависимостей","Dependency mapping exposed a critical risk.","Картирование зависимостей выявило критический риск."],["change request","запрос на изменение","Every change request must be formally approved.","Каждый запрос на изменение должен быть официально одобрен."],["benefits realisation","получение запланированных выгод","Benefits realisation will be reviewed after launch.","Получение запланированных выгод оценят после запуска."],["post-implementation review","анализ после внедрения","The post-implementation review identified several lessons.","Анализ после внедрения выявил несколько уроков."]]],["Personal finance",[["mortgage","ипотека","They chose a fixed-rate mortgage to keep their monthly payments predictable.","Они выбрали ипотеку с фиксированной ставкой, чтобы размер ежемесячных платежей оставался предсказуемым."],["instalment","платёж по графику","The next instalment is due on Friday.","Следующий платёж по графику нужно внести в пятницу."],["overdraft","овердрафт","The account slipped into overdraft after several unexpected bills arrived.","На счёте возник овердрафт после поступления нескольких неожиданных счетов."],["affordability","посильность расходов","The adviser checked the loan's affordability.","Консультант проверил, посилен ли заём."],["warranty","гарантия","The device has a two-year warranty.","На устройство действует двухлетняя гарантия."],["chargeback","возврат платежа через банк","She requested a chargeback for the missing order.","Она запросила возврат платежа за недоставленный заказ."],["complaint","жалоба","The company investigated the complaint and sent the customer a written response.","Компания рассмотрела жалобу и направила клиенту письменный ответ."],["invoice","счёт на оплату","The invoice contains the wrong address.","В счёте указан неверный адрес."],["arrears","задолженность","The tenant repaid the rent arrears.","Арендатор погасил задолженность по аренде."],["deposit","залог","The hotel returned our deposit after checking the room at checkout.","Отель вернул наш залог после проверки номера при выезде."],["asset allocation","распределение активов","Asset allocation should reflect an investor's time horizon.","Распределение активов должно учитывать инвестиционный горизонт."],["inflation-adjusted return","доходность с поправкой на инфляцию","The report compares inflation-adjusted returns across several long-term investment options.","В отчёте сравнивается реальная доходность нескольких долгосрочных вариантов инвестирования."],["creditworthiness assessment","оценка кредитоспособности","The lender completed a creditworthiness assessment.","Кредитор провёл оценку кредитоспособности."],["repayment capacity","способность погашать долг","The bank assessed the borrower's repayment capacity.","Банк оценил способность заёмщика погашать долг."],["financial exposure","финансовая подверженность риску","The company reduced its financial exposure by diversifying suppliers.","Компания снизила финансовые риски, диверсифицировав поставщиков."]]],["Urban services",[["infrastructure","инфраструктура","The city is improving its transport infrastructure.","Город улучшает транспортную инфраструктуру."],["accessibility","доступность","The redesign improved building accessibility for visitors with limited mobility.","После реконструкции здание стало доступнее для посетителей с ограниченной подвижностью."],["congestion","перегруженность; пробки","Congestion peaks during the morning commute.","Пробки достигают пика во время утренних поездок."],["tenancy","арендные отношения","The tenancy agreement explains who is responsible for repairs and maintenance.","В договоре аренды указано, кто отвечает за ремонт и техническое обслуживание."],["utility","коммунальная услуга","Each utility is listed on the bill.","Каждая коммунальная услуга указана в счёте."],["permit","разрешение","Residents need a parking permit to leave their cars in this restricted zone.","Жителям нужно разрешение на парковку, чтобы оставлять машины в этой зоне с ограничениями."],["maintenance","обслуживание","Regular maintenance prevents costly equipment breakdowns during busy periods.","Регулярное обслуживание предотвращает поломки."],["subsidy","субсидия","The subsidy helps families pay for childcare.","Субсидия помогает семьям оплачивать уход за детьми."],["municipal","муниципальный","The municipal library extended its hours.","Муниципальная библиотека продлила часы работы."],["pedestrian","пешеход","The crossing is safer for pedestrians.","Переход стал безопаснее для пешеходов."],["service continuity","непрерывность обслуживания","The plan is designed to ensure service continuity.","План разработан для обеспечения непрерывности обслуживания."],["demand forecasting","прогнозирование спроса","Demand forecasting helps retailers prevent shortages during seasonal peaks.","Прогнозирование спроса помогает магазинам предотвращать дефицит в периоды сезонного роста продаж."],["capacity forecasting","прогнозирование требуемых мощностей","Capacity forecasting must account for seasonal peaks.","При прогнозировании мощностей необходимо учитывать сезонные пики."],["procurement process","процесс закупок","The procurement process was reviewed for transparency.","Процесс закупок проверили на прозрачность."],["operational efficiency","операционная эффективность","The new workflow improved operational efficiency across all departments.","Автоматизация повысила операционную эффективность."]]],["Health & lifestyle",[["diagnosis","диагноз","The doctor explained the diagnosis and discussed the available treatment options.","Врач объяснил диагноз и обсудил доступные варианты лечения."],["treatment","лечение","The treatment reduced her symptoms, although recovery still required regular check-ups.","Лечение уменьшило её симптомы, хотя для восстановления всё ещё требовались регулярные осмотры."],["prescription","рецепт","A prescription is required for this medicine.","Для этого лекарства нужен рецепт."],["side effect","побочный эффект","Drowsiness is a possible side effect.","Сонливость — возможный побочный эффект."],["recovery","восстановление","Rest supported his recovery after the operation.","Отдых помог ему восстановиться."],["nutrition","питание","Good nutrition supports concentration throughout the working day.","Полноценное питание помогает концентрации."],["sedentary","малоподвижный","A sedentary routine can affect health.","Малоподвижный образ жизни может влиять на здоровье."],["preventive","профилактический","The clinic offers preventive checks to identify health risks at an early stage.","Клиника предлагает профилактические обследования, чтобы выявлять риски для здоровья на ранней стадии."],["chronic","хронический","The programme supports people with chronic conditions.","Программа помогает людям с хроническими заболеваниями."],["dosage","дозировка","Follow the dosage instructions carefully and ask a pharmacist if anything is unclear.","Тщательно соблюдайте инструкции по дозировке и обратитесь к фармацевту, если что-то непонятно."],["preventive intervention","профилактическое вмешательство","Early preventive intervention can reduce complications.","Раннее профилактическое вмешательство может снизить риск осложнений."],["diagnostic accuracy","точность диагностики","The study evaluated diagnostic accuracy across hospitals with different levels of equipment.","В исследовании оценивали точность диагностики в больницах с разным уровнем оснащения."],["adherence to treatment","соблюдение лечения","Adherence to treatment can affect recovery.","Соблюдение назначенного лечения может влиять на восстановление."],["patient-centred care","медицинская помощь, ориентированная на пациента","Patient-centred care takes individual needs into account.","Медицинская помощь, ориентированная на пациента, учитывает индивидуальные потребности."],["risk-benefit balance","соотношение риска и пользы","The clinician discussed the risk-benefit balance with the patient.","Врач обсудил с пациентом соотношение риска и пользы."]]],["Communication & solutions",[["clarify","прояснять","Could you clarify the approval process?","Не могли бы вы прояснить порядок согласования?"],["acknowledge","признавать","The manager acknowledged the mistake and explained how the team would prevent a repeat.","Руководитель признал ошибку и объяснил, как команда предотвратит её повторение."],["escalate","передавать на следующий уровень","We will escalate the issue if it persists.","Если проблема сохранится, мы передадим её выше."],["resolve","решать; урегулировать","The team resolved the payment issue.","Команда решила проблему с оплатой."],["concise","краткий и ясный","Keep the summary concise but include the main risks.","Сделайте резюме кратким и ясным."],["constructive","конструктивный","She offered constructive feedback after reviewing the draft.","Она дала конструктивную обратную связь."],["misunderstanding","недопонимание","A message cleared up the misunderstanding.","Сообщение помогло устранить недопонимание."],["reassure","успокаивать; заверять","The technician reassured the customers by explaining each step of the repair.","Специалист успокоил клиентов, подробно объяснив каждый этап ремонта."],["specify","точно указывать","The instructions specify the charging time.","В инструкции точно указано время зарядки."],["follow-up","последующее действие","We arranged a follow-up call to check whether the problem had been resolved.","Мы договорились о повторном звонке, чтобы проверить, удалось ли решить проблему."],["evidence-based recommendation","рекомендация, основанная на доказательствах","The panel issued an evidence-based recommendation.","Группа экспертов выпустила рекомендацию, основанную на доказательствах."],["actionable insight","практически применимый вывод","The survey produced several actionable insights.","Опрос дал несколько практически применимых выводов."],["root-cause analysis","анализ первопричин","The team conducted a root-cause analysis after the failure.","После сбоя команда провела анализ первопричин."],["trade-off","компромисс между преимуществами и издержками","Every design choice involves a trade-off.","Каждое проектное решение предполагает компромисс."],["unintended consequence","непредвиденное последствие","The policy had an unintended consequence.","У политики оказалось непредвиденное последствие."]]],["Managing change and delivery",[["roadmap","дорожная карта","The roadmap sets out the main stages of the reform.","В дорожной карте обозначены основные этапы реформы."],["restructure","перестраивать","The company plans to restructure its regional offices.","Компания планирует перестроить региональные офисы."],["phase out","постепенно выводить из эксплуатации","The old system will be phased out by December.","Старая система будет постепенно выведена из эксплуатации к декабрю."],["scale up","расширять масштаб","The pilot worked well, so the team decided to scale it up.","Пилотный проект прошёл успешно, поэтому команда решила расширить его."],["roll back","откатывать изменения","The update caused errors, so we had to roll it back.","Обновление вызвало ошибки, поэтому нам пришлось откатить изменения."],["workaround","обходное решение","A temporary workaround allowed staff to continue working.","Временное обходное решение позволило сотрудникам продолжить работу."],["bottleneck","узкое место","A shortage of trained staff became the main bottleneck.","Нехватка обученных сотрудников стала главным узким местом."],["capacity planning","планирование мощностей","Capacity planning helps the service prepare for busy periods.","Планирование мощностей помогает службе готовиться к периодам высокой нагрузки."],["business continuity","непрерывность деятельности","The plan protects business continuity during an outage.","План обеспечивает непрерывность деятельности во время сбоя."],["risk exposure","подверженность риску","The review identified the firm's greatest risk exposure.","Проверка выявила наибольшую подверженность компании рискам."],["institutional reform","институциональная реформа","Institutional reform requires sustained political support.","Институциональная реформа требует постоянной политической поддержки."],["implementation strategy","стратегия реализации","The implementation strategy includes staff training.","Стратегия реализации включает обучение сотрудников."],["policy coherence","согласованность политики","Policy coherence is essential across government departments.","Согласованность политики важна для всех государственных ведомств."],["change fatigue","усталость от изменений","Repeated reorganisations can cause change fatigue.","Постоянные реорганизации могут вызывать усталость от изменений."],["measurable outcome","измеримый результат","The programme needs a measurable outcome.","Для программы нужен измеримый результат."]]],["Consumer finance and contracts",[["collateral","залоговое обеспечение","The lender asked for collateral before approving the loan.","Перед одобрением займа кредитор запросил залоговое обеспечение."],["principal","основная сумма долга","Most of the early payment went towards the principal.","Большая часть раннего платежа пошла на погашение основной суммы долга."],["repayment schedule","график погашения","The repayment schedule shows the amount due each month.","В графике погашения указана сумма каждого ежемесячного платежа."],["late fee","штраф за просрочку","A late fee applies if the payment arrives after the due date.","За платёж после установленной даты взимается штраф за просрочку."],["credit score","кредитный рейтинг","A missed payment may affect your credit score.","Пропущенный платёж может повлиять на кредитный рейтинг."],["variable rate","плавающая ставка","A variable rate can change during the loan term.","Плавающая ставка может меняться в течение срока займа."],["default","неисполнение обязательств","The contract explains what happens in the event of default.","В договоре объясняется, что происходит при неисполнении обязательств."],["penalty clause","условие о штрафе","The penalty clause applies when the supplier misses the agreed date.","Условие о штрафе применяется, если поставщик нарушает согласованный срок."],["cooling-off period","период для отказа от договора","Customers have a cooling-off period for this type of purchase.","Для такого вида покупки у клиентов есть период, в течение которого можно отказаться от договора."],["overcharge","взимать завышенную плату","The customer complained that the shop had overcharged her.","Покупательница пожаловалась, что магазин взял с неё лишние деньги."],["cooling-off clause","условие о периоде охлаждения","The agreement contains a cooling-off clause.","Соглашение содержит условие о периоде охлаждения."],["consumer redress","средства правовой защиты потребителей","The regulator improved access to consumer redress.","Регулятор улучшил доступ потребителей к средствам правовой защиты."],["disclosure requirement","требование раскрытия информации","The provider failed to meet the disclosure requirement.","Поставщик не выполнил требование раскрытия информации."],["contractual penalty","договорная неустойка","The contract specifies a contractual penalty for late delivery.","Договор предусматривает неустойку за просрочку поставки."],["unfair trading practice","недобросовестная торговая практика","The regulator investigated an unfair trading practice.","Регулятор расследовал недобросовестную торговую практику."]]],["Digital services and data practice",[["data breach","утечка данных","The company notified users about the data breach.","Компания уведомила пользователей об утечке данных."],["user interface","пользовательский интерфейс","The redesigned user interface is easier to navigate.","Обновлённым пользовательским интерфейсом проще пользоваться."],["automation","автоматизация","Automation reduced the time needed to process applications.","Автоматизация сократила время обработки заявлений."],["integration","интеграция","The integration allows the two systems to exchange records.","Интеграция позволяет двум системам обмениваться записями."],["migration","перенос данных","The migration was completed without losing customer records.","Перенос данных завершили без потери записей о клиентах."],["backup","резервная копия","The latest backup is stored on a separate server.","Последняя резервная копия хранится на отдельном сервере."],["data retention","хранение данных","The policy sets a clear period for data retention.","Политика устанавливает чёткий срок хранения данных."],["source code","исходный код","The developers reviewed the source code before release.","Разработчики проверили исходный код перед выпуском."],["user testing","тестирование пользователями","User testing revealed several confusing steps.","Тестирование пользователями выявило несколько непонятных шагов."],["bug fix","исправление ошибки","The latest release includes a bug fix for the login page.","Последний выпуск содержит исправление ошибки на странице входа."],["privacy-preserving design","проектирование с защитой конфиденциальности","Privacy-preserving design should be considered from the outset.","Проектирование с защитой конфиденциальности следует учитывать с самого начала."],["threat modelling","моделирование угроз","Threat modelling helps teams identify attack scenarios.","Моделирование угроз помогает командам выявлять сценарии атак."],["data governance","управление данными","Clear data governance defines roles and responsibilities.","Чёткое управление данными определяет роли и обязанности."],["security posture","уровень защищённости","The audit assessed the organisation's security posture.","Аудит оценил уровень защищённости организации."],["incident response plan","план реагирования на инциденты","Every organisation should maintain an incident response plan.","Каждая организация должна поддерживать план реагирования на инциденты."]]],["Healthcare and patient services",[["screening","скрининг; обследование","The clinic offers screening to identify risks early.","Клиника предлагает обследование для раннего выявления рисков."],["outpatient","амбулаторный пациент","Outpatients can collect their results online.","Амбулаторные пациенты могут получить результаты онлайн."],["inpatient","стационарный пациент","The hospital has expanded its inpatient services.","Больница расширила услуги для стационарных пациентов."],["referral","направление к специалисту","The family doctor issued a referral to a specialist.","Семейный врач выдал направление к специалисту."],["vaccination","вакцинация","The vaccination programme is available to eligible groups.","Программа вакцинации доступна соответствующим группам."],["rehabilitation","реабилитация","Rehabilitation helped him regain his mobility.","Реабилитация помогла ему восстановить подвижность."],["healthcare provider","медицинская организация","Choose a healthcare provider with clear contact details.","Выбирайте медицинскую организацию с понятными контактными данными."],["clinical trial","клиническое исследование","The clinical trial is testing a new treatment approach.","В клиническом исследовании проверяют новый подход к лечению."],["symptom onset","начало появления симптомов","The form asks about the date of symptom onset.","В анкете спрашивают дату появления первых симптомов."],["patient outcome","результат лечения для пациента","The study measured patient outcomes after six months.","В исследовании оценивали результаты лечения через шесть месяцев."],["substantiate a claim","подкрепить утверждение доказательствами","The author failed to substantiate the central claim.","Автору не удалось подкрепить основное утверждение доказательствами."],["draw an inference","сделать вывод","Readers should not draw an inference from one example.","Читателям не следует делать вывод на основании одного примера."],["corroborating evidence","подтверждающие доказательства","The report includes corroborating evidence for its main conclusion.","В отчёте приведены подтверждающие доказательства основного вывода."],["line of reasoning","ход рассуждений","The speaker's line of reasoning was easy to follow.","За ходом рассуждений выступающего было легко следить."],["analytical rigour","строгость анализа","The paper is notable for its analytical rigour.","Статья отличается строгостью анализа."]]],["Negotiation and precise communication",[["counteroffer","встречное предложение","The supplier rejected our counteroffer but invited us to discuss the price again.","Поставщик отклонил наше встречное предложение, но пригласил нас повторно обсудить цену."],["bargaining","торг; переговоры об условиях","Collective bargaining led to a revised agreement.","Коллективные переговоры привели к пересмотру соглашения."],["miscommunication","сбой в коммуникации","A miscommunication caused the booking to be cancelled.","Из-за сбоя в коммуникации бронирование отменили."],["wording","формулировка","The wording of the clause leaves room for interpretation.","Формулировка этого пункта допускает разные толкования."],["mutually beneficial","взаимовыгодный","Both sides reached a mutually beneficial arrangement.","Обе стороны пришли к взаимовыгодной договорённости."],["set out","излагать; обозначать","The report sets out three possible solutions.","В отчёте изложены три возможных решения."],["point out","указывать; обращать внимание","She pointed out a mistake in the final calculation.","Она указала на ошибку в итоговом расчёте."],["back up","подкреплять доказательствами","You should back up the claim with reliable evidence.","Следует подкрепить утверждение надёжными доказательствами."],["take into account","принимать во внимание","The estimate takes seasonal demand into account.","При оценке учитывается сезонный спрос."],["in principle","в принципе","We agree in principle, but the details need discussion.","В принципе мы согласны, но детали ещё нужно обсудить."],["regulatory framework","нормативно-правовая база","The regulatory framework was updated to reflect new standards.","Нормативно-правовую базу обновили с учётом новых стандартов."],["compliance monitoring","контроль соблюдения требований","Compliance monitoring takes place throughout the year.","Контроль соблюдения требований проводится в течение всего года."],["policy intervention","вмешательство посредством мер политики","The policy intervention was evaluated after two years.","Эффективность мер политики оценили через два года."],["institutional capacity","институциональный потенциал","The reform depends on sufficient institutional capacity.","Реформа зависит от достаточного институционального потенциала."],["unintended incentive","непреднамеренный стимул","The tax rule created an unintended incentive to delay investment.","Налоговое правило создало непреднамеренный стимул откладывать инвестиции."]]],["Analysis and governance",[["amend","вносить поправки","The council voted to amend the housing policy after residents raised concerns.","Совет проголосовал за поправки к жилищной политике после замечаний жителей."],["anticipate","предвидеть","We anticipate a rise in demand before the holiday season.","Мы ожидаем роста спроса перед праздничным сезоном."],["authorize","уполномочивать","Only the department head can authorize payments above this limit.","Только руководитель отдела может разрешить платежи выше этого лимита."],["authorization","разрешение","Written authorization is required before the records can be shared.","Перед передачей записей требуется письменное разрешение."],["capability","возможность; способность","The new platform has the capability to process thousands of requests at once.","Новая платформа способна одновременно обрабатывать тысячи запросов."],["cease","прекращать","The factory agreed to cease production until the safety checks were complete.","Завод согласился прекратить производство до завершения проверок безопасности."],["cessation","прекращение","The cessation of funding forced the research team to suspend its work.","Прекращение финансирования вынудило исследовательскую группу приостановить работу."],["collaborate","сотрудничать","The two universities will collaborate on a project about clean energy.","Два университета будут сотрудничать в проекте по чистой энергетике."],["compile","составлять; компилировать","The editor will compile the survey results into a single report.","Редактор соберёт результаты опроса в один отчёт."],["compilation","сборник; компиляция","The handbook is a compilation of practical advice from experienced teachers.","Это руководство представляет собой сборник практических советов опытных преподавателей."],["compliant","соответствующий требованиям","The supplier confirmed that every component is compliant with safety standards.","Поставщик подтвердил, что каждый компонент соответствует стандартам безопасности."],["comprise","состоять из","The review panel comprises five specialists from different departments.","В состав экспертной комиссии входят пять специалистов из разных отделов."]]],["Policy and compliance",[["comprehensive","всесторонний","The hospital introduced a comprehensive plan to improve patient care.","Больница внедрила комплексный план улучшения ухода за пациентами."],["concurrent","одновременный","The system can handle concurrent requests without slowing down.","Система может обрабатывать одновременные запросы без замедления работы."],["concurrently","одновременно","Both applications can run concurrently on the same device.","Оба приложения могут одновременно работать на одном устройстве."],["confine","ограничивать","The investigation was confined to events that occurred during the previous month.","Расследование ограничили событиями, произошедшими в предыдущем месяце."],["confinement","ограничение; заключение","After weeks of confinement, the rescued animals were returned to a larger enclosure.","После нескольких недель содержания в ограниченном пространстве спасённых животных перевели в более просторный вольер."],["consensual","основанный на согласии","The agreement is valid only if both parties give consensual approval.","Соглашение действительно только при согласии обеих сторон."],["constitute","составлять; учреждать","These repeated delays constitute a serious breach of the contract.","Эти постоянные задержки представляют собой серьёзное нарушение договора."],["constitution","конституция; структура","The country's constitution guarantees equal access to public services.","Конституция страны гарантирует равный доступ к государственным услугам."],["constraint","ограничение","Limited storage space remains the main constraint on the project.","Ограниченное пространство для хранения остаётся главным препятствием для проекта."],["constrain","ограничивать","Strict deadlines can constrain the team's ability to test new ideas.","Жёсткие сроки могут ограничить возможности команды проверять новые идеи."],["consult","консультироваться","You should consult a qualified specialist before changing the procedure.","Перед изменением процедуры следует проконсультироваться с квалифицированным специалистом."],["contemplate","обдумывать","The board is contemplating a move to a smaller office.","Совет директоров рассматривает возможность переезда в офис поменьше."]]],["Research and evidence",[["contemplation","размышление","After careful contemplation, she decided to accept the offer.","После тщательного обдумывания она решила принять предложение."],["contend","утверждать; бороться","Several researchers contend that the current model overlooks important factors.","Некоторые исследователи утверждают, что действующая модель не учитывает важные факторы."],["contingent","зависящий от условий","The bonus is contingent on the project meeting its quality targets.","Выплата премии зависит от достижения проектом целевых показателей качества."],["contradict","противоречить","The latest figures contradict the assumptions made in the original forecast.","Последние цифры противоречат предположениям, заложенным в первоначальный прогноз."],["controversial","спорный","The proposal remains controversial because its long-term effects are unclear.","Предложение остаётся спорным, поскольку его долгосрочные последствия неясны."],["correlate","быть взаимосвязанным","Higher levels of physical activity often correlate with better sleep.","Более высокая физическая активность часто связана с улучшением сна."],["correlation","взаимосвязь","The study found a strong correlation between regular practice and improved results.","Исследование выявило тесную связь между регулярной практикой и улучшением результатов."],["criterion","критерий","Cost is not the only criterion used to select a supplier.","Стоимость — не единственный критерий выбора поставщика."],["cumulative","накопительный","The cumulative effect of small delays pushed the launch back by a month.","Совокупный эффект небольших задержек отложил запуск на месяц."],["cumulatively","в совокупности","The individual savings seem small, but they add up cumulatively over a year.","Отдельная экономия кажется небольшой, но за год она накапливается."],["deduce","делать вывод","From the access logs, the technician was able to deduce when the failure began.","По журналам доступа специалист смог определить, когда начался сбой."],["deduction","вывод; вычет","The deduction was based on several independent observations.","Этот вывод был основан на нескольких независимых наблюдениях."]]],["Systems and implementation",[["deficient","недостаточный","The initial proposal was deficient in detail and lacked a clear timetable.","В первоначальном предложении не хватало подробностей и чёткого графика."],["demonstrate","демонстрировать","The pilot study will demonstrate whether the new method is practical.","Пилотное исследование покажет, насколько практичен новый метод."],["deviation","отклонение","Any deviation from the approved process must be recorded and explained.","Любое отклонение от утверждённого процесса необходимо зафиксировать и объяснить."],["deviate","отклоняться","Do not deviate from the agreed procedure without informing the supervisor.","Не отступайте от согласованной процедуры, не предупредив руководителя."],["differentiate","различать","The course teaches students to differentiate reliable sources from misleading ones.","Курс учит студентов отличать надёжные источники от вводящих в заблуждение."],["differentiation","различение","Clear differentiation between the two services helps customers choose the right option.","Чёткое различие между двумя услугами помогает клиентам выбрать подходящий вариант."],["disclose","раскрывать","Applicants must disclose any conflict of interest before the review begins.","Перед началом проверки заявители обязаны раскрыть возможный конфликт интересов."],["discrete","отдельный; дискретный","The software stores each transaction as a discrete record.","Программа сохраняет каждую транзакцию как отдельную запись."],["disruption","сбой; нарушение","The storm caused a major disruption to public transport across the region.","Шторм серьёзно нарушил работу общественного транспорта во всём регионе."],["empirically","на основе опыта","The researchers empirically tested the theory using data from three hospitals.","Исследователи проверили теорию на практике, используя данные трёх больниц."],["encompass","охватывать","The new strategy will encompass training, recruitment, and staff development.","Новая стратегия охватит обучение, подбор персонала и развитие сотрудников."],["encompassing","всеобъемлющий","The report offers an encompassing view of the region's economic challenges.","В отчёте представлен всесторонний обзор экономических проблем региона."]]],["Risk and change",[["enhance","улучшать","Regular feedback can enhance the quality of customer support.","Регулярная обратная связь может повысить качество поддержки клиентов."],["enhancement","улучшение","The latest enhancement makes the search function faster and more accurate.","Последнее улучшение сделало поиск быстрее и точнее."],["entity","сущность; организация","Each legal entity must submit its own annual tax return.","Каждое юридическое лицо должно подать собственную годовую налоговую декларацию."],["equivalent","эквивалентный","One kilometre is equivalent to one thousand metres.","Один километр равен тысяче метров."],["equivalence","эквивалентность","The examiner checked the equivalence of the qualifications issued in both countries.","Экзаменатор проверил эквивалентность квалификаций, выданных в обеих странах."],["exceed","превышать","The final cost must not exceed the amount approved by the committee.","Итоговая стоимость не должна превышать сумму, утверждённую комиссией."],["excessive","чрезмерный","Excessive noise can make it difficult for residents to sleep.","Чрезмерный шум может мешать жителям спать."],["exclude","исключать","The analysis will exclude records that contain incomplete information.","Из анализа исключат записи с неполной информацией."],["exclusion","исключение","The exclusion of rural areas made the survey results less representative.","Исключение сельских районов снизило репрезентативность результатов опроса."],["explicit","явный","The contract contains explicit instructions about data retention.","В договоре содержатся чёткие инструкции по хранению данных."],["explicitly","недвусмысленно","The manager explicitly asked the team not to share the draft.","Руководитель прямо попросил команду не распространять черновик."],["facilitate","содействовать","A shared calendar can facilitate coordination between different teams.","Общий календарь может облегчить координацию между разными командами."]]],["Methods and evaluation",[["facilitation","содействие","The facilitator's role is to support discussion and facilitation of joint decisions.","Задача ведущего — поддерживать обсуждение и помогать принимать совместные решения."],["feasibility","осуществимость","The engineers are assessing the feasibility of building a bridge at this location.","Инженеры оценивают возможность строительства моста в этом месте."],["formulate","формулировать","The committee needs to formulate clear rules before the new service launches.","Комитету нужно сформулировать чёткие правила до запуска новой услуги."],["formulation","формулировка","The formulation of the proposal took several weeks of consultation.","На подготовку формулировки предложения ушло несколько недель консультаций."],["framework","структура; концепция","The agreement provides a framework for future cooperation between the organisations.","Соглашение задаёт основу для будущего сотрудничества организаций."],["hierarchy","иерархия","The company has a clear hierarchy, with responsibilities assigned at each level.","В компании действует чёткая иерархия, и на каждом уровне распределены обязанности."],["hierarchical","иерархический","The organisation replaced its hierarchical structure with cross-functional teams.","Организация заменила иерархическую структуру межфункциональными командами."],["hypothetical","гипотетический","The trainer used a hypothetical case to explain the emergency procedure.","Инструктор использовал условный пример, чтобы объяснить порядок действий при чрезвычайной ситуации."],["incentivise","стимулировать","The programme will incentivise households to reduce their energy use.","Программа будет стимулировать семьи сокращать потребление энергии."],["inherently","по своей сути","The task is not inherently difficult, but it requires careful planning.","Эта задача сама по себе несложная, но требует тщательного планирования."],["integrity","целостность; честность","The investigation found no evidence that the employee had compromised data integrity.","Расследование не выявило признаков того, что сотрудник нарушил целостность данных."],["integrate","интегрировать","The developers plan to integrate the payment service with the existing platform.","Разработчики планируют интегрировать платёжный сервис в существующую платформу."]]],["Rules and institutions",[["intervene","вмешиваться","A supervisor had to intervene when the discussion became hostile.","Руководителю пришлось вмешаться, когда обсуждение стало враждебным."],["legitimate","законный; обоснованный","The customer had a legitimate reason to request a refund.","У клиента была законная причина потребовать возврат денег."],["mandatory","обязательный","Safety training is mandatory for everyone who works on the site.","Инструктаж по безопасности обязателен для всех, кто работает на объекте."],["methodology","методология","The report describes the methodology used to collect and analyse the data.","В отчёте описана методика сбора и анализа данных."],["methodological","методологический","The review identified several methodological weaknesses in the original study.","Проверка выявила несколько методологических недостатков первоначального исследования."],["monitoring","мониторинг","Continuous monitoring helps the team detect unusual activity early.","Непрерывное наблюдение помогает команде заранее выявлять необычную активность."],["mutually","взаимно","The two parties reached a mutually acceptable solution after several meetings.","После нескольких встреч стороны достигли взаимоприемлемого решения."],["negligible","незначительный","The difference in cost was negligible compared with the long-term savings.","Разница в стоимости была незначительной по сравнению с долгосрочной экономией."],["obligation","обязательство","Employers have an obligation to provide a safe working environment.","Работодатели обязаны обеспечивать безопасные условия труда."],["obligatory","обязательный","Attendance at the annual safety briefing is obligatory for all staff.","Ежегодный инструктаж по безопасности обязателен для всех сотрудников."],["parameter","параметр","The team changed one parameter at a time to identify the source of the error.","Команда меняла по одному параметру, чтобы определить источник ошибки."],["precede","предшествовать","A short orientation session will precede the formal training programme.","Перед основной программой обучения пройдёт короткая вводная встреча."]]],["Planning and delivery",[["preliminary","предварительный","The preliminary results suggest that the treatment may be effective.","Предварительные результаты показывают, что лечение может быть эффективным."],["preliminarily","предварительно","The candidates were preliminarily approved, pending a final background check.","Кандидатов предварительно одобрили при условии окончательной проверки."],["presume","предполагать","We presume that all participants have read the safety instructions.","Мы предполагаем, что все участники прочитали инструкции по безопасности."],["presumption","предположение","The decision was based on the presumption that demand would remain stable.","Решение основывалось на предположении, что спрос останется стабильным."],["proportion","пропорция; доля","A large proportion of the budget is spent on staff training.","Значительная часть бюджета расходуется на обучение сотрудников."],["proportional","пропорциональный","The penalty should be proportional to the seriousness of the offence.","Наказание должно быть соразмерно тяжести нарушения."],["protocol","протокол","The laboratory follows a strict protocol when handling samples.","Лаборатория соблюдает строгий протокол при работе с образцами."],["provisionally","предварительно","The meeting is provisionally scheduled for Thursday afternoon.","Предварительно встречу назначили на четверг после обеда."],["rational","рациональный","There is no rational reason to reject the proposal without reviewing the evidence.","Нет разумных причин отклонять предложение, не изучив доказательства."],["refine","совершенствовать","The team will refine the design after collecting feedback from users.","Команда доработает дизайн после сбора отзывов пользователей."],["refinement","усовершенствование","A final refinement of the wording made the instructions easier to follow.","Последняя доработка формулировок сделала инструкции понятнее."],["regulate","регулировать","National agencies regulate the safety of medicines and medical devices.","Национальные ведомства регулируют безопасность лекарств и медицинских изделий."]]],["Communication and reasoning",[["regulatory","регуляторный","The company must meet all regulatory requirements before entering the market.","Перед выходом на рынок компания должна выполнить все нормативные требования."],["reinforce","укреплять","The latest figures reinforce the need for better financial planning.","Последние данные подтверждают необходимость более тщательного финансового планирования."],["relevant","уместный; относящийся к делу","Please include only information that is relevant to the application.","Пожалуйста, включайте только информацию, относящуюся к заявке."],["relevance","актуальность","The reviewer questioned the relevance of the data to the research question.","Рецензент усомнился в актуальности данных для исследовательского вопроса."],["reluctant","неохотный","She was reluctant to approve the plan without a clear budget.","Она не хотела утверждать план без чёткого бюджета."],["reluctance","нежелание","His reluctance to delegate tasks slowed down the whole team.","Его нежелание делегировать задачи замедлило работу всей команды."],["remainder","остаток","The remainder of the grant will be used to purchase laboratory equipment.","Оставшуюся часть гранта используют для покупки лабораторного оборудования."],["residual","остаточный","The cleaning process removed most of the chemical, leaving only a residual trace.","После очистки почти всё химическое вещество исчезло, остался лишь небольшой остаток."],["retain","сохранять","The company introduced flexible hours to retain experienced employees.","Компания ввела гибкий график, чтобы удержать опытных сотрудников."],["retention","удержание; сохранение","The new mentoring scheme improved staff retention during the first year.","Новая программа наставничества повысила удержание сотрудников в течение первого года."],["rigorous","строгий; тщательный","The journal requires rigorous evidence before accepting a research paper.","Журнал требует убедительных доказательств, прежде чем принять научную статью."],["rigour","строгость; тщательность","The study was praised for the rigour of its methods and analysis.","Исследование высоко оценили за строгость методов и анализа."]]],["Advanced academic vocabulary",[["scenario","сценарий","In the worst-case scenario, the project will be delayed by six months.","В худшем случае проект задержится на шесть месяцев."],["scrutinise","тщательно проверять","The auditors will scrutinise every invoice before approving the accounts.","Аудиторы тщательно проверят каждый счёт перед утверждением отчётности."],["simulate","моделировать","Engineers use the model to simulate how the building responds to strong winds.","Инженеры используют модель, чтобы смоделировать реакцию здания на сильный ветер."],["simulation","моделирование","The emergency simulation helped staff practise their response to a fire.","Учебная симуляция помогла сотрудникам отработать действия при пожаре."],["specification","спецификация","The equipment must meet every requirement in the technical specification.","Оборудование должно соответствовать всем требованиям технической спецификации."],["subsequent","последующий","The subsequent investigation revealed that the warning had been ignored.","Последующее расследование показало, что предупреждение проигнорировали."],["sufficient","достаточный","We have sufficient evidence to begin a formal review.","У нас достаточно доказательств, чтобы начать официальную проверку."],["sufficiency","достаточность","The committee questioned the sufficiency of the funds allocated to maintenance.","Комитет усомнился в достаточности средств, выделенных на обслуживание."],["sustain","поддерживать; сохранять","The organisation needs stable funding to sustain its community programmes.","Организации необходимо стабильное финансирование, чтобы поддерживать общественные программы."],["sustainability","устойчивость","The company published a report outlining its environmental sustainability goals.","Компания опубликовала отчёт о целях в области экологической устойчивости."],["transmit","передавать","The device can transmit encrypted data over a secure connection.","Устройство может передавать зашифрованные данные по защищённому соединению."],["transmission","передача","The transmission of confidential files is restricted to authorised staff.","Передача конфиденциальных файлов разрешена только уполномоченным сотрудникам."]]]],readings=[
 {
  "title": "Evidence, uncertainty and public trust",
  "text": "Public debate often treats scientific conclusions as either certain or unreliable, leaving little room for degrees of confidence. Research, however, rarely progresses in such absolute terms. A well-designed study may provide compelling evidence for a narrow claim while remaining unable to answer broader questions. Its sample may be limited, its conditions unusual, or its results yet to be independently replicated. These constraints do not invalidate the work; they define the boundaries within which it can be interpreted. When institutions communicate those boundaries clearly, audiences can understand why recommendations evolve. Concealing uncertainty may appear persuasive in the short term, but it can damage credibility when new findings emerge. Responsible communication therefore distinguishes established evidence from plausible explanations and open questions. It also acknowledges disagreement when experts reasonably interpret the same data differently. The aim is not to weaken a message, but to make public trust more resilient by showing how conclusions are reached and revised.",
  "qs": [
   [
    "What does a study’s limitation primarily define?",
    [
     "The boundaries of its interpretation",
     "That the research is worthless",
     "The certainty of every related claim"
    ],
    "The boundaries of its interpretation",
    "The passage says limitations define the scope."
   ],
   [
    "Why may recommendations evolve?",
    [
     "New evidence or refined interpretation may emerge",
     "Researchers always conceal data",
     "Public opinion is the only factor"
    ],
    "New evidence or refined interpretation may emerge",
    "Research can develop as evidence changes."
   ],
   [
    "What can concealment of uncertainty damage?",
    [
     "Credibility",
     "Sample size",
     "Replication"
    ],
    "Credibility",
    "The passage explicitly links hidden uncertainty to trust."
   ],
   [
    "Experts may disagree because…",
    [
     "they interpret data differently in reasonable ways",
     "one side has no evidence",
     "science has no methods"
    ],
    "they interpret data differently in reasonable ways",
    "This nuance is stated in the text."
   ],
   [
    "The author’s central aim is to…",
    [
     "make communication transparent and trustworthy",
     "remove all uncertainty",
     "avoid changing recommendations"
    ],
    "make communication transparent and trustworthy",
    "The final lines define responsible communication."
   ]
  ]
 },
 {
  "title": "Designing a circular business model",
  "text": "A circular business model seeks to preserve the value of products and materials rather than treating them as disposable after a single use. Companies can pursue this goal through repair services, component reuse, refurbishment and carefully organised recycling. Yet the transition is not merely a technical challenge. If replacement is cheaper than repair, customers may continue choosing the less sustainable option. Products may also be designed in ways that make disassembly difficult, while supply chains lack reliable information about material composition. Some firms have begun offering take-back schemes and leasing arrangements, which give them an incentive to maintain products for longer. Such models can reduce waste, although their success depends on convenience, transparent costs and customer participation. Circularity is therefore best understood as a coordinated system involving product design, commercial incentives and everyday behaviour. A recycling facility alone cannot compensate for a business model built around rapid turnover.",
  "qs": [
   [
    "What is the central aim of a circular model?",
    [
     "Preserve product and material value",
     "Increase single-use consumption",
     "Focus exclusively on recycling"
    ],
    "Preserve product and material value",
    "Opening sentence defines it."
   ],
   [
    "Why may customers choose replacement?",
    [
     "Repair may cost more",
     "Disassembly is always easy",
     "Leasing is compulsory"
    ],
    "Repair may cost more",
    "The text discusses price incentives."
   ],
   [
    "Take-back schemes can encourage firms to…",
    [
     "maintain products longer",
     "avoid material information",
     "increase rapid turnover"
    ],
    "maintain products longer",
    "Ownership/lease incentives encourage upkeep."
   ],
   [
    "What does the passage say a recycling facility cannot do?",
    [
     "Offset a disposable business model on its own",
     "Process any material",
     "Influence customer behaviour"
    ],
    "Offset a disposable business model on its own",
    "Final sentence expresses this limitation."
   ],
   [
    "Circularity requires…",
    [
     "coordinated design, incentives and behaviour",
     "technology alone",
     "customers to stop using products"
    ],
    "coordinated design, incentives and behaviour",
    "The text lists system components."
   ]
  ]
 },
 {
  "title": "How urban policy should be evaluated",
  "text": "Urban policies are frequently judged by whether they achieve an immediate, visible result. This approach can overlook indirect effects and the distribution of costs. A transport measure, for instance, may reduce congestion in one district while shifting traffic into neighbouring streets. A housing initiative might increase the overall supply but leave lower-income residents unable to access it. Policymakers can reduce these blind spots by defining measurable objectives before implementation and collecting data from groups likely to be affected. Pilot programmes are particularly useful because they allow adjustments without committing a city to a permanent design. Nevertheless, evidence should not be reduced to a single numerical indicator. Residents’ experiences, accessibility and long-term maintenance also matter. An effective evaluation compares intended benefits with unintended consequences and explains whose interests are served. This does not guarantee consensus, but it makes disagreement more informed and decisions more accountable.",
  "qs": [
   [
    "What can an immediate-result evaluation overlook?",
    [
     "Indirect effects and unequal costs",
     "Only the budget",
     "The policy’s visible outcome"
    ],
    "Indirect effects and unequal costs",
    "First paragraph explains blind spots."
   ],
   [
    "A transport policy may…",
    [
     "shift traffic to nearby streets",
     "eliminate every journey",
     "reduce housing supply"
    ],
    "shift traffic to nearby streets",
    "The example says traffic may shift."
   ],
   [
    "Why are pilot programmes useful?",
    [
     "They allow revisions before permanent adoption",
     "They remove the need for data",
     "They guarantee consensus"
    ],
    "They allow revisions before permanent adoption",
    "Pilot allows adjustments."
   ],
   [
    "What should not be reduced to one metric?",
    [
     "Policy evaluation",
     "Traffic counts only",
     "The implementation date"
    ],
    "Policy evaluation",
    "The passage says evidence should not be a single indicator."
   ],
   [
    "Accountable evaluation explains…",
    [
     "whose interests are served",
     "only the immediate result",
     "why data is unnecessary"
    ],
    "whose interests are served",
    "The final sentences emphasize distribution and accountability."
   ]
  ]
 },
 {
  "title": "The psychology of persuasive information",
  "text": "People rarely assess information in a completely detached manner. Prior beliefs, emotional reactions and social identity can influence which claims they notice and how they interpret evidence. This does not mean that individuals are incapable of reasoning; rather, judgement is shaped by cognitive shortcuts that are useful in everyday life but can become unreliable in complex situations. Repetition may make a statement feel familiar, and familiarity can be mistaken for accuracy. A confident speaker may also appear credible even when the argument is weak. One practical response is to slow down the evaluation process: identify the original source, distinguish evidence from interpretation and consider what would change one’s mind. Institutions can help by presenting uncertainty and competing explanations transparently. Media literacy is therefore not simply a matter of memorising rules. It involves habits of reflection that make people less vulnerable to manipulation while preserving their ability to reach independent conclusions.",
  "qs": [
   [
    "What can shape how claims are interpreted?",
    [
     "Prior beliefs and social identity",
     "Evidence alone in every case",
     "Only the speaker’s age"
    ],
    "Prior beliefs and social identity",
    "These influences are listed in the text."
   ],
   [
    "Familiarity may be mistaken for…",
    [
     "accuracy",
     "complexity",
     "uncertainty"
    ],
    "accuracy",
    "The passage explains this shortcut."
   ],
   [
    "What practical response is suggested?",
    [
     "Check sources and separate evidence from interpretation",
     "Trust confident speakers",
     "Avoid changing one’s mind"
    ],
    "Check sources and separate evidence from interpretation",
    "These are explicit steps."
   ],
   [
    "Media literacy involves…",
    [
     "reflective habits",
     "memorising a single checklist only",
     "rejecting all persuasive claims"
    ],
    "reflective habits",
    "The conclusion says it is habits of reflection."
   ],
   [
    "The author’s view of reasoning is…",
    [
     "nuanced: people can reason but shortcuts affect judgement",
     "people cannot reason",
     "reasoning is always detached"
    ],
    "nuanced: people can reason but shortcuts affect judgement",
    "The text rejects the absolute claim."
   ]
  ]
 },
 {
  "title": "Negotiation and the value of procedural fairness",
  "text": "Negotiations are often described as contests in which each side attempts to secure the largest possible share. In practice, the process can influence whether an agreement remains stable after it is reached. Participants who believe that their concerns were heard may accept an outcome that is not ideal, whereas those who perceive the procedure as unfair may resist even a beneficial compromise. A mediator can improve the process by clarifying interests, separating personal criticism from substantive disagreement and ensuring that speaking time is balanced. These measures do not eliminate conflicting priorities. Instead, they create conditions in which parties can evaluate trade-offs more accurately. Written summaries are useful, provided that participants have an opportunity to correct misunderstandings. Procedural fairness is therefore not a decorative feature of negotiation; it can determine whether commitments are trusted, implemented and sustained over time.",
  "qs": [
   [
    "What can affect an agreement’s stability?",
    [
     "The fairness of the process",
     "Only the largest financial share",
     "Whether no one speaks"
    ],
    "The fairness of the process",
    "The text links process to stability."
   ],
   [
    "People may accept a non-ideal outcome if…",
    [
     "they feel their concerns were heard",
     "they were prevented from speaking",
     "all conflict disappears"
    ],
    "they feel their concerns were heard",
    "This is directly stated."
   ],
   [
    "A mediator should…",
    [
     "balance participation and clarify interests",
     "encourage personal criticism",
     "hide trade-offs"
    ],
    "balance participation and clarify interests",
    "The mediator’s actions are listed."
   ],
   [
    "Written summaries are useful when…",
    [
     "participants can correct misunderstandings",
     "they replace all discussion",
     "they are kept secret"
    ],
    "participants can correct misunderstandings",
    "Qualification in the text."
   ],
   [
    "Procedural fairness is…",
    [
     "important to trust and implementation",
     "merely decorative",
     "a guarantee that priorities align"
    ],
    "important to trust and implementation",
    "Conclusion highlights its role."
   ]
  ]
 },
 {
  "title": "Responsible innovation and digital risk",
  "text": "New digital services can deliver substantial benefits, but their risks are often distributed unevenly. An automated system may save time for an organisation while creating additional work for users who must correct its errors. A data-driven product may improve personalisation yet collect information that people do not fully understand how to control. Responsible innovation begins by identifying affected groups and assessing likely harms before deployment. It also requires monitoring after launch, since real-world conditions may differ from the assumptions made during development. Clear accountability matters: users should know how to challenge a decision and where to report a problem. Security measures, accessibility and transparent explanations should be treated as part of the design rather than added later. Innovation is not made less ambitious by these safeguards. On the contrary, anticipating risks can prevent costly failures and make a service more dependable over its lifetime.",
  "qs": [
   [
    "How may digital risks be distributed?",
    [
     "Unevenly among groups",
     "Equally in every case",
     "Only among developers"
    ],
    "Unevenly among groups",
    "The opening states this."
   ],
   [
    "Why is post-launch monitoring necessary?",
    [
     "Actual conditions may differ from assumptions",
     "Testing is always pointless",
     "Users never report issues"
    ],
    "Actual conditions may differ from assumptions",
    "The text gives this reason."
   ],
   [
    "What should users be able to do?",
    [
     "Challenge a decision and report a problem",
     "Access private data of others",
     "Disable all accountability"
    ],
    "Challenge a decision and report a problem",
    "This is stated as accountability."
   ],
   [
    "Safeguards should be…",
    [
     "part of the design from the outset",
     "added only after failure",
     "ignored to speed launch"
    ],
    "part of the design from the outset",
    "Design principle in passage."
   ],
   [
    "The author argues safeguards…",
    [
     "can make innovation more dependable",
     "necessarily reduce ambition",
     "are unrelated to service quality"
    ],
    "can make innovation more dependable",
    "Final paragraph makes the positive case."
   ]
  ]
 }],listening=[
 {
  "title": "Reviewing an evidence-based proposal",
  "lines": [
   [
    "Chair",
    "The proposal recommends extending the pilot for another quarter."
   ],
   [
    "Analyst",
    "The initial data is promising, but the sample is not yet representative."
   ],
   [
    "Chair",
    "Would a larger sample resolve that concern?"
   ],
   [
    "Analyst",
    "It would help, although we should also compare results across districts."
   ],
   [
    "Finance",
    "The extension has a cost; can we set a spending ceiling?"
   ],
   [
    "Analyst",
    "Yes, with milestones and a review at the midpoint."
   ],
   [
    "Chair",
    "Then the decision is conditional on those safeguards."
   ],
   [
    "Analyst",
    "I will revise the proposal and specify the evaluation criteria."
   ]
  ],
  "qs": [
   [
    "What is the main limitation of the initial data?",
    [
     "The sample may not be representative",
     "The pilot has no cost",
     "No results were collected"
    ],
    "The sample may not be representative",
    "Analyst explicitly notes sample limitation."
   ],
   [
    "What comparison is also suggested?",
    [
     "Across districts",
     "Across currencies",
     "Across unrelated countries"
    ],
    "Across districts",
    "Analyst mentions district comparison."
   ],
   [
    "What does Finance request?",
    [
     "A spending ceiling",
     "A permanent budget increase",
     "The pilot’s cancellation"
    ],
    "A spending ceiling",
    "Finance asks to set a ceiling."
   ],
   [
    "The decision is…",
    [
     "conditional on safeguards",
     "already unconditional",
     "rejected"
    ],
    "conditional on safeguards",
    "Chair states conditional decision."
   ],
   [
    "What will Analyst revise?",
    [
     "Proposal and evaluation criteria",
     "The raw data only",
     "The meeting schedule"
    ],
    "Proposal and evaluation criteria",
    "Final line."
   ]
  ]
 },
 {
  "title": "Discussing research limitations",
  "lines": [
   [
    "Editor",
    "Your conclusion sounds broader than the evidence supports."
   ],
   [
    "Author",
    "I agree the wording may overstate the result."
   ],
   [
    "Editor",
    "The study covers one region and a relatively short period."
   ],
   [
    "Author",
    "We can qualify the claim and explain the context."
   ],
   [
    "Editor",
    "Could you distinguish correlation from causation?"
   ],
   [
    "Author",
    "Certainly. The design does not establish a causal link."
   ],
   [
    "Editor",
    "Please add a note about replication."
   ],
   [
    "Author",
    "I will revise the discussion and cite the follow-up study."
   ]
  ],
  "qs": [
   [
    "What does the editor think is too broad?",
    [
     "The conclusion",
     "The sample size alone",
     "The bibliography"
    ],
    "The conclusion",
    "Editor says conclusion broad."
   ],
   [
    "The study covers…",
    [
     "one region and a short period",
     "all countries over decades",
     "no region"
    ],
    "one region and a short period",
    "Detail in line three."
   ],
   [
    "Does the design establish causation?",
    [
     "No",
     "Yes, conclusively",
     "The author does not know"
    ],
    "No",
    "Author explicitly says no causal link."
   ],
   [
    "What note is requested?",
    [
     "About replication",
     "About the author’s salary",
     "About page numbers"
    ],
    "About replication",
    "Editor requests replication note."
   ],
   [
    "What will the author do?",
    [
     "Revise discussion and cite follow-up",
     "Withdraw all data",
     "Remove limitations"
    ],
    "Revise discussion and cite follow-up",
    "Final line."
   ]
  ]
 },
 {
  "title": "Negotiating project scope",
  "lines": [
   [
    "Client",
    "We would like the analytics dashboard included in the first release."
   ],
   [
    "Lead",
    "That addition would affect the timeline unless we reduce the scope elsewhere."
   ],
   [
    "Client",
    "Which features could be deferred without undermining the core value?"
   ],
   [
    "Lead",
    "The export module could follow in a second phase."
   ],
   [
    "Client",
    "Would the dashboard still meet our reporting requirements?"
   ],
   [
    "Lead",
    "Yes, provided we agree on the key metrics this week."
   ],
   [
    "Client",
    "Let us document the revised milestones."
   ],
   [
    "Lead",
    "I will send a revised schedule with the trade-offs highlighted."
   ]
  ],
  "qs": [
   [
    "What is the client asking to include?",
    [
     "Analytics dashboard",
     "Export module",
     "A mobile redesign"
    ],
    "Analytics dashboard",
    "Opening line."
   ],
   [
    "What could affect the timeline?",
    [
     "The scope addition",
     "The client’s signature",
     "The reporting deadline only"
    ],
    "The scope addition",
    "Lead explains scope affects timeline."
   ],
   [
    "What may be deferred?",
    [
     "Export module",
     "Dashboard",
     "Key metrics"
    ],
    "Export module",
    "Lead suggests this."
   ],
   [
    "What must be agreed this week?",
    [
     "Key metrics",
     "Final invoice",
     "Second phase staffing"
    ],
    "Key metrics",
    "Lead condition."
   ],
   [
    "What will Lead send?",
    [
     "Revised schedule highlighting trade-offs",
     "The old contract unchanged",
     "Dashboard source code"
    ],
    "Revised schedule highlighting trade-offs",
    "Last line."
   ]
  ]
 },
 {
  "title": "Assessing a policy’s impact",
  "lines": [
   [
    "Host",
    "Critics argue the policy places a disproportionate burden on small firms."
   ],
   [
    "Expert",
    "That concern is valid unless support measures are targeted."
   ],
   [
    "Host",
    "What evidence would indicate the policy is working?"
   ],
   [
    "Expert",
    "We should track emissions, compliance costs and employment."
   ],
   [
    "Host",
    "Could those indicators conflict?"
   ],
   [
    "Expert",
    "Certainly. A reduction in emissions may coincide with higher short-term costs."
   ],
   [
    "Host",
    "So the evaluation needs a longer horizon?"
   ],
   [
    "Expert",
    "Yes, and it should publish the distributional effects, not just averages."
   ]
  ],
  "qs": [
   [
    "Who may face a disproportionate burden?",
    [
     "Small firms",
     "Large public agencies",
     "Researchers"
    ],
    "Small firms",
    "Criticism in first line."
   ],
   [
    "What support should be?",
    [
     "Targeted",
     "Unrestricted",
     "Delayed indefinitely"
    ],
    "Targeted",
    "Expert states targeted support."
   ],
   [
    "Which indicators are suggested?",
    [
     "Emissions, costs and employment",
     "Only public opinion",
     "Only revenue"
    ],
    "Emissions, costs and employment",
    "Line four."
   ],
   [
    "Why may indicators conflict?",
    [
     "Environmental gains may raise short-term costs",
     "All metrics measure the same thing",
     "No data is available"
    ],
    "Environmental gains may raise short-term costs",
    "Expert explains trade-off."
   ],
   [
    "What should reports include?",
    [
     "Distributional effects",
     "Only averages",
     "No cost data"
    ],
    "Distributional effects",
    "Final line."
   ]
  ]
 },
 {
  "title": "Mediation and procedural fairness",
  "lines": [
   [
    "Mediator",
    "I would like each party to describe its priorities without interruption."
   ],
   [
    "A",
    "Our concern is that the revised deadline was imposed without consultation."
   ],
   [
    "B",
    "The client changed the requirements, so the schedule became unrealistic."
   ],
   [
    "Mediator",
    "It seems both sides need a transparent change-control process."
   ],
   [
    "A",
    "We could accept a new date if milestones are agreed in writing."
   ],
   [
    "B",
    "I can agree, provided urgent changes are reviewed jointly."
   ],
   [
    "Mediator",
    "I will draft the procedure and circulate it for comments. Does that address the main concern?"
   ],
   [
    "B",
    "Agreed."
   ]
  ],
  "qs": [
   [
    "What is A’s concern?",
    [
     "Deadline imposed without consultation",
     "Client cancelled the project",
     "No written milestone"
    ],
    "Deadline imposed without consultation",
    "A states the concern."
   ],
   [
    "Why did the schedule become unrealistic?",
    [
     "Requirements changed",
     "The team refused to work",
     "Mediator shortened it"
    ],
    "Requirements changed",
    "B explains cause."
   ],
   [
    "What process is suggested?",
    [
     "Transparent change-control",
     "No more meetings",
     "Automatic approval"
    ],
    "Transparent change-control",
    "Mediator’s suggestion."
   ],
   [
    "A’s acceptance depends on…",
    [
     "written milestones",
     "no new date",
     "ending collaboration"
    ],
    "written milestones",
    "A states condition."
   ],
   [
    "Who drafts the procedure?",
    [
     "Mediator",
     "A",
     "Client"
    ],
    "Mediator",
    "Final line."
   ]
  ]
 },
 {
  "title": "Digital security risk briefing",
  "lines": [
   [
    "Security",
    "The audit identified a weakness in the authentication process."
   ],
   [
    "Director",
    "Is there evidence that the weakness was exploited?"
   ],
   [
    "Security",
    "Not at present, although logs are incomplete."
   ],
   [
    "Director",
    "What immediate mitigation do you recommend?"
   ],
   [
    "Security",
    "Patch the service, rotate credentials and notify affected users."
   ],
   [
    "Director",
    "Could that interrupt access?"
   ],
   [
    "Security",
    "A short disruption is possible; we can schedule it overnight."
   ],
   [
    "Director",
    "Document the uncertainty and the verification steps."
   ]
  ],
  "qs": [
   [
    "What did the audit identify?",
    [
     "Authentication weakness",
     "A failed backup",
     "A new feature"
    ],
    "Authentication weakness",
    "Opening statement."
   ],
   [
    "Is exploitation confirmed?",
    [
     "No, logs are incomplete",
     "Yes, fully confirmed",
     "The system has no logs"
    ],
    "No, logs are incomplete",
    "Security says not at present."
   ],
   [
    "What mitigation is advised?",
    [
     "Patch, rotate credentials, notify users",
     "Delete logs",
     "Ignore the weakness"
    ],
    "Patch, rotate credentials, notify users",
    "Three actions named."
   ],
   [
    "When could disruption be scheduled?",
    [
     "Overnight",
     "During peak hours",
     "Never"
    ],
    "Overnight",
    "Security suggests overnight."
   ],
   [
    "What should be documented?",
    [
     "Uncertainty and verification steps",
     "Passwords",
     "Only the patch version"
    ],
    "Uncertainty and verification steps",
    "Director’s instruction."
   ]
  ]
 }],speaking=[
 {
  "title": "Presenting a nuanced argument",
  "turns": [
   [
    "You need to qualify a claim that the data strongly suggests but does not prove.",
    "Нужно осторожно сформулировать вывод.",
    [
     "The evidence is consistent with the claim, although it does not establish it conclusively.",
     "The data proves everything.",
     "There is no evidence at all."
    ],
    0,
    "B2 response qualifies strength of evidence."
   ],
   [
    "A colleague asks about a limitation.",
    "Коллега спрашивает об ограничении.",
    [
     "One limitation is that the sample may not reflect the wider population.",
     "There are no limitations.",
     "The sample is irrelevant."
    ],
    0,
    "Acknowledge limitation precisely."
   ],
   [
    "You want to introduce an alternative explanation.",
    "Нужно представить альтернативу.",
    [
     "An alternative explanation worth considering is the effect of external factors.",
     "That explanation is impossible.",
     "I do not want to discuss it."
    ],
    0,
    "Diplomatic framing."
   ],
   [
    "You partially agree with a counterargument.",
    "Частично согласись с возражением.",
    [
     "I agree to some extent; however, the broader context should also be considered.",
     "You are completely wrong.",
     "I agree with everything."
    ],
    0,
    "Nuanced concession."
   ],
   [
    "You conclude and note future work.",
    "Заверши выводом и дальнейшей работой.",
    [
     "Further research would be needed to determine whether the pattern holds in other settings.",
     "No further work is useful.",
     "The issue is solved forever."
    ],
    0,
    "Appropriate qualified conclusion."
   ]
  ]
 },
 {
  "title": "Negotiating a workable compromise",
  "turns": [
   [
    "The timeline is unrealistic, but you want to keep the partnership constructive.",
    "Срок нереалистичен, сохрани конструктивность.",
    [
     "Could we agree on a revised timeline that reflects the additional scope?",
     "You made the deadline impossible.",
     "We should cancel everything."
    ],
    0,
    "Diplomatic proposal."
   ],
   [
    "The other side rejects your first option.",
    "Сторона отвергает вариант.",
    [
     "I understand your concern. What if we deliver the core features first?",
     "Then there is no point talking.",
     "You must accept my plan."
    ],
    0,
    "Offer a phased alternative."
   ],
   [
    "You need a condition before agreeing.",
    "Назови условие.",
    [
     "I would be willing to proceed, provided the milestones are documented.",
     "I agree with no conditions.",
     "I refuse to explain."
    ],
    0,
    "Provided that introduces a condition."
   ],
   [
    "You want to explore shared interests.",
    "Выясни общие интересы.",
    [
     "It may help to identify the outcomes that matter to both parties.",
     "Only my outcome matters.",
     "Let us avoid the issue."
    ],
    0,
    "Interest-based negotiation."
   ],
   [
    "You close the discussion.",
    "Заверши переговоры.",
    [
     "Let us record the agreed actions and review them next week.",
     "We will remember it somehow.",
     "The discussion was pointless."
    ],
    0,
    "Document agreement and follow-up."
   ]
  ]
 },
 {
  "title": "Giving constructive feedback",
  "turns": [
   [
    "The report is useful but its conclusion is unsupported.",
    "Отчёт полезен, но вывод не подкреплён.",
    [
     "The analysis is valuable; could we add evidence to support the final conclusion?",
     "This report is terrible.",
     "The conclusion is always correct."
    ],
    0,
    "Specific and respectful feedback."
   ],
   [
    "A draft is difficult to follow.",
    "Черновик трудно читать.",
    [
     "One suggestion would be to reorganise the section around the key findings.",
     "You write badly.",
     "Do not change anything."
    ],
    0,
    "Offer actionable suggestion."
   ],
   [
    "You appreciate effort while noting a gap.",
    "Отметь усилия и пробел.",
    [
     "I appreciate the work involved; one area that needs clarification is the methodology.",
     "You did nothing useful.",
     "Everything is perfect."
    ],
    0,
    "Balanced feedback."
   ],
   [
    "You ask for a revision without sounding abrupt.",
    "Попроси доработать дипломатично.",
    [
     "Would you be able to clarify these two points before the next review?",
     "Fix this now.",
     "I will rewrite it myself."
    ],
    0,
    "Polite request."
   ],
   [
    "You finish the feedback conversation.",
    "Заверши беседу.",
    [
     "Let us agree on the next steps and check the revised version together.",
     "That is all; do not ask questions.",
     "There is no next step."
    ],
    0,
    "Collaborative follow-through."
   ]
  ]
 },
 {
  "title": "Responding to a challenging question",
  "turns": [
   [
    "You do not know a precise figure during a briefing.",
    "Ты не знаешь точную цифру.",
    [
     "I do not have the exact figure to hand; I can verify it and follow up.",
     "The figure is definitely 100.",
     "I will invent an estimate."
    ],
    0,
    "Honest, professional response."
   ],
   [
    "A question contains an unclear assumption.",
    "Вопрос содержит неясное предположение.",
    [
     "Could I clarify what you mean by the underlying assumption?",
     "Your question makes no sense.",
     "I will ignore the assumption."
    ],
    0,
    "Ask for clarification."
   ],
   [
    "You need to distinguish fact from interpretation.",
    "Раздели факт и интерпретацию.",
    [
     "The data shows the pattern; the explanation remains an interpretation.",
     "The interpretation is a fact.",
     "The data is irrelevant."
    ],
    0,
    "Precise distinction."
   ],
   [
    "You are asked to comment beyond the available evidence.",
    "Просят вывод за пределами данных.",
    [
     "I would be cautious about drawing that conclusion from the available evidence.",
     "That conclusion is certainly true.",
     "No evidence matters."
    ],
    0,
    "Appropriate caution."
   ],
   [
    "You promise a follow-up.",
    "Обещай уточнить и вернуться.",
    [
     "I will check the source and provide a substantiated answer after the meeting.",
     "I will guess later.",
     "I will never respond."
    ],
    0,
    "Clear next action."
   ]
  ]
 },
 {
  "title": "Leading a problem-solving meeting",
  "turns": [
   [
    "The team is discussing symptoms rather than the root cause.",
    "Команда обсуждает симптомы, а не причину.",
    [
     "Before choosing a fix, let us identify the underlying cause.",
     "Let us patch every symptom blindly.",
     "The cause does not matter."
    ],
    0,
    "Root-cause focus."
   ],
   [
    "You propose a limited test.",
    "Предложи ограниченный тест.",
    [
     "We could trial the solution on a small scale and evaluate the results.",
     "Deploy it everywhere immediately.",
     "Avoid testing."
    ],
    0,
    "Risk-aware proposal."
   ],
   [
    "You need measurable success criteria.",
    "Нужны критерии успеха.",
    [
     "Let us define measurable indicators before the trial begins.",
     "We will know if it feels better.",
     "No criteria are needed."
    ],
    0,
    "Define metrics in advance."
   ],
   [
    "The trial produces mixed results.",
    "Результаты неоднозначны.",
    [
     "The outcome is mixed; we should examine the trade-offs before expanding.",
     "It is a complete success.",
     "We should hide the results."
    ],
    0,
    "Nuanced interpretation."
   ],
   [
    "You assign next steps.",
    "Назначь дальнейшие действия.",
    [
     "I will document the decisions, owners and review date.",
     "Everyone can remember it.",
     "There are no owners."
    ],
    0,
    "Clear accountability."
   ]
  ]
 },
 {
  "title": "Explaining an ethical concern",
  "turns": [
   [
    "A system may collect data users do not understand.",
    "Система собирает данные без понятного согласия.",
    [
     "We should ensure consent is informed and the purpose is transparent.",
     "Collect everything by default.",
     "Users do not need to know."
    ],
    0,
    "Ethical data use."
   ],
   [
    "You point out unequal effects.",
    "Отметь неравномерные последствия.",
    [
     "The impact may be uneven, so we should assess affected groups separately.",
     "The average tells us everything.",
     "No one is affected."
    ],
    0,
    "Distributional assessment."
   ],
   [
    "You suggest accountability.",
    "Предложи механизм ответственности.",
    [
     "Users should have a clear way to challenge decisions and report harm.",
     "There should be no appeal.",
     "The system should remain secret."
    ],
    0,
    "Accountability mechanism."
   ],
   [
    "A colleague says safeguards slow innovation.",
    "Коллега считает safeguards помехой.",
    [
     "Anticipating risks can prevent costly failures and strengthen reliability.",
     "Safeguards are always useless.",
     "Innovation should stop."
    ],
    0,
    "Argue benefits of safeguards."
   ],
   [
    "You summarise a responsible approach.",
    "Подведи итог.",
    [
     "We should build transparency, accessibility and security into the design from the outset.",
     "Add them only after a failure.",
     "Ignore all risks."
    ],
    0,
    "Design responsibility."
   ]
  ]
 }],writing=[
 {
  "title": "Analytical opinion essay",
  "min": 120,
  "max": 180,
  "prompt": "Write 120–180 words: Should organisations prioritise measurable outcomes over hours worked? Develop a balanced argument and a clear conclusion.",
  "criteria": [
   "Позиция сформулирована и аргументирована",
   "Рассмотрены контраргументы",
   "Использованы формальные связки и точные формулировки",
   "Текст 120–180 слов и логично организован"
  ],
  "phrases": [
   "To a certain extent…",
   "A key consideration is…",
   "Nevertheless…",
   "This suggests that…",
   "In conclusion…"
  ],
  "sample": "Organisations should generally prioritise measurable outcomes over hours worked, since time spent at a desk does not necessarily reflect the quality of a contribution. Outcome-based evaluation can encourage autonomy and reduce unnecessary meetings. It may also make expectations clearer when objectives are agreed in advance. Nevertheless, this approach is not suitable for every role. Some services require continuous coverage, and complex teamwork cannot always be assessed through individual targets. There is also a risk that poorly designed metrics will encourage employees to focus on quantity rather than quality. In my view, the most effective system combines clear outcomes with regular feedback and a reasonable degree of flexibility. This would allow managers to assess performance more fairly while recognising the different demands of each position.  In practice, managers should agree on a small number of indicators with employees before the review period begins. They should also discuss unexpected circumstances rather than treating every missed target as poor performance. This balance makes the system more transparent and encourages people to improve the work itself."
 },
 {
  "title": "Formal proposal",
  "min": 120,
  "max": 180,
  "prompt": "Write a 120–180-word proposal to introduce a repair-and-reuse programme in a local community. Include benefits, resources and implementation steps.",
  "criteria": [
   "Proposal has a clear purpose and structure",
   "Benefits and resources are evaluated",
   "Implementation steps are practical",
   "Formal style and 120–180 words"
  ],
  "phrases": [
   "I would like to propose…",
   "The main benefit would be…",
   "In terms of resources…",
   "It is recommended that…"
  ],
  "sample": "I would like to propose a community repair-and-reuse programme to reduce waste and make useful items available for longer. The initiative could begin with a monthly repair event at the local library, where volunteers help residents fix small appliances, clothing and bicycles. The main benefit would be lower household costs, alongside a reduction in discarded materials. Resources would include a suitable room, basic tools and a small budget for safety equipment. To ensure that the programme is manageable, it is recommended that the council organise a three-month pilot and collect feedback from participants. If demand is sufficient, additional sessions could be introduced. This proposal offers a practical way to encourage sustainable habits while strengthening community involvement.  The organisers should also record which repairs are completed and which items cannot safely be restored. Local schools and community groups could help publicise the sessions. After the pilot, attendance, costs and participant feedback would show whether the programme should become a regular service."
 },
 {
  "title": "Critical review",
  "min": 120,
  "max": 180,
  "prompt": "Write a 120–180-word critical review of a report, film, service or book. Evaluate its strengths and limitations and give a recommendation.",
  "criteria": [
   "Evaluation is supported by examples",
   "Strengths and limitations are both addressed",
   "Language is precise and appropriately formal",
   "Clear recommendation and 120–180 words"
  ],
  "phrases": [
   "What makes it effective is…",
   "One limitation is…",
   "The evidence suggests…",
   "Overall, I would recommend…"
  ],
  "sample": "The report offers a convincing overview of how digital services affect public access to information. Its strongest feature is the comparison of several case studies, which allows readers to see how outcomes differ across contexts. The language is clear, and the recommendations are supported by relevant evidence. However, the report pays limited attention to users with low digital confidence. This omission is significant because accessibility is central to the issue being discussed. A wider set of interviews would have strengthened the analysis and made the conclusions more balanced. Overall, I would recommend the report as a useful starting point for policymakers, although its findings should be supplemented with evidence from groups that are less well represented.  A useful follow-up would compare the report’s recommendations with evidence collected after publication. This would help readers distinguish between conclusions that remain reliable and those that need revision. Despite its limitations, the report raises important questions and provides a sound basis for further discussion."
 },
 {
  "title": "Report on findings",
  "min": 120,
  "max": 180,
  "prompt": "Write a 120–180-word report about a hypothetical survey on remote work. State the purpose, summarise findings and recommend actions.",
  "criteria": [
   "Purpose and scope are clearly stated",
   "Findings are synthesised, not merely listed",
   "Recommendations follow from evidence",
   "Formal organisation and 120–180 words"
  ],
  "phrases": [
   "The survey was conducted to…",
   "The findings indicate…",
   "In contrast…",
   "It is recommended that…"
  ],
  "sample": "The survey was conducted among 150 employees to examine the effectiveness of remote work. The findings indicate that most respondents value flexibility and report improved concentration when completing individual tasks. In contrast, employees involved in cross-functional projects described difficulties coordinating decisions and maintaining informal communication. A further concern was the lack of clear boundaries between work and personal time. It is recommended that the organisation establish shared availability windows and provide guidance on workload management. Managers should also review team outcomes after three months to determine whether the measures have improved collaboration. Overall, the results suggest that remote work can be effective, provided that flexibility is supported by clear communication and appropriate management practices.  The survey should be repeated after the changes have been introduced, using the same questions where possible. This would make it easier to identify meaningful differences rather than relying on informal impressions. The organisation should publish the results and explain any further adjustments to its working arrangements."
 },
 {
  "title": "Diplomatic complaint",
  "min": 120,
  "max": 180,
  "prompt": "Write a formal complaint to a service provider about repeated failures. Explain the impact, request a remedy and set a reasonable expectation.",
  "criteria": [
   "Tone is firm yet diplomatic",
   "Specific facts and impact are described",
   "Remedy and response expectation are clear",
   "Formal language and 120–180 words"
  ],
  "phrases": [
   "I am writing to express concern…",
   "The issue has occurred…",
   "This has resulted in…",
   "I would appreciate it if…"
  ],
  "sample": "I am writing to express concern about repeated delays in the delivery of our orders. On three occasions this month, the items arrived later than the agreed date, which disrupted our schedule and required staff to rearrange their duties. We recognise that unforeseen circumstances may arise; however, the absence of advance notice has made it difficult to plan effectively. I would appreciate an explanation of the causes and confirmation of the measures being introduced to prevent further delays. In addition, please provide a revised delivery schedule and a reliable point of contact for urgent enquiries. We hope to resolve the matter constructively and maintain our working relationship. I would be grateful for a response within five working days.  We would also welcome a short review meeting to assess whether the revised arrangements are working. If delays continue, alternative delivery options may need to be considered. Our preference is to agree on a practical improvement plan, with clear responsibilities and dates, rather than escalate the matter unnecessarily."
 },
 {
  "title": "Reflective account",
  "min": 120,
  "max": 180,
  "prompt": "Write a 120–180-word reflective account of a challenging decision. Explain alternatives, reasoning, consequences and learning.",
  "criteria": [
   "Situation and alternatives are clearly explained",
   "Reasoning is developed and nuanced",
   "Consequences and learning are included",
   "Coherent paragraphs and 120–180 words"
  ],
  "phrases": [
   "At first…",
   "Having considered…",
   "In retrospect…",
   "The experience taught me…"
  ],
  "sample": "I once had to decide whether to accept a demanding project alongside my existing responsibilities. At first, I was attracted by the opportunity to develop new skills and take on a more visible role. However, I considered the possible effect on my workload and the quality of my current work. One alternative was to decline, while another was to negotiate a revised schedule. After discussing the options with my manager, I chose the latter. The project was still challenging, but the agreed milestones made it manageable. In retrospect, asking for clarification was more effective than attempting to handle everything independently. The experience taught me that responsible decisions require ambition, realistic planning and open communication.  I would use the same approach again, but I would raise capacity concerns earlier and review progress more frequently. The outcome was positive because the expectations were made explicit, not because the workload became smaller. That distinction has changed how I assess new opportunities."
 }
];

let state=read(KEY,{progress:{},attempts:{}});state.progress=state.progress||{};state.attempts=state.attempts||{};
let mode='',active=0,questions=[],qi=0,score=0,finished=false,passed=false,summaryShown=false,current=null,recognition=null,writeActive=-1,writeDraft='',writeChecks=[];
const requiredKeys=[...grammar.map((_,i)=>'g'+i),...themes.map((_,i)=>'v'+i),...readings.map((_,i)=>'r'+i),...listening.map((_,i)=>'l'+i),...speaking.map((_,i)=>'s'+i),...writing.map((_,i)=>'w'+i)];const total=requiredKeys.length;
function unlocked(){const previous=window.FamilyEnglishB1?.progress?.();return !!previous&&previous.done===previous.total&&previous.examPassed===true}
function count(){return requiredKeys.filter(k=>state.progress[k]?.done).length}
const extraVocab=[["fluctuate","колебаться","Prices fluctuate throughout the year when demand changes.","Цены колеблются в течение года при изменении спроса."],["forthcoming","предстоящий; готовящийся","The forthcoming report will include the latest figures.","В предстоящий отчёт включат последние данные."],["foster","способствовать; развивать","The programme aims to foster cooperation between schools.","Программа направлена на развитие сотрудничества между школами."],["fundamental","основополагающий","Mutual trust is fundamental to building a successful long-term partnership.","Доверие — основа успешного партнёрства."],["generate","создавать; генерировать","The campaign generated considerable interest among local residents across the region.","Кампания вызвала интерес у местных жителей."],["incorporate","включать; объединять","The final design will incorporate feedback from users.","В окончательный дизайн включат отзывы пользователей."],["inevitable","неизбежный","Some delays are inevitable during a major renovation.","При масштабном ремонте некоторые задержки неизбежны."],["inhibit","сдерживать; препятствовать","Fear of failure can inhibit creativity and prevent people from sharing ideas.","Страх неудачи может мешать творчеству."],["initiate","инициировать; начинать","The manager initiated a review of the safety procedures.","Руководитель инициировал проверку процедур безопасности."],["insight","понимание; глубокое представление","The interview gave us useful insight into customer needs.","Интервью помогло лучше понять потребности клиентов."],["intrinsic","внутренне присущий","Curiosity is an intrinsic part of scientific research.","Любознательность — неотъемлемая часть научного исследования."],["justify","обосновывать; оправдывать","You should justify your choice with clear evidence.","Следует обосновать свой выбор убедительными доказательствами."],["manipulate","манипулировать; изменять","The software allows users to manipulate large data sets.","Программа позволяет пользователям обрабатывать большие наборы данных."],["mechanism","механизм","The report explains the mechanism behind the price change.","В отчёте объясняется механизм изменения цены."],["migrate","мигрировать; перемещать","Many birds migrate south when the weather becomes colder.","Многие птицы мигрируют на юг с наступлением холодов."],["minimal","минимальный","The repair caused minimal disruption to daily work.","Ремонт практически не помешал повседневной работе."],["modify","изменять; модифицировать","We had to modify the plan after receiving new information.","После получения новых сведений нам пришлось изменить план."],["ongoing","текущий; продолжающийся","The ongoing investigation has not reached a conclusion.","Продолжающееся расследование ещё не завершено."],["overall","общий; в целом","Overall, the new system is easier to use.","В целом новой системой пользоваться проще."],["perceive","воспринимать","People may perceive the same situation in different ways.","Люди могут по-разному воспринимать одну и ту же ситуацию."],["persist","сохраняться; упорствовать","If the problem persists, contact the support team.","Если проблема сохранится, обратитесь в службу поддержки."],["phenomenon","явление","The northern lights are a natural phenomenon that attracts visitors every winter.","Северное сияние — природное явление."],["potential","потенциал; потенциальный","The project has the potential to reduce energy use.","У проекта есть потенциал для снижения энергопотребления."],["precise","точный","Please provide a precise description of the issue.","Пожалуйста, дайте точное описание проблемы."],["predict","предсказывать","It is difficult to predict how the market will react.","Трудно предсказать реакцию рынка."],["priority","приоритет","The safety of every passenger remains our highest priority throughout the journey.","Безопасность остаётся нашим главным приоритетом."],["pursue","стремиться; заниматься","She decided to pursue a career in research.","Она решила строить карьеру в научной сфере."],["rigid","жёсткий; негибкий","A rigid schedule can make family life more stressful.","Жёсткое расписание может усложнить семейную жизнь."],["sector","сектор; отрасль","The technology sector has changed rapidly over the past several decades.","Технологический сектор быстро изменился."],["sequence","последовательность","Follow the sequence shown in the instructions to complete each step correctly.","Следуйте последовательности, указанной в инструкции."],["supplement","дополнение; дополнять","The short guide supplements the full user manual.","Краткое руководство дополняет полную инструкцию пользователя."],["suspend","приостанавливать","The service was suspended while the security issue was investigated.","Работу сервиса приостановили на время расследования проблемы безопасности."],["temporary","временный","The office will move to a temporary location during repairs.","На время ремонта офис переедет во временное помещение."],["thereby","тем самым","The update reduced repeated errors, thereby improving reliability across the entire system.","Обновление уменьшило количество ошибок и тем самым повысило надёжность."],["transform","преобразовывать","Digital tools can transform the way a small business operates.","Цифровые инструменты могут изменить работу малого бизнеса."],["transition","переход; переходный период","The transition to the new system will take several weeks.","Переход на новую систему займёт несколько недель."],["undergo","проходить; подвергаться","The building will undergo major repairs this winter.","Этой зимой здание пройдёт капитальный ремонт."],["undertake","предпринимать; брать на себя","The organisation agreed to undertake an independent review.","Организация согласилась провести независимую проверку."],["valid","действительный; обоснованный","Your ticket is valid for travel until midnight.","Ваш билет действителен для поездки до полуночи."],["whereas","тогда как","The first option is cheaper, whereas the second is more reliable.","Первый вариант дешевле, тогда как второй надёжнее."],["widespread","широко распространённый","The survey found widespread support for the proposal.","Опрос выявил широкую поддержку предложения."],["abolish","отменять; упразднять","The council voted to abolish the outdated licensing rule after a public consultation.","После общественного обсуждения совет проголосовал за отмену устаревшего правила лицензирования."],["absurd","абсурдный","It would be absurd to reject the proposal without examining the evidence.","Было бы нелепо отклонять предложение, даже не изучив представленные доказательства."],["accelerate","ускорять","The new training programme should accelerate the development of practical skills.","Новая программа обучения должна ускорить развитие практических профессиональных навыков."],["accommodate","размещать; учитывать потребности","The conference centre can accommodate up to five hundred delegates.","Конференц-центр может разместить до пятисот участников крупной международной конференции."],["accumulate","накапливать","Small monthly savings gradually accumulate into a useful emergency fund.","Небольшие ежемесячные сбережения постепенно превращаются в полезный резервный фонд."],["activate","активировать","Press this button to activate the security system before leaving.","Перед уходом нажмите эту кнопку, чтобы включить систему безопасности."],["adjacent","смежный; соседний","The laboratory occupies a room adjacent to the main research centre.","Лаборатория находится в помещении, расположенном рядом с главным исследовательским центром."],["ambiguous","двусмысленный; неоднозначный","The contract contains an ambiguous clause that requires legal clarification.","В договоре есть неоднозначный пункт, который требует юридического разъяснения."],["amid","среди; посреди","The company announced the merger amid growing concerns about competition.","Компания объявила об объединении на фоне растущих опасений по поводу конкуренции."],["append","добавлять в конец","You can append a short explanation to the end of the report.","В конце отчёта можно добавить краткое пояснение с необходимыми подробностями."],["applicable","применимый","These safety requirements are applicable to every employee and contractor.","Эти требования безопасности распространяются на всех сотрудников и привлечённых подрядчиков."],["arbitrary","произвольный","The committee rejected the arbitrary limits because no evidence supported them.","Комиссия отклонила произвольные ограничения, поскольку доказательств в их пользу не было."],["attain","достигать","With consistent practice, learners can attain a high level of fluency.","Благодаря регулярной практике учащиеся могут достичь высокого уровня свободного владения языком."],["audit","проводить аудит; проверка","An independent team will audit the accounts before the annual meeting.","Перед ежегодным собранием независимая команда проведёт проверку финансовой отчётности."],["authentic","подлинный","Researchers checked whether the documents were authentic before publishing them.","Перед публикацией исследователи проверили подлинность всех представленных документов."],["automate","автоматизировать","The department plans to automate routine tasks and reduce manual errors.","Отдел планирует автоматизировать повторяющиеся задачи и сократить количество ошибок."],["autonomous","автономный","The region has an autonomous government with responsibility for local services.","В регионе действует автономное правительство, отвечающее за предоставление местных услуг."],["backlash","резкая негативная реакция","The sudden price increase triggered a backlash among loyal customers.","Резкое повышение цен вызвало волну недовольства среди постоянных покупателей компании."],["breach","нарушение; пролом","The investigation revealed a serious breach of customer data protection rules.","Расследование выявило серьёзное нарушение правил защиты персональных данных клиентов."],["coherent","связный; последовательный","Her presentation was clear and coherent, despite the complexity of the subject.","Несмотря на сложность темы, её выступление было ясным и логически последовательным."],["coincide","совпадать","The product launch will coincide with the opening of the new store.","Запуск продукта совпадёт с открытием нового магазина в центре города."],["collapse","рушиться; крах","Several smaller suppliers may collapse if payment delays continue.","Некоторые небольшие поставщики могут обанкротиться, если задержки платежей продолжатся."],["compensate","компенсировать","The airline offered vouchers to compensate passengers for the long delay.","Авиакомпания предложила ваучеры, чтобы компенсировать пассажирам длительную задержку рейса."],["complement","дополнять","The practical workshop will complement the theoretical part of the course.","Практический семинар дополнит теоретическую часть учебного курса полезными упражнениями."],["conceive","представлять; задумывать","It is difficult to conceive a solution that satisfies every participant.","Трудно придумать решение, которое удовлетворит интересы каждого участника переговоров."],["conform","соответствовать","All suppliers must conform to the company's environmental standards.","Все поставщики обязаны соблюдать экологические стандарты, установленные этой компанией."],["consequently","следовательно","Demand fell sharply; consequently, the factory reduced its weekly output.","Спрос резко упал, поэтому завод сократил еженедельный объём производства."],["consolidate","объединять; укреплять","The organisation plans to consolidate its regional offices into one centre.","Организация планирует объединить региональные офисы в единый административный центр."],["consume","потреблять","Modern data centres consume large amounts of electricity throughout the year.","Современные центры обработки данных потребляют огромное количество электроэнергии круглый год."],["convene","созывать; собираться","The chairperson will convene an emergency meeting later this afternoon.","Председатель созовёт экстренное заседание сегодня во второй половине дня."],["conversely","наоборот","Some employees prefer flexible hours; conversely, others value a fixed routine.","Одни сотрудники предпочитают гибкий график, тогда как другим важен привычный распорядок."],["corporate","корпоративный","The company introduced a new corporate policy on remote working.","Компания представила новую корпоративную политику, регулирующую работу сотрудников на удалёнке."],["crucial","решающий; крайне важный","Reliable evidence is crucial when making decisions about public health.","Надёжные доказательства крайне важны при принятии решений в сфере общественного здравоохранения."],["custody","опека; хранение","The court granted the father joint custody of their two children.","Суд предоставил отцу право совместной опеки над двумя детьми."],["debris","обломки; мусор","Emergency crews cleared the debris from the road after the storm.","После шторма спасательные службы убрали обломки и мусор с проезжей части."],["decay","разрушаться; распад","Without proper maintenance, wooden structures begin to decay surprisingly quickly.","Без надлежащего ухода деревянные конструкции начинают разрушаться довольно быстро."],["dedicate","посвящать","She decided to dedicate the next two years to medical research.","Она решила посвятить следующие два года научным исследованиям в медицине."],["deliberate","обдуманный; намеренный","The delay was deliberate because the team needed more reliable information.","Задержка была намеренной, поскольку команде требовались более надёжные сведения."],["denote","обозначать","In this diagram, the shaded areas denote regions of higher risk.","На этой схеме закрашенные области обозначают территории с повышенным уровнем риска."],["deprive","лишать","Long working hours should not deprive employees of adequate rest.","Продолжительный рабочий день не должен лишать сотрудников возможности полноценно отдыхать."],["derive","получать; выводить","The researchers derive their conclusions from several independent studies.","Исследователи делают свои выводы на основании нескольких независимых научных исследований."],["designate","назначать; обозначать","The government designated the coastal area as a protected zone.","Правительство объявило прибрежную территорию охраняемой природной зоной."],["deteriorate","ухудшаться","Relations between the two departments began to deteriorate after the merger.","После объединения отношения между двумя отделами начали постепенно ухудшаться."],["devise","разрабатывать; придумывать","Engineers devised a safer method of transporting the fragile equipment.","Инженеры разработали более безопасный способ перевозки хрупкого оборудования."],["diminish","уменьшать","Regular feedback can diminish uncertainty during a complicated project.","Регулярная обратная связь помогает уменьшить неопределённость при выполнении сложного проекта."],["discriminate","различать; дискриминировать","Employers must not discriminate against applicants because of their age.","Работодатели не должны ущемлять права кандидатов из-за их возраста."],["displace","вытеснять; перемещать","Rising rents may displace long-term residents from the city centre.","Рост арендной платы может вытеснить давних жителей из центра города."],["dispose","распоряжаться; избавляться","The laboratory must dispose of chemical waste according to strict regulations.","Лаборатория обязана утилизировать химические отходы в соответствии со строгими правилами."],["distinctive","отличительный","The building is recognisable because of its distinctive glass roof.","Здание легко узнать благодаря его необычной стеклянной крыше."],["distort","искажать","Selective statistics can distort the public's understanding of the issue.","Выборочная статистика может исказить общественное представление о данной проблеме."],["diverse","разнообразный","The university attracts a diverse group of students from many countries.","Университет привлекает самых разных студентов из большого числа стран."],["domain","область; домен","Cybersecurity has become an essential domain of modern business management.","Кибербезопасность стала важнейшей областью управления современным бизнесом."],["dominant","преобладающий","One supplier remains dominant because its competitors lack distribution networks.","Один поставщик сохраняет ведущие позиции, поскольку конкурентам не хватает каналов сбыта."],["drain","истощать; утечка","Constant overtime can drain employees of energy and motivation.","Постоянные переработки могут лишить сотрудников сил и желания работать."],["duration","продолжительность","The total duration of the course depends on each learner's progress.","Общая продолжительность курса зависит от индивидуального прогресса каждого учащегося."],["dynamic","динамичный; система взаимодействий","The relationship between prices and demand is constantly changing and dynamic.","Взаимосвязь между ценами и спросом постоянно меняется и остаётся динамичной."],["elaborate","подробный; разрабатывать","The minister refused to elaborate on the details of the agreement.","Министр отказался подробнее рассказывать о деталях достигнутого соглашения."],["eliminate","устранять","The redesign should eliminate unnecessary steps from the registration process.","Новая версия должна убрать лишние этапы из процесса регистрации пользователей."],["embark","приступать; отправляться","The research team will embark on a long-term study next month.","В следующем месяце исследовательская группа приступит к долгосрочному научному проекту."],["emerge","появляться","New opportunities may emerge as the market becomes more competitive.","По мере усиления конкуренции на рынке могут появиться новые возможности."],["emphasis","акцент; подчёркивание","The revised strategy places greater emphasis on customer experience.","В обновлённой стратегии особое внимание уделяется качеству обслуживания клиентов."],["encounter","сталкиваться; встреча","Small businesses often encounter difficulties when entering foreign markets.","Малые предприятия часто сталкиваются с трудностями при выходе на зарубежные рынки."],["ensure","обеспечивать","The manager introduced additional checks to ensure accurate reporting.","Руководитель ввёл дополнительные проверки, чтобы обеспечить точность отчётности."],["erode","размывать; подрывать","Repeated delays can erode trust between business partners.","Постоянные задержки могут постепенно подорвать доверие между деловыми партнёрами."],["error-prone","склонный к ошибкам","The old spreadsheet is error-prone because several formulas are entered manually.","Старая таблица часто приводит к ошибкам, поскольку формулы вводятся вручную."],["essential","необходимый; основной","Clear communication is essential when teams work across different time zones.","Чёткое общение необходимо, когда команды работают в разных часовых поясах."],["evaluate","оценивать","The panel will evaluate each application against the published criteria.","Комиссия оценит каждую заявку в соответствии с опубликованными критериями отбора."],["evident","очевидный","It became evident that the original schedule was too ambitious.","Стало очевидно, что первоначальный график был слишком напряжённым."],["evolve","развиваться","The service will evolve as customer expectations and technology change.","Сервис будет развиваться по мере изменения ожиданий клиентов и технологий."],["execute","выполнять; исполнять","The contractor must execute the agreement before work can begin.","Подрядчик должен подписать соглашение до начала выполнения работ."],["exhibit","демонстрировать","The latest figures exhibit a clear improvement in customer satisfaction.","Последние показатели демонстрируют заметное повышение удовлетворённости клиентов."],["expand","расширять","The retailer hopes to expand its operations into neighbouring countries.","Розничная сеть надеется расширить свою деятельность на соседние страны."],["exploit","использовать; эксплуатировать","Some firms exploit gaps in regulation to avoid paying their fair share.","Некоторые компании используют пробелы в законодательстве, чтобы уклоняться от справедливых выплат."],["genuine","подлинный; искренний","The charity provides genuine support rather than short-term publicity.","Благотворительная организация оказывает реальную помощь, а не занимается краткосрочной рекламой."],["grant","предоставлять; грант","The foundation agreed to grant funding to three independent research teams.","Фонд согласился предоставить финансирование трём независимым исследовательским группам."],["highlight","подчёркивать; выделять","The report will highlight the main risks and recommend practical solutions.","В отчёте будут выделены основные риски и предложены практические решения."],["identical","идентичный","The two devices look identical, but their internal components differ.","Эти два устройства выглядят одинаково, однако их внутренние компоненты различаются."],["imply","подразумевать","A higher price does not necessarily imply better quality.","Более высокая цена вовсе не обязательно означает более высокое качество."],["incidence","частота случаев","The study found a lower incidence of illness among vaccinated participants.","Исследование выявило меньшую частоту заболеваний среди участников, получивших вакцинацию."],["initial","первоначальный","The initial estimate did not include the cost of technical support.","Первоначальная оценка не учитывала расходы на техническую поддержку пользователей."],["integral","неотъемлемый","Data analysis has become an integral part of the decision-making process.","Анализ данных стал неотъемлемой частью процесса принятия управленческих решений."],["intense","интенсивный","The negotiations became intense as the deadline approached.","По мере приближения срока завершения переговоры становились всё напряжённее."],["invoke","вызывать; ссылаться","The company may invoke this clause if the supplier misses the deadline.","Компания может сослаться на этот пункт, если поставщик нарушит установленный срок."],["likewise","аналогично","The first department reduced costs, and the second did likewise.","Первый отдел сократил расходы, и второй поступил точно таким же образом."],["neglect","пренебрегать","Managers should not neglect staff training during periods of rapid growth.","В периоды быстрого роста руководителям не следует пренебрегать обучением персонала."],["neutral","нейтральный","An independent mediator helped both sides remain neutral during discussions.","Независимый посредник помог обеим сторонам сохранять нейтральную позицию во время переговоров."],["notable","заметный; примечательный","There has been a notable improvement in the reliability of the service.","За последнее время надёжность сервиса заметно повысилась."],["notion","понятие","The notion that success depends only on talent is misleading.","Представление о том, что успех зависит только от таланта, вводит в заблуждение."],["obtain","получать","Applicants must obtain written permission before accessing the archive.","Кандидаты должны получить письменное разрешение перед доступом к архиву."],["orient","ориентировать","The introductory session will orient new employees to company procedures.","Вводное занятие поможет новым сотрудникам разобраться в рабочих процедурах компании."],["overlap","перекрываться","The two research projects overlap in several important areas.","Эти два исследовательских проекта пересекаются по нескольким важным направлениям."],["portion","часть; доля","A significant portion of the budget is reserved for maintenance.","Значительная часть бюджета зарезервирована для технического обслуживания оборудования."],["prohibit","запрещать","The new regulations prohibit companies from sharing customer passwords.","Новые правила запрещают компаниям передавать пароли своих клиентов третьим лицам."],["promote","способствовать; продвигать","The campaign aims to promote healthier habits among young adults.","Кампания направлена на популяризацию более здоровых привычек среди молодых взрослых."],["qualitative","качественный","The researchers conducted qualitative interviews to understand participants' experiences.","Исследователи провели качественные интервью, чтобы понять опыт участников проекта."],["quantify","количественно оценивать","The report attempts to quantify the financial impact of the disruption.","В отчёте предпринята попытка количественно оценить финансовые последствия сбоя."],["radical","радикальный; коренной","The board approved radical changes to the company's management structure.","Совет директоров одобрил коренные изменения в структуре управления компанией."],["random","случайный","Participants were assigned to random groups to avoid selection bias.","Участников распределили по случайным группам, чтобы избежать систематической ошибки отбора."],["range","диапазон","The survey covers a wide range of issues affecting urban transport.","Опрос охватывает широкий круг вопросов, связанных с городским транспортом."],["ratio","соотношение","The ratio of full-time staff to temporary workers has changed.","Соотношение штатных сотрудников и временных работников изменилось за последний год."],["regime","режим; система","The country introduced a new tax regime for small enterprises.","В стране ввели новый налоговый режим для малых предприятий."],["reject","отвергать","The committee may reject applications that fail to meet the requirements.","Комиссия может отклонить заявки, которые не соответствуют установленным требованиям."],["relate","связывать; относиться","The findings relate directly to the questions raised in the original study.","Полученные результаты напрямую связаны с вопросами первоначального исследования."],["rely","полагаться","Many remote teams rely on shared documents to coordinate their work.","Многие удалённые команды полагаются на общие документы для координации работы."],["remove","удалять","The update will remove outdated records without affecting active accounts.","Обновление удалит устаревшие записи, не затрагивая действующие учётные записи."],["render","делать; представлять","A lack of reliable data may render the forecast useless.","Недостаток надёжных данных может сделать этот прогноз совершенно бесполезным."],["renew","обновлять","Both parties agreed to renew the contract for another two years.","Обе стороны согласились продлить договор ещё на два года."],["resemble","напоминать","The revised proposal does not resemble the version submitted last year.","Обновлённое предложение совсем не похоже на версию, представленную в прошлом году."],["restore","восстанавливать","The technicians worked overnight to restore access to the database.","Технические специалисты всю ночь восстанавливали доступ к базе данных."],["restrict","ограничивать","The policy will restrict access to sensitive information.","Новая политика ограничит доступ к конфиденциальной информации внутри организации."],["retail","розничная торговля","Online retail has changed how customers compare prices and products.","Интернет-торговля изменила способы сравнения цен и выбора товаров покупателями."],["retrieve","извлекать; получать обратно","The system can retrieve archived documents within a few seconds.","Система может извлечь архивные документы всего за несколько секунд."],["reverse","обращать; обратный","The central bank may reverse its decision if inflation continues to fall.","Центральный банк может отменить своё решение, если инфляция продолжит снижаться."],["robust","надёжный; устойчивый","The company needs a robust backup system to protect critical records.","Компании необходима надёжная система резервного копирования для защиты важных данных."],["scope","область действия; масштаб","The project is outside the scope of the current agreement.","Этот проект не входит в сферу действия действующего соглашения."],["sole","единственный","She was the sole representative of the organisation at the conference.","Она была единственным представителем организации на этой международной конференции."],["somewhat","в некоторой степени","The revised estimate is somewhat higher than the original forecast.","Обновлённая оценка оказалась несколько выше первоначального прогноза расходов."],["underlying","лежащий в основе","The investigation focused on the underlying causes of repeated failures.","Расследование было сосредоточено на глубинных причинах повторяющихся технических сбоев."],["abrupt","резкий; внезапный","An abrupt change in temperature damaged several delicate instruments.","Резкое изменение температуры повредило несколько чувствительных приборов."],["absorb","поглощать; усваивать","Young plants absorb nutrients from the soil through their roots.","Молодые растения поглощают питательные вещества из почвы через корни."],["abstract","абстрактный; отвлечённый","The course explains abstract concepts through practical everyday examples.","Курс объясняет абстрактные понятия с помощью практических повседневных примеров."],["acclaim","признание; восторженно отзыватьcя","The documentary received international acclaim for its careful research.","Документальный фильм получил международное признание за тщательное исследование."],["accord","соглашение; соответствовать","The final decision was made in accord with the published rules.","Окончательное решение было принято в соответствии с опубликованными правилами."],["accustomed","привыкший","New employees quickly become accustomed to the flexible working arrangements.","Новые сотрудники быстро привыкают к гибкому графику работы."],["adhere","придерживаться; соблюдать","All contractors must adhere to the safety standards on site.","Все подрядчики обязаны соблюдать стандарты безопасности на объекте."],["adjourn","откладывать заседание","The chair decided to adjourn the meeting until further evidence arrived.","Председатель решил отложить заседание до поступления дополнительных доказательств."],["administer","управлять; проводить","A separate team will administer the programme across all participating regions.","Отдельная команда будет управлять программой во всех участвующих регионах."],["adverse","неблагоприятный","The project continued despite adverse weather and unexpected transport delays.","Проект продолжался несмотря на неблагоприятную погоду и неожиданные задержки транспорта."],["affordable","доступный по цене","The council plans to provide more affordable housing near public transport.","Совет планирует построить больше доступного жилья рядом с общественным транспортом."],["albeit","хотя; пусть и","The revised proposal is promising, albeit more expensive than expected.","Пересмотренное предложение перспективно, хотя и дороже ожидаемого."],["alert","предупреждать; бдительный","The monitoring system will alert staff whenever pressure exceeds safe limits.","Система мониторинга предупредит персонал, когда давление превысит безопасные пределы."],["align","согласовывать; выравнивать","The department revised its priorities to align them with national objectives.","Отдел пересмотрел приоритеты, чтобы согласовать их с национальными целями."],["alteration","изменение; переделка","Any alteration to the original design requires written approval from the client.","Любое изменение первоначального проекта требует письменного одобрения заказчика."],["ample","достаточный; обильный","The researchers collected ample evidence before presenting their final conclusions.","Исследователи собрали достаточно доказательств перед представлением окончательных выводов."],["analytical","аналитический","The position requires strong analytical skills and careful attention to detail.","Эта должность требует развитых аналитических навыков и внимательности к деталям."],["appendix","приложение; аппендикс","The technical definitions are provided in the appendix at the end.","Технические определения приведены в приложении в конце документа."],["applaud","аплодировать; одобрять","Residents applauded the decision to preserve the historic public garden.","Жители одобрили решение сохранить исторический общественный сад."],["appraisal","оценка; аттестация","The annual appraisal gives employees an opportunity to discuss their progress.","Ежегодная аттестация даёт сотрудникам возможность обсудить свои успехи."],["assemble","собирать; монтировать","Technicians will assemble the equipment after the laboratory renovation is complete.","Техники соберут оборудование после завершения ремонта лаборатории."],["assertion","утверждение; заявление","The report challenges the assertion that costs have remained unchanged.","Отчёт ставит под сомнение утверждение, что расходы остались неизменными."],["assign","назначать; поручать","The supervisor will assign each applicant a reviewer with relevant experience.","Руководитель назначит каждому заявителю проверяющего с соответствующим опытом."],["awkward","неловкий; неудобный","The revised timetable created an awkward gap between two essential sessions.","Обновлённое расписание создало неудобный промежуток между двумя важными занятиями."],["blunt","прямолинейный; тупой","Her blunt response surprised colleagues who expected a more diplomatic explanation.","Её прямолинейный ответ удивил коллег, ожидавших более дипломатичного объяснения."],["briefing","инструктаж; краткий доклад","The project manager delivered a detailed briefing before fieldwork began.","Руководитель проекта провёл подробный инструктаж перед началом полевых работ."],["broaden","расширять","The exchange programme aims to broaden students' understanding of other cultures.","Программа обмена направлена на расширение понимания студентами других культур."],["underfunded","недостаточно финансируемый","The local shelter remains underfunded despite rising demand for emergency accommodation.","Местный приют получает недостаточно средств, хотя потребность в экстренном размещении растёт."],["circulate","распространять; циркулировать","Please circulate the updated schedule among all members of the committee.","Пожалуйста, разошлите обновлённое расписание всем членам комитета."],["commence","начинать","Construction is expected to commence once the environmental review is finished.","Ожидается, что строительство начнётся после завершения экологической экспертизы."],["component","компонент; составная часть","Trust is an essential component of any effective working relationship.","Доверие является важной составляющей любых эффективных рабочих отношений."],["conclude","заключать; делать вывод","The investigators concluded that the failure resulted from several minor errors.","Следователи пришли к выводу, что сбой возник из-за нескольких небольших ошибок."],["concrete","конкретный; бетон","The committee requested concrete proposals rather than broad statements of intent.","Комитет запросил конкретные предложения вместо общих заявлений о намерениях."],["confidential","конфиденциальный","All confidential documents must remain within the secure project workspace.","Все конфиденциальные документы должны оставаться в защищённом рабочем пространстве проекта."],["consecutive","последовательный; подряд","The region experienced three consecutive months of unusually heavy rainfall.","В регионе три месяца подряд наблюдались необычно сильные осадки."],["considerable","значительный","The renovation required considerable investment but reduced long-term maintenance costs.","Ремонт потребовал значительных вложений, но снизил долгосрочные расходы на обслуживание."],["correspond","соответствовать; переписываться","The figures in the summary correspond with those in the original records.","Показатели в сводке соответствуют данным исходных документов."],["curb","сдерживать; ограничивать","New measures are intended to curb unnecessary spending across public agencies.","Новые меры призваны ограничить ненужные расходы государственных учреждений."],["customary","обычный; общепринятый","It is customary to provide written notice before changing contractual terms.","Перед изменением условий договора принято направлять письменное уведомление."],["defect","дефект; недостаток","The inspection revealed a structural defect that required immediate attention.","Проверка выявила конструктивный дефект, требующий немедленного внимания."],["alleviate","облегчать; смягчать","The new subsidy should alleviate financial pressure on households with low incomes.","Новая субсидия должна облегчить финансовое положение семей с низкими доходами."],["catalyst","катализатор; стимул","The transport project became a catalyst for wider investment in the surrounding area.","Транспортный проект стал стимулом для более широких инвестиций в окружающий район."],["chronological","хронологический","The documents were arranged in chronological order to make the sequence of events clear.","Документы расположили в хронологическом порядке, чтобы прояснить последовательность событий."],["compulsory","обязательный","Compulsory training ensures that every employee understands the updated safety rules.","Обязательное обучение гарантирует, что каждый сотрудник понимает обновлённые правила безопасности."],["contaminate","загрязнять","Industrial chemicals can contaminate groundwater if storage facilities are not properly maintained.","Промышленные химикаты могут загрязнить грунтовые воды при ненадлежащем обслуживании хранилищ."],["decisive","решающий; решительный","Her decisive response prevented a minor disagreement from delaying the entire project.","Её решительная реакция не позволила небольшому разногласию задержать весь проект."],["discard","выбрасывать; отказываться","The laboratory must discard samples that have been stored outside the required temperature range.","Лаборатория должна утилизировать образцы, хранившиеся вне допустимого температурного диапазона."],["disguise","маскировать; маскировка","The company tried to disguise the additional fee as a standard administrative charge.","Компания попыталась замаскировать дополнительную плату под обычный административный сбор."],["disperse","рассеивать(ся); разгонять","The crowd began to disperse after organisers announced that the event had been cancelled.","Толпа начала расходиться после объявления организаторов об отмене мероприятия."],["eligible","имеющий право; подходящий","Only residents who meet the income requirements are eligible for the housing support scheme.","Право на жилищную поддержку имеют только жители, соответствующие требованиям по доходу."],["exaggerate","преувеличивать","The advertisement exaggerates the benefits and does not mention the product's limitations.","Реклама преувеличивает преимущества и не упоминает ограничения продукта."],["exhaust","исчерпывать; изнурять","The investigation could exhaust the available budget unless its scope is carefully controlled.","Расследование может исчерпать доступный бюджет, если тщательно не контролировать его объём."],["gradual","постепенный","A gradual introduction of the new system will give staff time to adapt to the changes.","Постепенное внедрение новой системы даст сотрудникам время привыкнуть к изменениям."],["hostile","враждебный; недружелюбный","The proposal received a hostile response from residents who had not been consulted.","Предложение вызвало враждебную реакцию жителей, с которыми не проводили консультаций."],["immense","огромный; необъятный","The archive contains an immense collection of photographs documenting the city's history.","В архиве хранится огромная коллекция фотографий, документирующих историю города."],["intermediate","средний; промежуточный","The course offers an intermediate module for learners who already understand basic grammar.","Курс предлагает модуль среднего уровня для учащихся, уже освоивших базовую грамматику."],["isolate","изолировать; выделять","Scientists isolated the compound responsible for the unusual colour of the sample.","Учёные выделили соединение, отвечающее за необычный цвет образца."],["lengthy","длительный; пространный","The lengthy approval process delayed construction even though the design was ready.","Длительный процесс согласования задержал строительство, хотя проект был готов."],["literal","буквальный","A literal translation may sound unnatural when an expression has a different cultural meaning.","Буквальный перевод может звучать неестественно, если выражение имеет другое культурное значение."],["moderate","умеренный; сдерживать","The committee expects moderate growth rather than a rapid expansion of public spending.","Комитет ожидает умеренного роста, а не быстрого увеличения государственных расходов."],["notify","уведомлять","The provider must notify customers about planned interruptions at least two days in advance.","Поставщик обязан уведомлять клиентов о плановых перерывах как минимум за два дня."],["obscure","неясный; малоизвестный","The instructions used obscure technical terms that made the process difficult to follow.","В инструкции использовались непонятные технические термины, из-за которых было трудно следовать процедуре."],["persistent","настойчивый; постоянный","Persistent complaints prompted the council to review the quality of its waste collection service.","Постоянные жалобы побудили совет пересмотреть качество услуги по вывозу отходов."],["prompt","побуждать; незамедлительный","The incident prompted the company to introduce additional checks before releasing updates.","Этот инцидент побудил компанию ввести дополнительные проверки перед выпуском обновлений."],["prosperous","процветающий; состоятельный","The once prosperous industrial town is now investing in tourism and cultural projects.","Некогда процветающий промышленный город теперь инвестирует в туризм и культурные проекты."],["remarkable","замечательный; выдающийся","The team made remarkable progress despite having limited time and financial resources.","Команда добилась впечатляющего прогресса, несмотря на нехватку времени и финансовых ресурсов."],["resentment","негодование; обида","A lack of transparency created resentment among employees who felt excluded from decisions.","Недостаток прозрачности вызвал недовольство сотрудников, считавших себя отстранёнными от принятия решений."],["severe","серьёзный; суровый","The region experienced severe flooding after several days of unusually heavy rain.","После нескольких дней необычно сильных дождей в регионе произошло серьёзное наводнение."],["straightforward","простой; понятный","The application process is straightforward if all required documents are prepared in advance.","Процесс подачи заявления прост, если заранее подготовить все необходимые документы."],["tolerate","терпеть; допускать","The organisation will not tolerate discrimination or harassment in the workplace.","Организация не будет терпеть дискриминацию или домогательства на рабочем месте."],["transparent","прозрачный; открытый","A transparent selection process helps applicants understand how the final decision was reached.","Прозрачный процесс отбора помогает кандидатам понять, как было принято окончательное решение."],["voluntary","добровольный","Participation in the community survey is voluntary and responses will remain confidential.","Участие в общественном опросе добровольное, а ответы останутся конфиденциальными."],["vulnerable","уязвимый","The programme provides additional assistance to vulnerable households during the winter months.","В зимние месяцы программа оказывает дополнительную помощь уязвимым домохозяйствам."],["worthwhile","стоящий; целесообразный","The training requires considerable effort, but the long-term benefits make it worthwhile.","Обучение требует значительных усилий, но долгосрочные преимущества оправдывают затраты."],["advantageous","выгодный; благоприятный","The revised contract offers more advantageous terms for small independent suppliers.","Пересмотренный договор предлагает более выгодные условия для небольших независимых поставщиков."],["inadequate","недостаточный; неудовлетворительный","The inspection found that the building had inadequate emergency exits for its capacity.","Проверка показала, что в здании недостаточно аварийных выходов для его вместимости."],["inconsistent","непоследовательный; противоречивый","The figures were inconsistent with earlier reports and required independent verification.","Цифры противоречили предыдущим отчётам и требовали независимой проверки."],["overlook","не замечать; упускать","It is easy to overlook hidden costs when comparing two services with different pricing models.","При сравнении двух услуг с разными тарифами легко упустить скрытые расходы."],["redundant","избыточный; ненужный","The software removes redundant steps from the process and reduces the chance of human error.","Программа устраняет лишние этапы процесса и снижает вероятность человеческой ошибки."],["resilient","устойчивый; способный быстро восстановиться","A resilient supply network can continue operating when one transport route becomes unavailable.","Устойчивая сеть поставок может продолжать работу, когда один транспортный маршрут становится недоступным."],["restrictive","ограничительный","Some employees considered the new attendance policy unnecessarily restrictive.","Некоторые сотрудники сочли новую политику посещаемости неоправданно ограничительной."],["similarly","аналогично; подобным образом","The northern branch improved its results, and the southern branch performed similarly.","Северный филиал улучшил результаты, и южный филиал показал аналогичную динамику."],["unrelated","не связанный","The review found that the two incidents were unrelated and required separate responses.","Проверка показала, что два инцидента не связаны между собой и требуют отдельных мер."],["withdrawn","замкнутый; отозванный","After the criticism, the normally confident speaker became noticeably withdrawn.","После критики обычно уверенный выступающий заметно замкнулся."],["abate","ослабевать; уменьшаться","The new measures helped abate public concern about water quality.","Новые меры помогли ослабить общественную обеспокоенность качеством воды."],["aberration","отклонение; аномалия","Researchers treated the unusual result as an aberration rather than a new trend.","Исследователи сочли необычный результат отклонением, а не новой тенденцией."],["abide","соблюдать; придерживаться","All contractors must abide by the safety rules throughout the project.","Все подрядчики должны соблюдать правила безопасности на протяжении всего проекта."],["abject","крайний; ужасный; безнадёжный","The report described abject poverty in several remote rural communities.","В отчёте описывалась крайняя бедность в нескольких отдалённых сельских общинах."],["abrasion","ссадина; поверхностное повреждение","The doctor cleaned a minor abrasion and covered it with a sterile dressing.","Врач обработал небольшую ссадину и закрыл её стерильной повязкой."],["absenteeism","прогулы; частое отсутствие","The manager investigated rising absenteeism after the company changed its shift system.","Руководитель изучил рост числа прогулов после изменения графика смен."],["abstain","воздерживаться","Several committee members chose to abstain because they lacked sufficient information.","Несколько членов комитета решили воздержаться из-за недостатка информации."],["accolade","награда; высокая похвала","The research team received an international accolade for its public health work.","Исследовательская группа получила международную награду за работу в области общественного здравоохранения."],["accredit","официально признавать; аккредитовать","The agency will accredit institutions that meet the updated educational standards.","Агентство аккредитует учреждения, соответствующие обновлённым образовательным стандартам."],["accrue","накапливаться; начисляться","Interest will accrue monthly until the outstanding balance has been repaid.","Проценты будут начисляться ежемесячно до полного погашения задолженности."],["adept","искусный; умелый","She is adept at explaining complex financial issues to non-specialists.","Она умело объясняет сложные финансовые вопросы людям без специальной подготовки."],["adhesion","сцепление; приверженность","Strong adhesion between the coating and surface prevents early damage.","Прочное сцепление покрытия с поверхностью предотвращает преждевременные повреждения."],["adjunct","дополнение; дополнительный элемент","Online exercises serve as an adjunct to the university's classroom teaching.","Онлайн-упражнения служат дополнением к аудиторному обучению в университете."],["admonish","делать выговор; предостерегать","The supervisor had to admonish staff who repeatedly ignored security procedures.","Руководителю пришлось сделать выговор сотрудникам, постоянно игнорировавшим правила безопасности."],["affluent","состоятельный; обеспеченный","The affluent district has excellent transport links but very expensive housing.","В обеспеченном районе хорошее транспортное сообщение, но очень дорогое жильё."],["allot","выделять; распределять","The committee will allot additional funding to projects with measurable results.","Комитет выделит дополнительное финансирование проектам с измеримыми результатами."],["altercation","ссора; словесная перепалка","A brief altercation between passengers delayed the train at the station.","Краткая ссора между пассажирами задержала поезд на станции."],["altruistic","альтруистический; бескорыстный","Her altruistic decision helped families who could not afford medical treatment.","Её бескорыстное решение помогло семьям, не имевшим возможности оплатить лечение."],["ambivalent","испытывающий противоречивые чувства","Residents remain ambivalent about the redevelopment despite its promised benefits.","Жители по-прежнему относятся к реконструкции неоднозначно, несмотря на обещанные преимущества."],["amplify","усиливать; расширять","Social media can amplify inaccurate claims before journalists verify the facts.","Социальные сети могут усиливать распространение неточных утверждений до проверки фактов журналистами."],["anonymous","анонимный","An anonymous donor funded the programme without requesting public recognition.","Анонимный жертвователь профинансировал программу, не требуя публичного признания."],["antagonize","вызывать неприязнь; провоцировать","The negotiator avoided personal criticism that might antagonize the other delegation.","Переговорщик избегал личной критики, которая могла настроить против него другую делегацию."],["anthropology","антропология","Anthropology examines how communities develop customs, beliefs, and social institutions.","Антропология изучает, как сообщества формируют обычаи, убеждения и общественные институты."],["apprehend","понимать; осознавать","It took the new employees several weeks to apprehend the system's underlying logic.","Новым сотрудникам потребовалось несколько недель, чтобы понять внутреннюю логику системы."],["arduous","трудный; изнурительный","Completing the restoration was an arduous process requiring patience and specialist skills.","Завершение реставрации оказалось трудным процессом, требовавшим терпения и специальных навыков."],["ascertain","выяснять; устанавливать","Investigators must ascertain whether the missing documents were deliberately removed.","Следователи должны установить, были ли документы намеренно удалены."],["aspire","стремиться","Many graduates aspire to leadership roles after gaining practical experience.","Многие выпускники стремятся занять руководящие должности после получения практического опыта."],["assimilate","усваивать; адаптироваться","Students need time to assimilate unfamiliar concepts before applying them independently.","Студентам нужно время, чтобы усвоить незнакомые понятия перед самостоятельным применением."],["astute","проницательный; сообразительный","Her astute questions revealed weaknesses in the proposed business model.","Её проницательные вопросы выявили слабые места предложенной бизнес-модели."],["audacious","смелый; дерзкий","The company announced an audacious plan to transform regional public transport.","Компания объявила смелый план преобразования регионального общественного транспорта."],["augment","увеличивать; дополнять","The hospital will augment its existing services with a new diagnostic unit.","Больница дополнит существующие услуги новым диагностическим отделением."],["austere","строгий; аскетичный","The office has an austere design, with simple furniture and minimal decoration.","В офисе строгий дизайн, простая мебель и минимум украшений."],["avert","предотвращать; избегать","Early intervention helped avert a serious dispute between the two departments.","Раннее вмешательство помогло предотвратить серьёзный конфликт между двумя отделами."],["avid","заядлый; увлечённый","He is an avid reader who follows developments in science and economics.","Он увлечённый читатель, следящий за новостями науки и экономики."],["banal","банальный; избитый","The speaker replaced banal slogans with specific proposals supported by evidence.","Выступающий заменил банальные лозунги конкретными предложениями, подкреплёнными доказательствами."],["benevolent","доброжелательный; благотворительный","A benevolent foundation provides grants to disadvantaged students every year.","Благотворительный фонд ежегодно предоставляет гранты студентам из неблагополучных семей."],["bolster","укреплять; поддерживать","The latest figures should bolster confidence in the organisation's recovery plan.","Последние показатели должны укрепить доверие к плану восстановления организации."],["candid","откровенный; прямой","The director gave a candid assessment of the project's delays and risks.","Директор дал откровенную оценку задержкам и рискам проекта."],["compelling","убедительный; захватывающий","The report presents compelling evidence that the policy needs substantial revision.","В отчёте представлены убедительные доказательства необходимости серьёзного пересмотра политики."],["complementary","взаимодополняющий","The two studies offer complementary perspectives on the same economic problem.","Эти два исследования предлагают взаимодополняющие взгляды на одну экономическую проблему."],["conducive","способствующий; благоприятный","A quiet working environment is conducive to concentration and careful analysis.","Спокойная рабочая обстановка способствует концентрации и тщательному анализу."],["contradictory","противоречивый","The committee received contradictory accounts of how the decision was made.","Комитет получил противоречивые сведения о том, как было принято решение."],["convey","передавать; выражать","The diagram helps convey technical information to readers without specialist knowledge.","Схема помогает передать техническую информацию читателям без специальных знаний."],["depict","изображать; описывать","The documentary depicts how coastal communities adapt to rising sea levels.","Документальный фильм показывает, как прибрежные сообщества приспосабливаются к повышению уровня моря."],["deprivation","лишение; нужда","The study links childhood deprivation with poorer educational outcomes later in life.","Исследование связывает лишения в детстве с более низкими образовательными результатами во взрослом возрасте."],["diligent","старательный; добросовестный","A diligent review of the contract revealed several overlooked obligations.","Тщательная проверка договора выявила несколько обязательств, оставшихся без внимания."],["disruptive","нарушающий привычный порядок; деструктивный","Disruptive technologies can reshape industries faster than established firms expect.","Прорывные технологии могут менять отрасли быстрее, чем ожидают действующие компании."],["disseminate","распространять","Public agencies must disseminate accurate guidance before the new rules take effect.","Государственные учреждения должны распространить точные рекомендации до вступления новых правил в силу."],["doctrine","доктрина; учение","The legal doctrine has influenced court decisions for several decades.","Эта правовая доктрина влияла на судебные решения на протяжении нескольких десятилетий."],["dormant","неактивный; находящийся в состоянии покоя","The dormant account will be reviewed before any funds are transferred.","Неактивный счёт проверят до перевода каких-либо средств."],["dubious","сомнительный","The auditor questioned several dubious expenses listed in the annual report.","Аудитор поставил под сомнение несколько сомнительных расходов в годовом отчёте."],["elusive","трудноуловимый; неуловимый","A reliable solution remained elusive despite months of technical investigation.","Надёжное решение оставалось неуловимым, несмотря на месяцы технического расследования."],["entail","влечь за собой; подразумевать","The proposed merger would entail significant changes to staff responsibilities.","Предлагаемое слияние повлечёт за собой серьёзные изменения обязанностей сотрудников."],["epidemic","эпидемия; массовое распространение","Local authorities introduced new measures to control the seasonal epidemic.","Местные власти ввели новые меры для контроля сезонной эпидемии."],["eradicate","искоренять; ликвидировать","The campaign aims to eradicate unsafe practices across the entire supply chain.","Кампания направлена на искоренение небезопасных практик во всей цепочке поставок."],["exacerbate","усугублять","Poor communication may exacerbate tensions during an already difficult negotiation.","Плохая коммуникация может усугубить напряжённость во время и без того сложных переговоров."],["exemplary","образцовый","The organisation received recognition for its exemplary approach to data protection.","Организация получила признание за образцовый подход к защите данных."],["exempt","освобождённый; освобождать","Small charities may be exempt from certain reporting requirements under the regulation.","Небольшие благотворительные организации могут быть освобождены от некоторых требований отчётности."],["exert","прилагать; оказывать","The central bank may exert considerable influence over borrowing costs.","Центральный банк может оказывать значительное влияние на стоимость заимствований."],["futile","бесполезный; тщетный","Further attempts to repair the outdated system proved completely futile.","Дальнейшие попытки починить устаревшую систему оказались совершенно бесполезными."],["hamper","затруднять; мешать","A shortage of reliable data could hamper the investigation considerably.","Нехватка достоверных данных может существенно затруднить расследование."],["holistic","комплексный; целостный","The programme takes a holistic approach to education, health, and employment.","Программа использует комплексный подход к образованию, здравоохранению и занятости."],["imminent","неминуемый; предстоящий","Officials issued a warning because severe flooding appeared imminent.","Власти выпустили предупреждение, поскольку серьёзное наводнение казалось неминуемым."],["inclusive","инклюзивный; учитывающий всех","The city wants to create a more inclusive public transport system.","Город стремится создать более инклюзивную систему общественного транспорта."],["incompatible","несовместимый","The software versions are incompatible, so the files cannot be imported directly.","Версии программного обеспечения несовместимы, поэтому файлы нельзя импортировать напрямую."],["intuitive","интуитивно понятный","The redesigned interface is more intuitive for people using mobile devices.","Обновлённый интерфейс стал понятнее для людей, пользующихся мобильными устройствами."],["irrelevant","не имеющий отношения; несущественный","The lawyer asked the witness to avoid irrelevant details during questioning.","Юрист попросил свидетеля избегать несущественных подробностей во время допроса."],["magnitude","масштаб; величина","Researchers underestimated the magnitude of the economic changes initially.","Исследователи изначально недооценили масштаб экономических изменений."],["modest","скромный; умеренный","The proposal requires a modest investment but could produce lasting benefits.","Предложение требует умеренных вложений, но может принести долгосрочную пользу."],["paradigm","парадигма; модель","Remote work has created a new paradigm for managing international teams.","Удалённая работа создала новую модель управления международными командами."],["prevalent","широко распространённый","This practice remains prevalent in industries with complex subcontracting arrangements.","Эта практика остаётся распространённой в отраслях со сложной системой субподряда."],["profound","глубокий; значительный","The discovery had a profound effect on how scientists understood the disease.","Это открытие глубоко повлияло на понимание болезни учёными."],["prominent","видный; известный; заметный","A prominent economist criticised the proposal during the public hearing.","Известный экономист раскритиковал предложение во время публичных слушаний."],["prospective","потенциальный; будущий","Prospective tenants must provide references before signing the rental agreement.","Потенциальные арендаторы должны предоставить рекомендации перед подписанием договора аренды."],["renowned","известный; прославленный","The conference invited a renowned researcher to deliver the opening lecture.","Конференция пригласила известного исследователя прочитать вступительную лекцию."],["restrain","сдерживать; ограничивать","New regulations are intended to restrain excessive risk-taking by lenders.","Новые правила призваны сдерживать чрезмерное принятие рисков кредиторами."],["scarce","редкий; дефицитный","Clean drinking water becomes scarce during prolonged periods without rainfall.","Чистая питьевая вода становится дефицитной в периоды длительного отсутствия дождей."],["skeptical","скептически настроенный","Investors remained skeptical until the company published independently verified results.","Инвесторы оставались настроены скептически, пока компания не опубликовала независимо проверенные результаты."],["solely","исключительно; только","The decision should not be based solely on short-term financial performance.","Решение не должно основываться исключительно на краткосрочных финансовых результатах."],["sophisticated","сложный; продвинутый","The platform uses sophisticated methods to detect unusual account activity.","Платформа использует сложные методы обнаружения необычной активности учётных записей."],["substantial","значительный; существенный","The renovation requires substantial funding and careful coordination between departments.","Реконструкция требует значительного финансирования и тщательной координации между отделами."],["subtle","тонкий; едва заметный","The analyst identified subtle differences between the two sets of figures.","Аналитик выявил тонкие различия между двумя наборами показателей."],["suppress","подавлять; сдерживать","The authorities were criticised for attempting to suppress peaceful public debate.","Власти подверглись критике за попытку подавить мирную общественную дискуссию."],["tangible","осязаемый; реальный","The new strategy has produced tangible improvements in customer response times.","Новая стратегия привела к ощутимому улучшению времени ответа клиентам."],["thrive","процветать; успешно развиваться","Small businesses can thrive when local institutions provide predictable support.","Малый бизнес может успешно развиваться, когда местные учреждения оказывают предсказуемую поддержку."],["undermine","подрывать","Repeated delays could undermine public confidence in the entire programme.","Повторяющиеся задержки могут подорвать общественное доверие ко всей программе."],["unprecedented","беспрецедентный","The region experienced unprecedented demand for emergency accommodation last winter.","Прошлой зимой регион столкнулся с беспрецедентным спросом на временное жильё."],["viable","жизнеспособный; осуществимый","The team needs a financially viable alternative before the current contract ends.","Команде нужна финансово жизнеспособная альтернатива до окончания действующего договора."],["warrant","оправдывать; давать основание","The available evidence does not warrant such a strong conclusion.","Имеющиеся доказательства не дают оснований для столь категоричного вывода."],["cite","цитировать; ссылаться на","Applicants should cite relevant regulations when explaining their proposed approach.","Заявителям следует ссылаться на соответствующие нормы, объясняя предлагаемый подход."],["civil","гражданский; светский","The dispute was settled in a civil court rather than through arbitration.","Спор был урегулирован в гражданском суде, а не посредством арбитража."],["comply","соблюдать; соответствовать","Every supplier must comply with the updated environmental standards.","Каждый поставщик должен соблюдать обновлённые экологические стандарты."],["conceal","скрывать","The investigation found that managers had tried to conceal important information.","Расследование установило, что руководители пытались скрыть важную информацию."],["conflict","конфликт; противоречить","The new schedule may conflict with existing agreements between the departments.","Новый график может противоречить действующим соглашениям между отделами."],["consumption","потребление; расход","Household energy consumption usually rises during particularly cold months.","Потребление энергии домохозяйствами обычно возрастает в особенно холодные месяцы."],["context","контекст; обстоятельства","The figures are misleading unless readers consider the wider economic context.","Эти показатели вводят в заблуждение, если читатели не учитывают более широкий экономический контекст."],["convert","преобразовывать; конвертировать","The software can convert archived documents into searchable digital files.","Программа может преобразовывать архивные документы в файлы с возможностью поиска."],["core","основной; ключевой","Trust remains a core requirement for successful cooperation between public institutions.","Доверие остаётся ключевым условием успешного сотрудничества государственных учреждений."],["decline","снижаться; спад","Applications began to decline after the organisation changed its eligibility criteria.","Количество заявок начало снижаться после изменения критериев соответствия."],["define","определять; давать определение","The contract must clearly define each party's responsibilities and deadlines.","Договор должен чётко определять обязанности и сроки каждой стороны."],["detect","обнаруживать; выявлять","Modern sensors can detect small changes in air quality continuously.","Современные датчики способны непрерывно обнаруживать небольшие изменения качества воздуха."],["distinct","отличимый; отдельный","The researchers identified three distinct patterns in the survey responses.","Исследователи выявили три отчётливо различающиеся закономерности в ответах опроса."],["distribute","распределять; распространять","The agency will distribute emergency supplies according to local needs.","Агентство распределит предметы первой необходимости в соответствии с местными потребностями."],["domestic","внутренний; домашний","Domestic demand remained stable despite uncertainty in international markets.","Внутренний спрос оставался стабильным, несмотря на неопределённость на международных рынках."],["draft","проект; черновик","The legal team circulated a revised draft before the final consultation.","Юридическая команда распространила обновлённый проект перед заключительным обсуждением."],["economy","экономика; экономный режим","A stable economy depends on productive investment and predictable institutions.","Стабильная экономика зависит от продуктивных инвестиций и предсказуемых институтов."],["expose","раскрывать; подвергать воздействию","The audit may expose weaknesses that were overlooked during earlier reviews.","Аудит может выявить недостатки, упущенные во время предыдущих проверок."],["external","внешний; сторонний","An external consultant reviewed the procedures and recommended several improvements.","Внешний консультант проверил процедуры и рекомендовал несколько улучшений."],["federal","федеральный","Federal authorities introduced common standards for reporting public expenditure.","Федеральные власти ввели единые стандарты отчётности о государственных расходах."],["function","функционировать; функция","The committee will function independently and publish its findings every year.","Комитет будет работать независимо и ежегодно публиковать свои выводы."],["guarantee","гарантировать; гарантия","No contract can guarantee success without effective implementation and oversight.","Ни один договор не может гарантировать успех без эффективного внедрения и контроля."],["guideline","рекомендация; руководство","The guideline explains how organisations should handle confidential customer information.","В этой рекомендации объясняется, как организациям следует обращаться с конфиденциальными данными клиентов."],["identify","выявлять; определять","The review helped identify several causes of repeated administrative delays.","Проверка помогла выявить несколько причин повторяющихся административных задержек."],["ideology","идеология","The historian examined how political ideology influenced educational reforms.","Историк изучил, как политическая идеология повлияла на образовательные реформы."],["illustrate","иллюстрировать; показывать","These examples illustrate why transparent procedures matter in public procurement.","Эти примеры показывают, почему прозрачные процедуры важны в государственных закупках."],["impact","влияние; воздействовать","The assessment measures the long-term impact of the transport investment.","Оценка измеряет долгосрочное влияние инвестиций в транспортную инфраструктуру."],["impose","вводить; налагать","The regulator may impose additional conditions if the risks remain unresolved.","Регулятор может ввести дополнительные условия, если риски останутся нерешёнными."],["individual","отдельный человек; индивидуальный","Each individual application is assessed against the same published criteria.","Каждая отдельная заявка оценивается по одним и тем же опубликованным критериям."],["inspect","осматривать; проверять","Independent engineers will inspect the bridge before it reopens to traffic.","Независимые инженеры осмотрят мост перед его повторным открытием для движения."],["institute","учреждать; институт","The university plans to institute a formal review of research ethics.","Университет планирует ввести официальную проверку соблюдения исследовательской этики."],["interact","взаимодействовать","The new portal allows residents to interact directly with local services.","Новый портал позволяет жителям напрямую взаимодействовать с местными службами."],["internal","внутренний","An internal review identified gaps in the company's approval process.","Внутренняя проверка выявила пробелы в процессе согласования компании."],["interpret","толковать; интерпретировать","Different courts may interpret the same provision in different ways.","Разные суды могут по-разному толковать одно и то же положение."],["invest","инвестировать; вкладывать","The council decided to invest in energy efficiency across public buildings.","Совет решил инвестировать в повышение энергоэффективности общественных зданий."],["investigate","расследовать; изучать","Researchers will investigate whether the intervention improves long-term outcomes.","Исследователи изучат, улучшает ли это вмешательство долгосрочные результаты."],["labour","труд; рабочая сила","The report considers how labour shortages affect regional manufacturing.","В отчёте рассматривается, как нехватка рабочей силы влияет на региональное производство."],["lecture","лекция; читать лекцию","The professor delivered a lecture on ethics in modern financial markets.","Профессор прочитал лекцию об этике на современных финансовых рынках."],["legislate","принимать законы; законодательно регулировать","Parliament may legislate to improve consumer protection in digital markets.","Парламент может принять закон для усиления защиты потребителей на цифровых рынках."],["levy","взимать сбор; сбор","The municipality plans to levy a small charge on commercial waste collection.","Муниципалитет планирует взимать небольшой сбор за вывоз коммерческих отходов."],["liberal","либеральный; свободный","The reform introduced a more liberal approach to professional licensing.","Реформа ввела более либеральный подход к профессиональному лицензированию."],["locate","находить; размещать","The team used historical records to locate the source of the contamination.","Команда использовала исторические записи, чтобы найти источник загрязнения."],["logic","логика","The proposal follows a clear logic, although some assumptions remain uncertain.","Предложение построено логично, хотя некоторые предположения остаются неопределёнными."],["margin","разница; запас; маржа","The company increased its profit margin by reducing unnecessary operating costs.","Компания увеличила норму прибыли, сократив ненужные операционные расходы."],["mature","зрелый; развиваться","The market is beginning to mature as competition and consumer expectations increase.","Рынок начинает становиться зрелым по мере роста конкуренции и ожиданий потребителей."],["meanwhile","тем временем","The main team prepared the launch; meanwhile, auditors checked the supporting documents.","Основная команда готовила запуск; тем временем аудиторы проверяли подтверждающие документы."],["media","средства массовой информации; медиа","The media reported the findings before the full investigation was completed.","СМИ сообщили о результатах до завершения полного расследования."],["motive","мотив; побуждение","Investigators found no clear motive for the unauthorised transfer of funds.","Следователи не обнаружили ясного мотива для несанкционированного перевода средств."]];
function allVocab(){return themes.flatMap((t,ti)=>t[1].map((w,wi)=>({id:'v'+ti+'-'+wi,word:w[0],ru:w[1],example:w[2],exampleRu:w[3]||'',theme:t[0]}))).concat(extraVocab.map((w,wi)=>({id:'v-extra-'+wi,word:w[0],ru:w[1],example:w[2],exampleRu:w[3],theme:'Дополнительная лексика B2'})))}
if(window.FamilyEnglishWordRegistry)window.FamilyEnglishWordRegistry.registerLevel('b2',allVocab());
window.FamilyEnglishSRS?.importLegacy('b2',allVocab(),read(WORDS,{}));
function uniqueVocab(){return window.FamilyEnglishWordRegistry?.uniqueWords(allVocab())||allVocab();}
function vocabularyExamQuestions(count){const all=uniqueVocab();return shuffle(all).slice(0,count).map((word,index)=>{const wrong=shuffle([...new Set(all.filter(item=>item.word!==word.word).map(item=>item.ru))]).slice(0,2),options=shuffle([word.ru,...wrong]);return {id:'exam-v'+index,group:'Словарь',prompt:'Что означает слово “'+word.word+'”?',options,answer:word.ru,explain:word.word+' — '+word.ru+'. Пример: '+word.example+(word.exampleRu?' ('+word.exampleRu+')':'')};});}
function vocabQuestions(index){const all=allVocab(),items=themes[index][1];return shuffle(items).slice(0,5).map((w,n)=>{const wrong=shuffle([...new Set(all.filter(x=>x.ru!==w[1]).map(x=>x.ru))]).slice(0,2),opts=shuffle([w[1],...wrong]);return{id:'v'+index+'-'+n,prompt:'Что означает слово “'+w[0]+'”?',options:opts,answer:w[1],explain:w[0]+' — '+w[1]+'. Пример: '+w[2]+' ('+w[3]+')'};})}
function sourceQuestions(kind,index){if(kind==='grammar')return grammar[index].qs.map((q,n)=>({id:'g'+index+'-'+n,prompt:q[0],options:q[1],answer:q[2],explain:q[3]}));if(kind==='vocab')return vocabQuestions(index);if(kind==='reading')return readings[index].qs.map((q,n)=>({id:'r'+index+'-'+n,prompt:q[0],options:q[1],answer:q[2],explain:q[3],text:readings[index].text}));if(kind==='listening')return listening[index].qs.map((q,n)=>({id:'l'+index+'-'+n,prompt:q[0],options:q[1],answer:q[2],explain:q[3],lines:listening[index].lines}));if(kind==='speaking')return speaking[index].turns.map((q,n)=>({id:'s'+index+'-'+n,prompt:q[0],translation:q[1],options:q[2],answer:q[2][q[3]],explain:q[4]}));return[]}
function examBank(){const out=[];grammar.forEach((g,i)=>out.push({...sourceQuestions('grammar',i)[i%5],id:'exam-g'+i,group:'Грамматика'}));out.push(...vocabularyExamQuestions(10));readings.forEach((t,i)=>out.push({...sourceQuestions('reading',i)[i%5],id:'exam-r'+i,group:'Чтение'}));listening.forEach((t,i)=>out.push({...sourceQuestions('listening',i)[i%5],id:'exam-l'+i,group:'Аудирование'}));out.push({...sourceQuestions('grammar',0)[1],id:'exam-extra-fixed-1',group:'Грамматика'});out.push({...sourceQuestions('grammar',1)[2],id:'exam-extra-fixed-2',group:'Грамматика'});grammar.forEach((g,i)=>out.push({...sourceQuestions('grammar',i)[(i+2)%5],id:'exam-extra-'+i,group:'Грамматика'}));out.push({...sourceQuestions('grammar',2)[3],id:'exam-extra-fixed-3',group:'Грамматика'},{...sourceQuestions('grammar',3)[4],id:'exam-extra-fixed-4',group:'Грамматика'},{...sourceQuestions('grammar',4)[0],id:'exam-extra-fixed-5',group:'Грамматика'},{...sourceQuestions('grammar',5)[1],id:'exam-extra-fixed-6',group:'Грамматика'});return shuffle(out)}
function mistakes(){const v=read(MISTAKES,{items:[]});return Array.isArray(v.items)?v.items:[]}
function saveMistakes(items){write(MISTAKES,{items:items.slice(-200)});renderMistakes()}
function renderMistakes(){const n=mistakes().length,b=$('english-b2-review');if(b){b.textContent='Повторить ошибки ('+n+')';b.disabled=!n}const s=$('english-b2-review-status');if(s)s.textContent=n?'В очереди '+n+' заданий. Правильные ответы будут удаляться.':'Ошибок для повторения пока нет.'}
function remember(q){const a=mistakes().filter(x=>x.id!==q.id);a.push({...q,at:new Date().toISOString()});saveMistakes(a)}
function speak(text,rate=.88){if(!('speechSynthesis'in window))return;window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.lang='en-US';u.rate=rate;const vs=window.speechSynthesis.getVoices();u.voice=vs.find(v=>/^en-US/i.test(v.lang))||vs.find(v=>/^en/i.test(v.lang))||null;window.speechSynthesis.speak(u)}
function speakLines(lines){if(!('speechSynthesis'in window))return;window.speechSynthesis.cancel();let i=0;const next=()=>{if(i>=lines.length)return;const u=new SpeechSynthesisUtterance(lines[i][1]);u.lang='en-US';u.rate=.88;const vs=window.speechSynthesis.getVoices();u.voice=vs.find(v=>/^en/i.test(v.lang))||null;u.onend=()=>{i++;next()};window.speechSynthesis.speak(u)};next()}
function startQuiz(kind,index,review=false){if(kind==='exam'&&!unlocked()){render();return;}mode=review?'review':kind;active=index;questions=review?shuffle(mistakes()):kind==='exam'?examBank():sourceQuestions(kind,index);if(review&&!questions.length)return;qi=0;score=0;finished=false;passed=false;summaryShown=false;$('english-b2-stage').style.display='block';$('english-b2-stage').scrollIntoView({behavior:'smooth',block:'start'});$('english-b2-stage-title').textContent=review?'Повторение ошибок B2':kind==='exam'?'Итоговый экзамен B2':({grammar:'Грамматика',vocab:'Словарь',reading:'Чтение',listening:'Аудирование',speaking:'Говорение'}[kind]+' · '+(index+1));$('english-b2-stage-body').style.display='none';$('english-b2-stage-questions').style.display='block';renderQuestion()}
function renderQuestion(){if(qi>=questions.length){finishQuiz();return}recognition?.abort();recognition=null;current=questions[qi];finished=false;summaryShown=false;$('english-b2-stage-progress').textContent='Вопрос '+(qi+1)+' из '+questions.length+' · '+score+' верно';$('english-b2-stage-question').textContent=current.prompt;$('english-b2-stage-feedback').textContent='';const readBox=$('english-b2-stage-reading');readBox.style.display=current.text?'block':'none';readBox.textContent=current.text||'';const speakBtn=$('english-b2-stage-speak');speakBtn.style.display=mode==='speaking'?'inline-flex':'none';speakBtn.textContent='🔊 Прослушать реплику';speakBtn.onclick=()=>speak(current.prompt);const micBtn=$('english-b2-stage-mic');micBtn.style.display=mode==='speaking'?'inline-flex':'none';micBtn.disabled=false;$('english-b2-stage-options').replaceChildren();const audio=$('english-b2-stage-audio');audio.style.display=current.lines?'inline-flex':'none';if(current.lines)audio.onclick=()=>speakLines(current.lines);if(current.translation)$('english-b2-stage-translation').textContent=current.translation;else $('english-b2-stage-translation').textContent='';shuffle(current.options).forEach(opt=>{const b=document.createElement('button');b.type='button';b.className='secondary';b.textContent=opt;b.addEventListener('click',()=>answer(opt));$('english-b2-stage-options').append(b)});$('english-b2-stage-next').style.display='none';}
function answer(value){if(finished||!current)return;finished=true;const ok=value===current.answer;if(ok)score++;if(!ok)remember(current);else if(mode==='review')saveMistakes(mistakes().filter(x=>x.id!==current.id));$('english-b2-stage-options').querySelectorAll('button').forEach(b=>{b.disabled=true;if(b.textContent===current.answer)b.classList.add('success')});$('english-b2-stage-feedback').textContent=(ok?'Верно. ':'Правильный ответ: '+current.answer+'. ')+current.explain+(current.text?'\n\n'+current.text:'')+(current.lines?'\n\n'+current.lines.map(x=>x[0]+': '+x[1]).join('\n'):'');$('english-b2-stage-next').textContent=qi===questions.length-1?'Завершить':'Дальше';$('english-b2-stage-next').style.display='inline-flex';renderMistakes()}
function recordSpeaking(){const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){$('english-b2-stage-feedback').textContent='Распознавание речи недоступно в этом браузере. Можно произнести ответ самостоятельно.';return}try{recognition?.abort();recognition=new SR();recognition.lang='en-US';recognition.interimResults=false;recognition.maxAlternatives=1;$('english-b2-stage-mic').disabled=true;$('english-b2-stage-feedback').textContent='Слушаю… произнеси выбранный ответ.';recognition.onresult=e=>{$('english-b2-stage-feedback').textContent+=' Распознано: '+(e.results?.[0]?.[0]?.transcript||'');$('english-b2-stage-mic').disabled=false};recognition.onerror=e=>{$('english-b2-stage-feedback').textContent='Не удалось распознать речь ('+e.error+'). Можно попробовать ещё раз.';$('english-b2-stage-mic').disabled=false};recognition.onend=()=>{$('english-b2-stage-mic').disabled=false};recognition.start()}catch(e){$('english-b2-stage-mic').disabled=false;$('english-b2-stage-feedback').textContent='Микрофон недоступен. Можно произнести фразу без записи.'}}
function finishQuiz(){const pct=questions.length?Math.round(score/questions.length*100):0;passed=score>=Math.ceil(questions.length*.8);$('english-b2-stage-progress').textContent='Результат: '+score+' из '+questions.length+' ('+pct+'%)';$('english-b2-stage-question').textContent=mode==='review'?'Повторение завершено':mode==='exam'?'Экзамен B2': 'Занятие завершено';$('english-b2-stage-feedback').textContent=mode==='review'?'Верные ответы удалены из очереди, остальные можно повторить позже.':passed?'Зачёт! Блок отмечен как пройденный.':'Для зачёта нужно не менее 80%. Повтори тему и попробуй снова.';$('english-b2-stage-options').replaceChildren();$('english-b2-stage-next').textContent='К списку';$('english-b2-stage-next').style.display='inline-flex';finished=true;if(mode==='review'){}else if(mode==='exam'){const prior=read(EXAM,null),attempt={passed,score,total:questions.length,percent:pct,at:new Date().toISOString()},best=prior&&Number(prior.percent)>pct?prior:attempt,history=[...(Array.isArray(prior?.attempts)?prior.attempts:prior?.lastAttempt?[prior.lastAttempt]:[]),attempt].slice(-50);write(EXAM,{...best,passed:Boolean(best.passed||passed),lastAttempt:attempt,attempts:history,attemptCount:(Number(prior?.attemptCount)||history.length-1)+1});}else if(passed){const key=mode[0]+active;state.progress[key]={done:true,score,total:questions.length,at:new Date().toISOString()};persist()}else{const key=mode[0]+active;state.attempts[key]={score,total:questions.length,at:new Date().toISOString()};persist()}}
function persist(){write(KEY,state);window.dispatchEvent(new Event('family-english-progress'));render()}
function nextQuestion(){if(!finished)return;if(qi<questions.length-1){qi++;renderQuestion();return}if(!summaryShown){finishQuiz();summaryShown=true;return}if(mode==='review'||mode==='exam'||passed){$('english-b2-stage').style.display='none';render()}else startQuiz(mode,active)}
function renderList(id,items,kind){const box=$(id);if(!box)return;box.replaceChildren();items.forEach((item,i)=>{const key=kind[0]+i,done=!!state.progress[key]?.done,b=document.createElement('button');b.type='button';b.className=done?'success':'secondary';b.style.cssText='height:auto;min-height:44px;padding:9px;text-align:left;display:flex;justify-content:space-between;gap:8px;';const left=document.createElement('span'),right=document.createElement('small');left.textContent=(done?'✓ ':'')+(i+1)+'. '+item.title;right.textContent=done?'Пройдено':'Начать';b.append(left,right);b.addEventListener('click',()=>startQuiz(kind,i));box.append(b)})}
function renderSpeaking(){const box=$('english-b2-speaking-list');if(!box)return;box.replaceChildren();speaking.forEach((x,i)=>{const b=document.createElement('button');b.type='button';b.className=state.progress['s'+i]?.done?'success':'secondary';b.textContent=(state.progress['s'+i]?.done?'✓ ':'')+(i+1)+'. '+x.title+' · 5 реплик';b.addEventListener('click',()=>startQuiz('speaking',i));box.append(b)})}
function drafts(){return read(DRAFTS,{})}
function renderWriting(){const box=$('english-b2-writing-list');if(!box)return;box.replaceChildren();writing.forEach((x,i)=>{const b=document.createElement('button');b.type='button';b.className=state.progress['w'+i]?.done?'success':'secondary';b.textContent=(state.progress['w'+i]?.done?'✓ ':'')+(i+1)+'. '+x.title+' · '+x.min+'–'+x.max+' слов';b.addEventListener('click',()=>openWriting(i));box.append(b)})}
function openWriting(index){writeActive=index;const item=writing[index],all=drafts(),saved=all[index]||{text:'',checks:[]};writeDraft=saved.text||'';writeChecks=Array.isArray(saved.checks)?saved.checks:[];$('english-b2-writing-stage').style.display='block';$('english-b2-writing-title').textContent=item.title;$('english-b2-writing-prompt').textContent=item.prompt;$('english-b2-writing-range').textContent='Ориентир: '+item.min+'–'+item.max+' слов · Сейчас: '+wordCount(writeDraft);$('english-b2-writing-input').value=writeDraft;$('english-b2-writing-phrases').textContent='Полезные фразы: '+item.phrases.join(' · ');$('english-b2-writing-sample').style.display=wordCount(writeDraft)>=item.min?'block':'none';$('english-b2-writing-sample').textContent='Пример (откроется после собственного текста): '+item.sample;renderChecks();$('english-b2-writing-stage').scrollIntoView({behavior:'smooth',block:'start'})}
function wordCount(s){return(s.trim().match(/[\p{L}\p{N}'’-]+/gu)||[]).length}
function saveDraft(){if(writeActive<0)return;const all=drafts();all[writeActive]={text:writeDraft,checks:writeChecks};write(DRAFTS,all);const item=writing[writeActive];$('english-b2-writing-range').textContent='Ориентир: '+item.min+'–'+item.max+' слов · Сейчас: '+wordCount(writeDraft);$('english-b2-writing-sample').style.display=wordCount(writeDraft)>=item.min?'block':'none';$('english-b2-writing-sample').textContent='Пример: '+item.sample}
function renderChecks(){const box=$('english-b2-writing-checks');box.replaceChildren();writing[writeActive].criteria.forEach((label,i)=>{const row=document.createElement('label');row.style.cssText='display:flex;gap:8px;align-items:flex-start;font-size:12px;padding:5px 0;';const cb=document.createElement('input');cb.type='checkbox';cb.checked=writeChecks.includes(i);cb.addEventListener('change',()=>{writeChecks=cb.checked?[...writeChecks,i]:writeChecks.filter(x=>x!==i);saveDraft()});row.append(cb,document.createTextNode(label));box.append(row)})}
function completeWriting(){const item=writing[writeActive],words=wordCount(writeDraft);if(words<item.min||writeChecks.length!==item.criteria.length){$('english-b2-writing-status').textContent='Нужно написать минимум '+item.min+' слов и отметить все четыре пункта самопроверки.';return}state.progress['w'+writeActive]={done:true,words,at:new Date().toISOString()};persist();$('english-b2-writing-status').textContent='Черновик отмечен как выполненный. Это самопроверка, а не автоматическая оценка грамматики.'}
function closeWriting(){$('english-b2-writing-stage').style.display='none';writeActive=-1}
function reviewWords(){const all=allVocab(),data=read(WORDS,{}),due=window.FamilyEnglishSRS?.due(all)||all.filter(w=>!data[w.id]||Number(data[w.id].dueAt||0)<=Date.now());wordQueue=shuffle(due).slice(0,12);wordPos=0;renderWordCard()}
let wordQueue=[],wordPos=0;
function renderWordCard(){const box=$('english-b2-word-stage');if(!wordQueue.length||wordPos>=wordQueue.length){box.style.display='block';$('english-b2-word-card').textContent='Повторение завершено';$('english-b2-word-translation').textContent='На сегодня карточек больше нет.';$('english-b2-word-example').textContent='';return}const w=wordQueue[wordPos];box.style.display='block';$('english-b2-word-card').textContent=w.word;$('english-b2-word-translation').textContent='Вспомни значение, затем выбери «Знаю» или «Повторить».';$('english-b2-word-example').textContent='Тема: '+w.theme;$('english-b2-word-progress').textContent=(wordPos+1)+' из '+wordQueue.length}
function rateWord(know){const w=wordQueue[wordPos];if(!w)return;const data=read(WORDS,{}),old=data[w.id]||{step:0,attempts:0};const shared=window.FamilyEnglishSRS?.rate(w,know);if(shared){old.attempts=shared.attempts;old.step=shared.step;old.dueAt=shared.dueAt;}else{old.attempts++;old.step=know?Math.min(5,old.step+1):0;const days=know?[1,3,7,14,30][Math.max(0,old.step-1)]:0;old.dueAt=Date.now()+(know?days*86400000:10*60000);}data[w.id]=old;write(WORDS,data);$('english-b2-word-translation').textContent=w.ru;$('english-b2-word-example').textContent=w.example+(w.exampleRu?'\n'+w.exampleRu:'');wordPos++;setTimeout(renderWordCard,650)}
function render(){const ready=unlocked(),host=$('english-b2-content');if(!host)return;$('english-b2-lock').textContent=ready?'Экзамен B1 сдан. Можно начинать B2.':'B2 откроется после успешной сдачи экзамена B1.';host.style.display=ready?'block':'none';$('english-b2-progress').textContent='Пройдено: '+count()+' из '+total+' блоков';$('english-b2-percent').textContent=Math.round(count()/total*100)+'%';$('english-b2-bar').style.width=Math.round(count()/total*100)+'%';$('english-b2-exam-start').disabled=count()!==total;$('english-b2-exam-start').textContent=read(EXAM).passed?'Экзамен B2 сдан':count()===total?'Начать экзамен B2':'Пройди все 54 блока для допуска';$('english-b2-exam-result').textContent=read(EXAM).passed?'Экзамен B2 успешно сдан. Результат сохранён на устройстве.':'Для зачёта нужно не менее 80%.';renderList('english-b2-grammar-list',grammar,'grammar');renderList('english-b2-vocab-list',themes,'vocab');renderList('english-b2-reading-list',readings,'reading');renderList('english-b2-listening-list',listening,'listening');renderSpeaking();renderWriting();renderMistakes()}
$('english-b2-stage-next')?.addEventListener('click',nextQuestion);
$('english-b2-stage-close')?.addEventListener('click',()=>{$('english-b2-stage').style.display='none';recognition?.abort();if('speechSynthesis'in window)window.speechSynthesis.cancel()});
$('english-b2-stage-mic')?.addEventListener('click',recordSpeaking);
$('english-b2-exam-start')?.addEventListener('click',()=>startQuiz('exam',0));
$('english-b2-review')?.addEventListener('click',()=>startQuiz('review',0,true));
$('english-b2-writing-input')?.addEventListener('input',e=>{writeDraft=e.target.value;saveDraft()});
$('english-b2-writing-complete')?.addEventListener('click',completeWriting);
$('english-b2-word-review')?.addEventListener('click',reviewWords);
$('english-b2-word-know')?.addEventListener('click',()=>rateWord(true));
$('english-b2-word-repeat')?.addEventListener('click',()=>rateWord(false));
$('english-b2-writing-close')?.addEventListener('click',closeWriting);
document.addEventListener('DOMContentLoaded',render);window.addEventListener('family-english-progress',render);window.addEventListener('storage',render);window.addEventListener('beforeunload',()=>{recognition?.abort();window.speechSynthesis?.cancel()});render();
window.FamilyEnglishB2={ready:unlocked,progress:()=>({done:count(),total,examPassed:read(EXAM).passed===true&&Number(read(EXAM).percent)>=80}),refresh:render};
})();