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
 }],themes=[["Leadership & strategy",[["delegate","делегировать","The director decided to delegate routine tasks so that the team could focus on the launch.","Директор решил делегировать текущие задачи, чтобы команда могла сосредоточиться на запуске."],["vision","стратегическое видение","Her vision is to make the service accessible to every resident.","Её стратегическая цель — сделать услугу доступной каждому жителю."],["stakeholder","заинтересованная сторона","Each stakeholder was invited to comment before the final decision.","Каждую заинтересованную сторону пригласили высказаться до принятия окончательного решения."],["accountability","ответственность за результат","Clear accountability makes it easier to understand who is responsible for each result.","Чёткая ответственность за результат помогает понять, кто отвечает за каждый итог."],["consensus","согласие","After two hours of discussion, the board finally reached a consensus.","После двух часов обсуждения совет наконец пришёл к согласию."],["benchmark","ориентир","The previous year's figures provide a useful benchmark for measuring progress.","Показатели прошлого года служат полезным ориентиром для оценки прогресса."],["prioritise","расставлять приоритеты","We must prioritise urgent repairs before spending money on decoration.","Нам нужно расставить приоритеты и сначала выполнить срочный ремонт."],["oversee","руководить","A senior engineer will oversee the installation and check its safety.","Старший инженер будет руководить установкой и проверять её безопасность."],["initiative","инициатива","The new recycling initiative has already attracted support from local schools.","Новая инициатива по переработке отходов уже получила поддержку местных школ."],["sustainable","устойчивый","The company needs a sustainable plan rather than a quick temporary fix.","Компании нужен устойчивый план, а не быстрое временное решение."],["succession pipeline","кадровый резерв преемников","The firm built a succession pipeline for senior leadership roles.","Компания создала кадровый резерв для будущих руководителей."],["organisational resilience","устойчивость организации","Organisational resilience depends on adaptable teams.","Устойчивость организации зависит от способности команд адаптироваться."],["resource allocation","распределение ресурсов","Resource allocation should reflect the project's priorities.","Распределение ресурсов должно соответствовать приоритетам проекта."],["decision-making authority","полномочия по принятию решений","The department has decision-making authority over its budget.","Отдел уполномочен принимать решения по своему бюджету."],["stakeholder engagement","взаимодействие с заинтересованными сторонами","Stakeholder engagement began before the policy was drafted.","Взаимодействие с заинтересованными сторонами началось до подготовки проекта политики."]]],["Science & research",[["hypothesis","гипотеза","The researchers tested their hypothesis with a second independent experiment.","Исследователи проверили свою гипотезу с помощью второго независимого эксперимента."],["evidence","доказательства","There is not enough evidence to support such a strong conclusion.","Недостаточно доказательств, чтобы поддержать столь категоричный вывод."],["peer review","экспертная оценка","The article was revised after peer review identified a weakness in the method.","Статью пересмотрели после того, как экспертная оценка выявила слабое место метода."],["findings","результаты","The findings suggest that regular practice improves long-term memory.","Результаты показывают, что регулярная практика улучшает долговременную память."],["bias","предвзятость","The survey may contain bias because only satisfied customers responded.","В опросе может быть предвзятость, поскольку ответили только довольные клиенты."],["replicate","повторить эксперимент","Another laboratory will replicate the experiment to check the results.","Другая лаборатория повторит эксперимент, чтобы проверить результаты."],["variable","переменная","Temperature was the only variable that changed during the trial.","Температура была единственной переменной, которая менялась во время испытания."],["reliable","надёжный","We need a reliable source before sharing this information publicly.","Нам нужен надёжный источник, прежде чем публиковать эту информацию."],["conclusive","окончательный","The available data are not conclusive, so further research is necessary.","Имеющиеся данные не являются окончательными, поэтому нужны дальнейшие исследования."],["sample","образец","The team selected a larger sample to make the survey more representative.","Команда выбрала более крупную выборку, чтобы сделать опрос репрезентативнее."],["longitudinal study","долгосрочное исследование","A longitudinal study followed participants for ten years.","Долгосрочное исследование отслеживало участников в течение десяти лет."],["statistical significance","статистическая значимость","The results did not reach statistical significance.","Результаты не достигли статистической значимости."],["margin of error","предел погрешности","The poll has a margin of error of three percentage points.","Погрешность опроса составляет три процентных пункта."],["empirical evidence","эмпирические данные","The claim needs stronger empirical evidence.","Для подтверждения утверждения нужны более убедительные эмпирические данные."],["research methodology","методология исследования","The paper explains its research methodology in detail.","В статье подробно объясняется методология исследования."]]],["Media & persuasion",[["misleading","вводящий в заблуждение","The headline is misleading because it leaves out the most important detail.","Заголовок вводит в заблуждение, потому что опускает самую важную деталь."],["credible","достоверный","The witness gave a credible account supported by independent records.","Свидетель дал достоверные показания, подтверждённые независимыми документами."],["endorse","публично поддерживать","Several well-known athletes agreed to endorse the safety campaign.","Несколько известных спортсменов согласились публично поддержать кампанию безопасности."],["portray","изображать","The documentary tries to portray rural life without idealising it.","Документальный фильм пытается изобразить сельскую жизнь без идеализации."],["viral","вирусный","The short video went viral after a popular creator shared it.","Короткое видео стало вирусным после того, как им поделился популярный автор."],["scrutiny","тщательная проверка","The proposal came under scrutiny when its costs doubled.","Предложение подверглось тщательной проверке, когда его стоимость удвоилась."],["outlet","издание","The local outlet published a correction the following morning.","Местное издание опубликовало исправление на следующее утро."],["rumour","слух","A rumour about the closure spread before the company made an announcement.","Слух о закрытии распространился ещё до официального заявления компании."],["perspective","точка зрения","From a parent's perspective, the new timetable is much easier to manage.","С точки зрения родителя, новым расписанием гораздо проще управлять."],["substantiate","подтверждать","The investigators could not substantiate the claim with documentary evidence.","Следователи не смогли подтвердить это утверждение документальными доказательствами."],["misleading claim","вводящее в заблуждение утверждение","The article repeated a misleading claim about the figures.","В статье повторили вводящее в заблуждение утверждение о цифрах."],["media literacy","медиаграмотность","Media literacy helps readers evaluate online sources.","Медиаграмотность помогает читателям оценивать интернет-источники."],["information disorder","информационный хаос","The report examines how information disorder spreads.","В отчёте рассматривается распространение информационного хаоса."],["editorial independence","редакционная независимость","Editorial independence is essential to public trust.","Редакционная независимость необходима для общественного доверия."],["algorithmic amplification","алгоритмическое усиление охвата","Algorithmic amplification can make extreme content more visible.","Алгоритмическое усиление охвата может делать экстремальный контент заметнее."]]],["Law & ethics",[["consent","согласие","The form asks for consent before any personal data are collected.","В форме запрашивается согласие до сбора каких-либо персональных данных."],["liable","ответственный по закону","The landlord may be liable for repairs that were ignored for months.","Арендодатель может нести юридическую ответственность за ремонт, который месяцами откладывали."],["legislation","законодательство","New legislation will require employers to publish clearer pay information.","Новое законодательство обяжет работодателей публиковать более понятные сведения об оплате."],["violation","нарушение","The inspection found a serious violation of workplace safety rules.","Проверка выявила серьёзное нарушение правил безопасности на рабочем месте."],["enforce","обеспечивать соблюдение","The agency has the authority to enforce the new standards.","Агентство уполномочено обеспечивать соблюдение новых стандартов."],["ethical","этичный","It would be unethical to use the interview without the participant's permission.","Использовать интервью без разрешения участника было бы неэтично."],["prosecution","обвинение","The prosecution presented documents that contradicted the defendant's account.","Обвинение представило документы, противоречившие версии обвиняемого."],["jurisdiction","юрисдикция","The court questioned whether the case fell within its jurisdiction.","Суд усомнился, относится ли это дело к его юрисдикции."],["amendment","поправка","The amendment clarifies how the existing rule should be applied.","Поправка разъясняет, как следует применять действующее правило."],["precedent","прецедент","The earlier ruling set a precedent for similar disputes.","Предыдущее решение создало прецедент для аналогичных споров."],["statutory requirement","требование закона","The organisation must comply with every statutory requirement.","Организация обязана соблюдать все требования закона."],["legal liability","юридическая ответственность","The contract clarifies legal liability for damages.","Договор разъясняет юридическую ответственность за ущерб."],["regulatory oversight","регуляторный надзор","The sector operates under strict regulatory oversight.","Сектор работает под строгим регуляторным надзором."],["procedural fairness","процессуальная справедливость","Procedural fairness requires consistent decision-making.","Процессуальная справедливость требует последовательного принятия решений."],["enforce a ruling","обеспечить исполнение решения","The authorities are responsible for enforcing the ruling.","Власти отвечают за обеспечение исполнения решения."]]],["Economy & markets",[["revenue","доход","Online sales account for most of the company's annual revenue.","На онлайн-продажи приходится большая часть годового дохода компании."],["expenditure","расходы","The finance team reduced unnecessary expenditure without cutting essential services.","Финансовая команда сократила ненужные расходы, не урезая важные услуги."],["inflation","инфляция","Rising inflation has made everyday shopping more expensive.","Рост инфляции сделал повседневные покупки дороже."],["recession","рецессия","During a recession, households often postpone major purchases.","Во время рецессии семьи часто откладывают крупные покупки."],["incentive","стимул","A tax incentive encouraged businesses to invest in cleaner technology.","Налоговый стимул побудил компании инвестировать в более чистые технологии."],["volatile","нестабильный","The currency remains volatile, so the forecast may change quickly.","Валюта остаётся нестабильной, поэтому прогноз может быстро измениться."],["equity","собственный капитал","The firm raised equity to finance its expansion into new markets.","Компания привлекла собственный капитал для выхода на новые рынки."],["yield","доходность","Investors compared the bond's yield with the return on savings accounts.","Инвесторы сравнили доходность облигации с доходом по сберегательным счетам."],["allocate","распределять","The council will allocate more funds to public transport next year.","В следующем году совет распределит больше средств на общественный транспорт."],["shortfall","дефицит","A shortfall in tax receipts forced the department to revise its budget.","Дефицит налоговых поступлений заставил ведомство пересмотреть бюджет."],["monetary tightening","ужесточение денежно-кредитной политики","Monetary tightening can reduce inflationary pressure.","Ужесточение денежно-кредитной политики может снизить инфляционное давление."],["market volatility","волатильность рынка","Market volatility increased after the announcement.","После объявления волатильность рынка выросла."],["supply-side constraint","ограничение со стороны предложения","A shortage of skilled workers is a supply-side constraint.","Нехватка квалифицированных работников является ограничением со стороны предложения."],["purchasing power","покупательная способность","Higher prices have weakened household purchasing power.","Рост цен ослабил покупательную способность домохозяйств."],["economic downturn","экономический спад","The region is preparing for a possible economic downturn.","Регион готовится к возможному экономическому спаду."]]],["Environment & policy",[["mitigate","смягчать","Planting trees can mitigate the effects of extreme heat in cities.","Посадка деревьев может смягчить последствия сильной жары в городах."],["biodiversity","биоразнообразие","The reserve protects biodiversity by providing habitats for rare species.","Заповедник защищает биоразнообразие, сохраняя места обитания редких видов."],["carbon footprint","углеродный след","Taking the train instead of flying can reduce your carbon footprint.","Поездка на поезде вместо перелёта может уменьшить ваш углеродный след."],["renewable","возобновляемый","The island plans to generate more electricity from renewable sources.","Остров планирует производить больше электроэнергии из возобновляемых источников."],["conservation","охрана природы","Conservation efforts helped the bird population recover.","Меры по охране природы помогли восстановить популяцию птиц."],["degradation","деградация","Soil degradation has reduced the amount of land suitable for farming.","Деградация почвы сократила площадь земель, пригодных для сельского хозяйства."],["resilience","устойчивость","Coastal resilience depends on wetlands, planning and early warnings.","Устойчивость побережья зависит от водно-болотных угодий, планирования и ранних предупреждений."],["regulation","регулирование","The new regulation limits pollution near protected rivers.","Новое регулирование ограничивает загрязнение возле охраняемых рек."],["offset","компенсировать","The company will offset its remaining emissions by funding forest projects.","Компания компенсирует оставшиеся выбросы, финансируя лесные проекты."],["ecosystem","экосистема","A healthy ecosystem depends on the balance between many species.","Здоровая экосистема зависит от баланса между множеством видов."],["biodiversity loss","утрата биоразнообразия","Biodiversity loss threatens the stability of ecosystems.","Утрата биоразнообразия угрожает устойчивости экосистем."],["circular economy","экономика замкнутого цикла","A circular economy aims to reduce waste and reuse materials.","Экономика замкнутого цикла направлена на сокращение отходов и повторное использование материалов."],["ecological footprint","экологический след","The company is measuring its ecological footprint.","Компания измеряет свой экологический след."],["renewable capacity","мощности возобновляемой энергетики","The country plans to expand its renewable capacity.","Страна планирует расширить мощности возобновляемой энергетики."],["mitigation measure","мера по снижению последствий","The report recommends several mitigation measures.","В отчёте рекомендован ряд мер по снижению последствий."]]],["Psychology & behaviour",[["cognitive","когнитивный","Cognitive development is influenced by sleep, nutrition and experience.","На когнитивное развитие влияют сон, питание и жизненный опыт."],["self-regulation","саморегуляция","Self-regulation helps people pause before reacting to a stressful situation.","Саморегуляция помогает людям сделать паузу, прежде чем реагировать на стрессовую ситуацию."],["trigger","вызывать","Loud notifications can trigger stress when someone is trying to concentrate.","Громкие уведомления могут вызывать стресс, когда человек пытается сосредоточиться."],["perception","восприятие","Our perception of risk changes when information is presented emotionally.","Наше восприятие риска меняется, когда информацию подают эмоционально."],["compulsion","навязчивое побуждение","He described the compulsion to check his phone every few minutes.","Он описал навязчивое побуждение проверять телефон каждые несколько минут."],["empathy","эмпатия","Empathy allows a manager to understand how a decision affects the team.","Эмпатия позволяет руководителю понять, как решение влияет на команду."],["habitual","привычный","A habitual late-night routine made it difficult for her to sleep early.","Привычный поздний распорядок мешал ей рано ложиться спать."],["subconscious","подсознательный","The study explored how subconscious associations influence choices.","Исследование изучало, как подсознательные ассоциации влияют на выбор."],["impulse","импульс","He acted on impulse and later regretted sending the message.","Он действовал импульсивно и позже пожалел, что отправил сообщение."],["well-being","благополучие","Regular exercise can improve both physical health and mental well-being.","Регулярные упражнения могут улучшить и физическое здоровье, и психологическое благополучие."],["self-serving bias","эгоцентрическое искажение","Self-serving bias can affect how people explain success.","Эгоцентрическое искажение может влиять на то, как люди объясняют успех."],["cognitive dissonance","когнитивный диссонанс","Cognitive dissonance may lead people to change their beliefs.","Когнитивный диссонанс может побуждать людей менять убеждения."],["intrinsic motivation","внутренняя мотивация","Intrinsic motivation often supports long-term learning.","Внутренняя мотивация часто помогает учиться в долгосрочной перспективе."],["risk perception","восприятие риска","Risk perception differs across age groups.","Восприятие риска различается между возрастными группами."],["group dynamics","групповая динамика","The facilitator observed the group's dynamics.","Ведущий наблюдал за групповой динамикой."]]],["Technology & innovation",[["breakthrough","прорыв","The battery breakthrough could make electric buses cheaper to operate.","Прорыв в разработке аккумуляторов может удешевить эксплуатацию электробусов."],["deployment","внедрение","The deployment of the new system will take place in three stages.","Внедрение новой системы пройдёт в три этапа."],["algorithm","алгоритм","The algorithm ranks results according to relevance and date.","Алгоритм ранжирует результаты по релевантности и дате."],["encryption","шифрование","End-to-end encryption protects messages while they are being transmitted.","Сквозное шифрование защищает сообщения во время передачи."],["scalable","масштабируемый","The platform is scalable and can support twice as many users.","Платформа масштабируема и может обслуживать вдвое больше пользователей."],["obsolete","устаревший","The software became obsolete when the manufacturer stopped supporting it.","Программное обеспечение устарело, когда производитель прекратил его поддержку."],["disrupt","нарушать устоявшееся","A sudden price change could disrupt the supply chain.","Резкое изменение цены может нарушить работу цепочки поставок."],["prototype","прототип","The engineers built a prototype before ordering the expensive components.","Инженеры создали прототип до заказа дорогих компонентов."],["vulnerability","уязвимость","The audit revealed a vulnerability in the account recovery process.","Аудит выявил уязвимость в процессе восстановления учётной записи."],["interoperability","совместимость","Interoperability allows devices from different manufacturers to exchange data.","Совместимость позволяет устройствам разных производителей обмениваться данными."],["machine learning model","модель машинного обучения","The machine learning model was trained on anonymised data.","Модель машинного обучения обучалась на обезличенных данных."],["system architecture","архитектура системы","The revised system architecture is easier to maintain.","Обновлённую архитектуру системы проще поддерживать."],["scalability constraint","ограничение масштабируемости","Storage capacity became a scalability constraint.","Ёмкость хранилища стала ограничением масштабируемости."],["end-to-end encryption","сквозное шифрование","The messaging service uses end-to-end encryption.","Сервис обмена сообщениями использует сквозное шифрование."],["algorithmic accountability","подотчётность алгоритмов","Algorithmic accountability requires transparent oversight.","Подотчётность алгоритмов требует прозрачного надзора."]]],["Academic discourse",[["subsequently","впоследствии","The team subsequently changed its approach after reviewing the feedback.","Впоследствии команда изменила подход после изучения отзывов."],["nevertheless","тем не менее","The deadline was tight; nevertheless, the researchers completed the analysis.","Срок был сжатым, тем не менее исследователи завершили анализ."],["notwithstanding","несмотря на","Notwithstanding the initial cost, the upgrade should reduce maintenance expenses.","Несмотря на первоначальную стоимость, модернизация должна сократить расходы на обслуживание."],["whereby","посредством чего","The contract sets out a procedure whereby either party can request a review.","В договоре описана процедура, посредством которой любая сторона может запросить пересмотр."],["inherent","присущий","Uncertainty is inherent in any forecast about future demand.","Неопределённость присуща любому прогнозу будущего спроса."],["predominantly","преимущественно","The audience was predominantly made up of local residents.","Аудитория преимущественно состояла из местных жителей."],["assumption","предположение","The report challenges the assumption that all users have reliable internet access.","Отчёт ставит под сомнение предположение, что у всех пользователей есть надёжный интернет."],["implication","следствие","One implication of the change is that smaller suppliers may need extra support.","Одно из последствий изменения — небольшим поставщикам может понадобиться дополнительная поддержка."],["ambiguity","неоднозначность","The wording creates ambiguity about who must approve the request.","Формулировка создаёт неоднозначность относительно того, кто должен одобрить запрос."],["infer","делать вывод","We can infer from the results that the second method is more effective.","Из результатов можно сделать вывод, что второй метод эффективнее."],["analytical framework","аналитическая структура","The authors apply an analytical framework to the case.","Авторы применяют аналитическую структуру к этому случаю."],["conceptual ambiguity","концептуальная неоднозначность","The paper suffers from conceptual ambiguity.","Статья страдает от концептуальной неоднозначности."],["explanatory power","объяснительная сила","The theory has limited explanatory power.","Эта теория обладает ограниченной объяснительной силой."],["methodological limitation","методологическое ограничение","The authors acknowledge a methodological limitation.","Авторы признают методологическое ограничение."],["body of evidence","совокупность доказательств","A growing body of evidence supports the approach.","Растущая совокупность доказательств подтверждает этот подход."]]],["Conflict & negotiation",[["compromise","компромисс","Both sides accepted a compromise to avoid a lengthy court case.","Обе стороны приняли компромисс, чтобы избежать долгого судебного разбирательства."],["mediate","посредничать","An independent expert was asked to mediate between the two departments.","Независимого эксперта попросили посредничать между двумя отделами."],["confront","противостоять","The union decided to confront management about the unsafe conditions.","Профсоюз решил выступить против руководства из-за небезопасных условий."],["resolution","урегулирование","The agreement offers a peaceful resolution to the dispute.","Соглашение предлагает мирное урегулирование спора."],["concede","уступать","The minister refused to concede that the policy had failed.","Министр отказался признать, что политика провалилась."],["assertive","уверенный и прямой","An assertive response can be firm without being aggressive.","Уверенный и прямой ответ может быть твёрдым, не становясь агрессивным."],["dispute","спор","The dispute began over the interpretation of one clause in the contract.","Спор начался из-за толкования одного пункта договора."],["reconcile","примирять","The two communities worked together to reconcile their differences.","Две общины работали вместе, чтобы примирить свои разногласия."],["mutual","взаимный","The agreement requires mutual respect and regular communication.","Соглашение требует взаимного уважения и регулярного общения."],["grievance","жалоба","The employee submitted a formal grievance about unfair treatment.","Сотрудник подал официальную жалобу на несправедливое обращение."],["negotiating mandate","переговорный мандат","The delegation received a clear negotiating mandate.","Делегация получила чёткий переговорный мандат."],["good-faith negotiation","добросовестные переговоры","Both parties committed to good-faith negotiation.","Обе стороны обязались вести добросовестные переговоры."],["break the deadlock","выйти из тупика","A neutral mediator helped break the deadlock.","Нейтральный посредник помог выйти из тупика."],["terms of settlement","условия урегулирования","The lawyers discussed the terms of settlement.","Юристы обсудили условия урегулирования."],["concede a point","признать аргумент","She conceded a point but challenged the conclusion.","Она признала один аргумент, но оспорила вывод."]]],["Project delivery",[["milestone","ключевой этап","The pilot reached its first milestone.","Пилотный проект достиг первого ключевого этапа."],["deliverable","сдаваемый результат","The contract lists every deliverable.","В договоре перечислен каждый сдаваемый результат."],["procurement","закупки","The procurement team compared three suppliers before placing the order.","Отдел закупок сравнил трёх поставщиков."],["outsource","передавать на аутсорсинг","They outsource routine technical support to a specialist provider.","Они передают техническую поддержку на аутсорсинг."],["capacity","пропускная способность","The clinic increased its capacity.","Клиника увеличила пропускную способность."],["backlog","накопившиеся задачи","The team cleared its backlog.","Команда разобрала накопившиеся задачи."],["workflow","рабочий процесс","A clear workflow prevents duplicated work.","Понятный рабочий процесс предотвращает дублирование работы."],["contingency","резервный план","We prepared a contingency plan.","Мы подготовили резервный план."],["implementation","внедрение","Implementation will take three months.","Внедрение займёт три месяца."],["rollout","поэтапный запуск","The rollout begins next spring.","Поэтапный запуск начнётся следующей весной."],["delivery bottleneck","узкое место при выполнении","A shortage of staff created a delivery bottleneck.","Нехватка персонала создала узкое место при выполнении проекта."],["dependency mapping","картирование зависимостей","Dependency mapping exposed a critical risk.","Картирование зависимостей выявило критический риск."],["change request","запрос на изменение","Every change request must be formally approved.","Каждый запрос на изменение должен быть официально одобрен."],["benefits realisation","получение запланированных выгод","Benefits realisation will be reviewed after launch.","Получение запланированных выгод оценят после запуска."],["post-implementation review","анализ после внедрения","The post-implementation review identified several lessons.","Анализ после внедрения выявил несколько уроков."]]],["Personal finance",[["mortgage","ипотека","They chose a fixed-rate mortgage.","Они выбрали ипотеку с фиксированной ставкой."],["instalment","платёж по графику","The next instalment is due on Friday.","Следующий платёж по графику нужно внести в пятницу."],["overdraft","овердрафт","The account slipped into overdraft.","На счёте возник овердрафт."],["affordability","посильность расходов","The adviser checked the loan's affordability.","Консультант проверил, посилен ли заём."],["warranty","гарантия","The device has a two-year warranty.","На устройство действует двухлетняя гарантия."],["chargeback","возврат платежа через банк","She requested a chargeback for the missing order.","Она запросила возврат платежа за недоставленный заказ."],["complaint","жалоба","The company investigated the complaint.","Компания рассмотрела жалобу."],["invoice","счёт на оплату","The invoice contains the wrong address.","В счёте указан неверный адрес."],["arrears","задолженность","The tenant repaid the rent arrears.","Арендатор погасил задолженность по аренде."],["deposit","залог","The hotel returned our deposit.","Отель вернул наш залог."],["asset allocation","распределение активов","Asset allocation should reflect an investor's time horizon.","Распределение активов должно учитывать инвестиционный горизонт."],["inflation-adjusted return","доходность с поправкой на инфляцию","The report compares inflation-adjusted returns.","В отчёте сравнивается доходность с поправкой на инфляцию."],["creditworthiness assessment","оценка кредитоспособности","The lender completed a creditworthiness assessment.","Кредитор провёл оценку кредитоспособности."],["repayment capacity","способность погашать долг","The bank assessed the borrower's repayment capacity.","Банк оценил способность заёмщика погашать долг."],["financial exposure","финансовая подверженность риску","The company reduced its financial exposure by diversifying suppliers.","Компания снизила финансовые риски, диверсифицировав поставщиков."]]],["Urban services",[["infrastructure","инфраструктура","The city is improving its transport infrastructure.","Город улучшает транспортную инфраструктуру."],["accessibility","доступность","The redesign improved building accessibility.","После реконструкции здание стало доступнее."],["congestion","перегруженность; пробки","Congestion peaks during the morning commute.","Пробки достигают пика во время утренних поездок."],["tenancy","арендные отношения","The tenancy agreement covers repairs.","Договор аренды регулирует вопросы ремонта."],["utility","коммунальная услуга","Each utility is listed on the bill.","Каждая коммунальная услуга указана в счёте."],["permit","разрешение","Residents need a parking permit.","Жителям нужно разрешение на парковку."],["maintenance","обслуживание","Regular maintenance prevents costly equipment breakdowns during busy periods.","Регулярное обслуживание предотвращает поломки."],["subsidy","субсидия","The subsidy helps families pay for childcare.","Субсидия помогает семьям оплачивать уход за детьми."],["municipal","муниципальный","The municipal library extended its hours.","Муниципальная библиотека продлила часы работы."],["pedestrian","пешеход","The crossing is safer for pedestrians.","Переход стал безопаснее для пешеходов."],["service continuity","непрерывность обслуживания","The plan is designed to ensure service continuity.","План разработан для обеспечения непрерывности обслуживания."],["demand forecasting","прогнозирование спроса","Demand forecasting helps prevent shortages.","Прогнозирование спроса помогает предотвращать дефицит."],["capacity forecasting","прогнозирование требуемых мощностей","Capacity forecasting must account for seasonal peaks.","При прогнозировании мощностей необходимо учитывать сезонные пики."],["procurement process","процесс закупок","The procurement process was reviewed for transparency.","Процесс закупок проверили на прозрачность."],["operational efficiency","операционная эффективность","The new workflow improved operational efficiency across all departments.","Автоматизация повысила операционную эффективность."]]],["Health & lifestyle",[["diagnosis","диагноз","The doctor explained the diagnosis.","Врач объяснил диагноз."],["treatment","лечение","The treatment reduced her symptoms.","Лечение уменьшило её симптомы."],["prescription","рецепт","A prescription is required for this medicine.","Для этого лекарства нужен рецепт."],["side effect","побочный эффект","Drowsiness is a possible side effect.","Сонливость — возможный побочный эффект."],["recovery","восстановление","Rest supported his recovery after the operation.","Отдых помог ему восстановиться."],["nutrition","питание","Good nutrition supports concentration throughout the working day.","Полноценное питание помогает концентрации."],["sedentary","малоподвижный","A sedentary routine can affect health.","Малоподвижный образ жизни может влиять на здоровье."],["preventive","профилактический","The clinic offers preventive checks.","Клиника предлагает профилактические обследования."],["chronic","хронический","The programme supports people with chronic conditions.","Программа помогает людям с хроническими заболеваниями."],["dosage","дозировка","Follow the dosage instructions carefully.","Тщательно соблюдайте инструкции по дозировке."],["preventive intervention","профилактическое вмешательство","Early preventive intervention can reduce complications.","Раннее профилактическое вмешательство может снизить риск осложнений."],["diagnostic accuracy","точность диагностики","The study evaluated diagnostic accuracy.","В исследовании оценивалась точность диагностики."],["adherence to treatment","соблюдение лечения","Adherence to treatment can affect recovery.","Соблюдение назначенного лечения может влиять на восстановление."],["patient-centred care","медицинская помощь, ориентированная на пациента","Patient-centred care takes individual needs into account.","Медицинская помощь, ориентированная на пациента, учитывает индивидуальные потребности."],["risk-benefit balance","соотношение риска и пользы","The clinician discussed the risk-benefit balance with the patient.","Врач обсудил с пациентом соотношение риска и пользы."]]],["Communication & solutions",[["clarify","прояснять","Could you clarify the approval process?","Не могли бы вы прояснить порядок согласования?"],["acknowledge","признавать","The manager acknowledged the mistake.","Руководитель признал ошибку."],["escalate","передавать на следующий уровень","We will escalate the issue if it persists.","Если проблема сохранится, мы передадим её выше."],["resolve","решать; урегулировать","The team resolved the payment issue.","Команда решила проблему с оплатой."],["concise","краткий и ясный","Keep the summary concise but include the main risks.","Сделайте резюме кратким и ясным."],["constructive","конструктивный","She offered constructive feedback after reviewing the draft.","Она дала конструктивную обратную связь."],["misunderstanding","недопонимание","A message cleared up the misunderstanding.","Сообщение помогло устранить недопонимание."],["reassure","успокаивать; заверять","The technician reassured the customers.","Специалист успокоил клиентов."],["specify","точно указывать","The instructions specify the charging time.","В инструкции точно указано время зарядки."],["follow-up","последующее действие","We arranged a follow-up call.","Мы договорились о повторном звонке."],["evidence-based recommendation","рекомендация, основанная на доказательствах","The panel issued an evidence-based recommendation.","Группа экспертов выпустила рекомендацию, основанную на доказательствах."],["actionable insight","практически применимый вывод","The survey produced several actionable insights.","Опрос дал несколько практически применимых выводов."],["root-cause analysis","анализ первопричин","The team conducted a root-cause analysis after the failure.","После сбоя команда провела анализ первопричин."],["trade-off","компромисс между преимуществами и издержками","Every design choice involves a trade-off.","Каждое проектное решение предполагает компромисс."],["unintended consequence","непредвиденное последствие","The policy had an unintended consequence.","У политики оказалось непредвиденное последствие."]]],["Managing change and delivery",[["roadmap","дорожная карта","The roadmap sets out the main stages of the reform.","В дорожной карте обозначены основные этапы реформы."],["restructure","перестраивать","The company plans to restructure its regional offices.","Компания планирует перестроить региональные офисы."],["phase out","постепенно выводить из эксплуатации","The old system will be phased out by December.","Старая система будет постепенно выведена из эксплуатации к декабрю."],["scale up","расширять масштаб","The pilot worked well, so the team decided to scale it up.","Пилотный проект прошёл успешно, поэтому команда решила расширить его."],["roll back","откатывать изменения","The update caused errors, so we had to roll it back.","Обновление вызвало ошибки, поэтому нам пришлось откатить изменения."],["workaround","обходное решение","A temporary workaround allowed staff to continue working.","Временное обходное решение позволило сотрудникам продолжить работу."],["bottleneck","узкое место","A shortage of trained staff became the main bottleneck.","Нехватка обученных сотрудников стала главным узким местом."],["capacity planning","планирование мощностей","Capacity planning helps the service prepare for busy periods.","Планирование мощностей помогает службе готовиться к периодам высокой нагрузки."],["business continuity","непрерывность деятельности","The plan protects business continuity during an outage.","План обеспечивает непрерывность деятельности во время сбоя."],["risk exposure","подверженность риску","The review identified the firm's greatest risk exposure.","Проверка выявила наибольшую подверженность компании рискам."],["institutional reform","институциональная реформа","Institutional reform requires sustained political support.","Институциональная реформа требует постоянной политической поддержки."],["implementation strategy","стратегия реализации","The implementation strategy includes staff training.","Стратегия реализации включает обучение сотрудников."],["policy coherence","согласованность политики","Policy coherence is essential across government departments.","Согласованность политики важна для всех государственных ведомств."],["change fatigue","усталость от изменений","Repeated reorganisations can cause change fatigue.","Постоянные реорганизации могут вызывать усталость от изменений."],["measurable outcome","измеримый результат","The programme needs a measurable outcome.","Для программы нужен измеримый результат."]]],["Consumer finance and contracts",[["collateral","залоговое обеспечение","The lender asked for collateral before approving the loan.","Перед одобрением займа кредитор запросил залоговое обеспечение."],["principal","основная сумма долга","Most of the early payment went towards the principal.","Большая часть раннего платежа пошла на погашение основной суммы долга."],["repayment schedule","график погашения","The repayment schedule shows the amount due each month.","В графике погашения указана сумма каждого ежемесячного платежа."],["late fee","штраф за просрочку","A late fee applies if the payment arrives after the due date.","За платёж после установленной даты взимается штраф за просрочку."],["credit score","кредитный рейтинг","A missed payment may affect your credit score.","Пропущенный платёж может повлиять на кредитный рейтинг."],["variable rate","плавающая ставка","A variable rate can change during the loan term.","Плавающая ставка может меняться в течение срока займа."],["default","неисполнение обязательств","The contract explains what happens in the event of default.","В договоре объясняется, что происходит при неисполнении обязательств."],["penalty clause","условие о штрафе","The penalty clause applies when the supplier misses the agreed date.","Условие о штрафе применяется, если поставщик нарушает согласованный срок."],["cooling-off period","период для отказа от договора","Customers have a cooling-off period for this type of purchase.","Для такого вида покупки у клиентов есть период, в течение которого можно отказаться от договора."],["overcharge","взимать завышенную плату","The customer complained that the shop had overcharged her.","Покупательница пожаловалась, что магазин взял с неё лишние деньги."],["cooling-off clause","условие о периоде охлаждения","The agreement contains a cooling-off clause.","Соглашение содержит условие о периоде охлаждения."],["consumer redress","средства правовой защиты потребителей","The regulator improved access to consumer redress.","Регулятор улучшил доступ потребителей к средствам правовой защиты."],["disclosure requirement","требование раскрытия информации","The provider failed to meet the disclosure requirement.","Поставщик не выполнил требование раскрытия информации."],["contractual penalty","договорная неустойка","The contract specifies a contractual penalty for late delivery.","Договор предусматривает неустойку за просрочку поставки."],["unfair trading practice","недобросовестная торговая практика","The regulator investigated an unfair trading practice.","Регулятор расследовал недобросовестную торговую практику."]]],["Digital services and data practice",[["data breach","утечка данных","The company notified users about the data breach.","Компания уведомила пользователей об утечке данных."],["user interface","пользовательский интерфейс","The redesigned user interface is easier to navigate.","Обновлённым пользовательским интерфейсом проще пользоваться."],["automation","автоматизация","Automation reduced the time needed to process applications.","Автоматизация сократила время обработки заявлений."],["integration","интеграция","The integration allows the two systems to exchange records.","Интеграция позволяет двум системам обмениваться записями."],["migration","перенос данных","The migration was completed without losing customer records.","Перенос данных завершили без потери записей о клиентах."],["backup","резервная копия","The latest backup is stored on a separate server.","Последняя резервная копия хранится на отдельном сервере."],["data retention","хранение данных","The policy sets a clear period for data retention.","Политика устанавливает чёткий срок хранения данных."],["source code","исходный код","The developers reviewed the source code before release.","Разработчики проверили исходный код перед выпуском."],["user testing","тестирование пользователями","User testing revealed several confusing steps.","Тестирование пользователями выявило несколько непонятных шагов."],["bug fix","исправление ошибки","The latest release includes a bug fix for the login page.","Последний выпуск содержит исправление ошибки на странице входа."],["privacy-preserving design","проектирование с защитой конфиденциальности","Privacy-preserving design should be considered from the outset.","Проектирование с защитой конфиденциальности следует учитывать с самого начала."],["threat modelling","моделирование угроз","Threat modelling helps teams identify attack scenarios.","Моделирование угроз помогает командам выявлять сценарии атак."],["data governance","управление данными","Clear data governance defines roles and responsibilities.","Чёткое управление данными определяет роли и обязанности."],["security posture","уровень защищённости","The audit assessed the organisation's security posture.","Аудит оценил уровень защищённости организации."],["incident response plan","план реагирования на инциденты","Every organisation should maintain an incident response plan.","Каждая организация должна поддерживать план реагирования на инциденты."]]],["Healthcare and patient services",[["screening","скрининг; обследование","The clinic offers screening to identify risks early.","Клиника предлагает обследование для раннего выявления рисков."],["outpatient","амбулаторный пациент","Outpatients can collect their results online.","Амбулаторные пациенты могут получить результаты онлайн."],["inpatient","стационарный пациент","The hospital has expanded its inpatient services.","Больница расширила услуги для стационарных пациентов."],["referral","направление к специалисту","The family doctor issued a referral to a specialist.","Семейный врач выдал направление к специалисту."],["vaccination","вакцинация","The vaccination programme is available to eligible groups.","Программа вакцинации доступна соответствующим группам."],["rehabilitation","реабилитация","Rehabilitation helped him regain his mobility.","Реабилитация помогла ему восстановить подвижность."],["healthcare provider","медицинская организация","Choose a healthcare provider with clear contact details.","Выбирайте медицинскую организацию с понятными контактными данными."],["clinical trial","клиническое исследование","The clinical trial is testing a new treatment approach.","В клиническом исследовании проверяют новый подход к лечению."],["symptom onset","начало появления симптомов","The form asks about the date of symptom onset.","В анкете спрашивают дату появления первых симптомов."],["patient outcome","результат лечения для пациента","The study measured patient outcomes after six months.","В исследовании оценивали результаты лечения через шесть месяцев."],["substantiate a claim","подкрепить утверждение доказательствами","The author failed to substantiate the central claim.","Автору не удалось подкрепить основное утверждение доказательствами."],["draw an inference","сделать вывод","Readers should not draw an inference from one example.","Читателям не следует делать вывод на основании одного примера."],["corroborating evidence","подтверждающие доказательства","The report includes corroborating evidence for its main conclusion.","В отчёте приведены подтверждающие доказательства основного вывода."],["line of reasoning","ход рассуждений","The speaker's line of reasoning was easy to follow.","За ходом рассуждений выступающего было легко следить."],["analytical rigour","строгость анализа","The paper is notable for its analytical rigour.","Статья отличается строгостью анализа."]]],["Negotiation and precise communication",[["counteroffer","встречное предложение","The supplier rejected our counteroffer.","Поставщик отклонил наше встречное предложение."],["bargaining","торг; переговоры об условиях","Collective bargaining led to a revised agreement.","Коллективные переговоры привели к пересмотру соглашения."],["miscommunication","сбой в коммуникации","A miscommunication caused the booking to be cancelled.","Из-за сбоя в коммуникации бронирование отменили."],["wording","формулировка","The wording of the clause leaves room for interpretation.","Формулировка этого пункта допускает разные толкования."],["mutually beneficial","взаимовыгодный","Both sides reached a mutually beneficial arrangement.","Обе стороны пришли к взаимовыгодной договорённости."],["set out","излагать; обозначать","The report sets out three possible solutions.","В отчёте изложены три возможных решения."],["point out","указывать; обращать внимание","She pointed out a mistake in the final calculation.","Она указала на ошибку в итоговом расчёте."],["back up","подкреплять доказательствами","You should back up the claim with reliable evidence.","Следует подкрепить утверждение надёжными доказательствами."],["take into account","принимать во внимание","The estimate takes seasonal demand into account.","При оценке учитывается сезонный спрос."],["in principle","в принципе","We agree in principle, but the details need discussion.","В принципе мы согласны, но детали ещё нужно обсудить."],["regulatory framework","нормативно-правовая база","The regulatory framework was updated to reflect new standards.","Нормативно-правовую базу обновили с учётом новых стандартов."],["compliance monitoring","контроль соблюдения требований","Compliance monitoring takes place throughout the year.","Контроль соблюдения требований проводится в течение всего года."],["policy intervention","вмешательство посредством мер политики","The policy intervention was evaluated after two years.","Эффективность мер политики оценили через два года."],["institutional capacity","институциональный потенциал","The reform depends on sufficient institutional capacity.","Реформа зависит от достаточного институционального потенциала."],["unintended incentive","непреднамеренный стимул","The tax rule created an unintended incentive to delay investment.","Налоговое правило создало непреднамеренный стимул откладывать инвестиции."]]],["Analysis and governance",[["amend","вносить поправки","The report explains how amend can affect the final decision.","В отчёте объясняется, как понятие «вносить поправки» может повлиять на окончательное решение."],["anticipate","предвидеть","The report explains how anticipate can affect the final decision.","В отчёте объясняется, как понятие «предвидеть» может повлиять на окончательное решение."],["authorize","уполномочивать","The report explains how authorize can affect the final decision.","В отчёте объясняется, как понятие «уполномочивать» может повлиять на окончательное решение."],["authorization","разрешение","The report explains how authorization can affect the final decision.","В отчёте объясняется, как понятие «разрешение» может повлиять на окончательное решение."],["capability","возможность; способность","The report explains how capability can affect the final decision.","В отчёте объясняется, как понятие «возможность; способность» может повлиять на окончательное решение."],["cease","прекращать","The report explains how cease can affect the final decision.","В отчёте объясняется, как понятие «прекращать» может повлиять на окончательное решение."],["cessation","прекращение","The report explains how cessation can affect the final decision.","В отчёте объясняется, как понятие «прекращение» может повлиять на окончательное решение."],["collaborate","сотрудничать","The report explains how collaborate can affect the final decision.","В отчёте объясняется, как понятие «сотрудничать» может повлиять на окончательное решение."],["compile","составлять; компилировать","The report explains how compile can affect the final decision.","В отчёте объясняется, как понятие «составлять; компилировать» может повлиять на окончательное решение."],["compilation","сборник; компиляция","The report explains how compilation can affect the final decision.","В отчёте объясняется, как понятие «сборник; компиляция» может повлиять на окончательное решение."],["compliant","соответствующий требованиям","The report explains how compliant can affect the final decision.","В отчёте объясняется, как понятие «соответствующий требованиям» может повлиять на окончательное решение."],["comprise","состоять из","The report explains how comprise can affect the final decision.","В отчёте объясняется, как понятие «состоять из» может повлиять на окончательное решение."]]],["Policy and compliance",[["comprehensive","всесторонний","The report explains how comprehensive can affect the final decision.","В отчёте объясняется, как понятие «всесторонний» может повлиять на окончательное решение."],["concurrent","одновременный","The report explains how concurrent can affect the final decision.","В отчёте объясняется, как понятие «одновременный» может повлиять на окончательное решение."],["concurrently","одновременно","The report explains how concurrently can affect the final decision.","В отчёте объясняется, как понятие «одновременно» может повлиять на окончательное решение."],["confine","ограничивать","The report explains how confine can affect the final decision.","В отчёте объясняется, как понятие «ограничивать» может повлиять на окончательное решение."],["confinement","ограничение; заключение","The report explains how confinement can affect the final decision.","В отчёте объясняется, как понятие «ограничение; заключение» может повлиять на окончательное решение."],["consensual","основанный на согласии","The report explains how consensual can affect the final decision.","В отчёте объясняется, как понятие «основанный на согласии» может повлиять на окончательное решение."],["constitute","составлять; учреждать","The report explains how constitute can affect the final decision.","В отчёте объясняется, как понятие «составлять; учреждать» может повлиять на окончательное решение."],["constitution","конституция; структура","The report explains how constitution can affect the final decision.","В отчёте объясняется, как понятие «конституция; структура» может повлиять на окончательное решение."],["constraint","ограничение","The report explains how constraint can affect the final decision.","В отчёте объясняется, как понятие «ограничение» может повлиять на окончательное решение."],["constrain","ограничивать","The report explains how constrain can affect the final decision.","В отчёте объясняется, как понятие «ограничивать» может повлиять на окончательное решение."],["consult","консультироваться","The report explains how consult can affect the final decision.","В отчёте объясняется, как понятие «консультироваться» может повлиять на окончательное решение."],["contemplate","обдумывать","The report explains how contemplate can affect the final decision.","В отчёте объясняется, как понятие «обдумывать» может повлиять на окончательное решение."]]],["Research and evidence",[["contemplation","размышление","The report explains how contemplation can affect the final decision.","В отчёте объясняется, как понятие «размышление» может повлиять на окончательное решение."],["contend","утверждать; бороться","The report explains how contend can affect the final decision.","В отчёте объясняется, как понятие «утверждать; бороться» может повлиять на окончательное решение."],["contingent","зависящий от условий","The report explains how contingent can affect the final decision.","В отчёте объясняется, как понятие «зависящий от условий» может повлиять на окончательное решение."],["contradict","противоречить","The report explains how contradict can affect the final decision.","В отчёте объясняется, как понятие «противоречить» может повлиять на окончательное решение."],["controversial","спорный","The report explains how controversial can affect the final decision.","В отчёте объясняется, как понятие «спорный» может повлиять на окончательное решение."],["correlate","быть взаимосвязанным","The report explains how correlate can affect the final decision.","В отчёте объясняется, как понятие «быть взаимосвязанным» может повлиять на окончательное решение."],["correlation","взаимосвязь","The report explains how correlation can affect the final decision.","В отчёте объясняется, как понятие «взаимосвязь» может повлиять на окончательное решение."],["criterion","критерий","The report explains how criterion can affect the final decision.","В отчёте объясняется, как понятие «критерий» может повлиять на окончательное решение."],["cumulative","накопительный","The report explains how cumulative can affect the final decision.","В отчёте объясняется, как понятие «накопительный» может повлиять на окончательное решение."],["cumulatively","в совокупности","The report explains how cumulatively can affect the final decision.","В отчёте объясняется, как понятие «в совокупности» может повлиять на окончательное решение."],["deduce","делать вывод","The report explains how deduce can affect the final decision.","В отчёте объясняется, как понятие «делать вывод» может повлиять на окончательное решение."],["deduction","вывод; вычет","The report explains how deduction can affect the final decision.","В отчёте объясняется, как понятие «вывод; вычет» может повлиять на окончательное решение."]]],["Systems and implementation",[["deficient","недостаточный","The report explains how deficient can affect the final decision.","В отчёте объясняется, как понятие «недостаточный» может повлиять на окончательное решение."],["demonstrate","демонстрировать","The report explains how demonstrate can affect the final decision.","В отчёте объясняется, как понятие «демонстрировать» может повлиять на окончательное решение."],["deviation","отклонение","The report explains how deviation can affect the final decision.","В отчёте объясняется, как понятие «отклонение» может повлиять на окончательное решение."],["deviate","отклоняться","The report explains how deviate can affect the final decision.","В отчёте объясняется, как понятие «отклоняться» может повлиять на окончательное решение."],["differentiate","различать","The report explains how differentiate can affect the final decision.","В отчёте объясняется, как понятие «различать» может повлиять на окончательное решение."],["differentiation","различение","The report explains how differentiation can affect the final decision.","В отчёте объясняется, как понятие «различение» может повлиять на окончательное решение."],["disclose","раскрывать","The report explains how disclose can affect the final decision.","В отчёте объясняется, как понятие «раскрывать» может повлиять на окончательное решение."],["discrete","отдельный; дискретный","The report explains how discrete can affect the final decision.","В отчёте объясняется, как понятие «отдельный; дискретный» может повлиять на окончательное решение."],["disruption","сбой; нарушение","The report explains how disruption can affect the final decision.","В отчёте объясняется, как понятие «сбой; нарушение» может повлиять на окончательное решение."],["empirically","на основе опыта","The report explains how empirically can affect the final decision.","В отчёте объясняется, как понятие «на основе опыта» может повлиять на окончательное решение."],["encompass","охватывать","The report explains how encompass can affect the final decision.","В отчёте объясняется, как понятие «охватывать» может повлиять на окончательное решение."],["encompassing","всеобъемлющий","The report explains how encompassing can affect the final decision.","В отчёте объясняется, как понятие «всеобъемлющий» может повлиять на окончательное решение."]]],["Risk and change",[["enhance","улучшать","The report explains how enhance can affect the final decision.","В отчёте объясняется, как понятие «улучшать» может повлиять на окончательное решение."],["enhancement","улучшение","The report explains how enhancement can affect the final decision.","В отчёте объясняется, как понятие «улучшение» может повлиять на окончательное решение."],["entity","сущность; организация","The report explains how entity can affect the final decision.","В отчёте объясняется, как понятие «сущность; организация» может повлиять на окончательное решение."],["equivalent","эквивалентный","The report explains how equivalent can affect the final decision.","В отчёте объясняется, как понятие «эквивалентный» может повлиять на окончательное решение."],["equivalence","эквивалентность","The report explains how equivalence can affect the final decision.","В отчёте объясняется, как понятие «эквивалентность» может повлиять на окончательное решение."],["exceed","превышать","The report explains how exceed can affect the final decision.","В отчёте объясняется, как понятие «превышать» может повлиять на окончательное решение."],["excessive","чрезмерный","The report explains how excessive can affect the final decision.","В отчёте объясняется, как понятие «чрезмерный» может повлиять на окончательное решение."],["exclude","исключать","The report explains how exclude can affect the final decision.","В отчёте объясняется, как понятие «исключать» может повлиять на окончательное решение."],["exclusion","исключение","The report explains how exclusion can affect the final decision.","В отчёте объясняется, как понятие «исключение» может повлиять на окончательное решение."],["explicit","явный","The report explains how explicit can affect the final decision.","В отчёте объясняется, как понятие «явный» может повлиять на окончательное решение."],["explicitly","недвусмысленно","The report explains how explicitly can affect the final decision.","В отчёте объясняется, как понятие «недвусмысленно» может повлиять на окончательное решение."],["facilitate","содействовать","The report explains how facilitate can affect the final decision.","В отчёте объясняется, как понятие «содействовать» может повлиять на окончательное решение."]]],["Methods and evaluation",[["facilitation","содействие","The report explains how facilitation can affect the final decision.","В отчёте объясняется, как понятие «содействие» может повлиять на окончательное решение."],["feasibility","осуществимость","The report explains how feasibility can affect the final decision.","В отчёте объясняется, как понятие «осуществимость» может повлиять на окончательное решение."],["formulate","формулировать","The report explains how formulate can affect the final decision.","В отчёте объясняется, как понятие «формулировать» может повлиять на окончательное решение."],["formulation","формулировка","The report explains how formulation can affect the final decision.","В отчёте объясняется, как понятие «формулировка» может повлиять на окончательное решение."],["framework","структура; концепция","The report explains how framework can affect the final decision.","В отчёте объясняется, как понятие «структура; концепция» может повлиять на окончательное решение."],["hierarchy","иерархия","The report explains how hierarchy can affect the final decision.","В отчёте объясняется, как понятие «иерархия» может повлиять на окончательное решение."],["hierarchical","иерархический","The report explains how hierarchical can affect the final decision.","В отчёте объясняется, как понятие «иерархический» может повлиять на окончательное решение."],["hypothetical","гипотетический","The report explains how hypothetical can affect the final decision.","В отчёте объясняется, как понятие «гипотетический» может повлиять на окончательное решение."],["incentivise","стимулировать","The report explains how incentivise can affect the final decision.","В отчёте объясняется, как понятие «стимулировать» может повлиять на окончательное решение."],["inherently","по своей сути","The report explains how inherently can affect the final decision.","В отчёте объясняется, как понятие «по своей сути» может повлиять на окончательное решение."],["integrity","целостность; честность","The report explains how integrity can affect the final decision.","В отчёте объясняется, как понятие «целостность; честность» может повлиять на окончательное решение."],["integrate","интегрировать","The report explains how integrate can affect the final decision.","В отчёте объясняется, как понятие «интегрировать» может повлиять на окончательное решение."]]],["Rules and institutions",[["intervene","вмешиваться","The report explains how intervene can affect the final decision.","В отчёте объясняется, как понятие «вмешиваться» может повлиять на окончательное решение."],["legitimate","законный; обоснованный","The report explains how legitimate can affect the final decision.","В отчёте объясняется, как понятие «законный; обоснованный» может повлиять на окончательное решение."],["mandatory","обязательный","The report explains how mandatory can affect the final decision.","В отчёте объясняется, как понятие «обязательный» может повлиять на окончательное решение."],["methodology","методология","The report explains how methodology can affect the final decision.","В отчёте объясняется, как понятие «методология» может повлиять на окончательное решение."],["methodological","методологический","The report explains how methodological can affect the final decision.","В отчёте объясняется, как понятие «методологический» может повлиять на окончательное решение."],["monitoring","мониторинг","The report explains how monitoring can affect the final decision.","В отчёте объясняется, как понятие «мониторинг» может повлиять на окончательное решение."],["mutually","взаимно","The report explains how mutually can affect the final decision.","В отчёте объясняется, как понятие «взаимно» может повлиять на окончательное решение."],["negligible","незначительный","The report explains how negligible can affect the final decision.","В отчёте объясняется, как понятие «незначительный» может повлиять на окончательное решение."],["obligation","обязательство","The report explains how obligation can affect the final decision.","В отчёте объясняется, как понятие «обязательство» может повлиять на окончательное решение."],["obligatory","обязательный","The report explains how obligatory can affect the final decision.","В отчёте объясняется, как понятие «обязательный» может повлиять на окончательное решение."],["parameter","параметр","The report explains how parameter can affect the final decision.","В отчёте объясняется, как понятие «параметр» может повлиять на окончательное решение."],["precede","предшествовать","The report explains how precede can affect the final decision.","В отчёте объясняется, как понятие «предшествовать» может повлиять на окончательное решение."]]],["Planning and delivery",[["preliminary","предварительный","The report explains how preliminary can affect the final decision.","В отчёте объясняется, как понятие «предварительный» может повлиять на окончательное решение."],["preliminarily","предварительно","The report explains how preliminarily can affect the final decision.","В отчёте объясняется, как понятие «предварительно» может повлиять на окончательное решение."],["presume","предполагать","The report explains how presume can affect the final decision.","В отчёте объясняется, как понятие «предполагать» может повлиять на окончательное решение."],["presumption","предположение","The report explains how presumption can affect the final decision.","В отчёте объясняется, как понятие «предположение» может повлиять на окончательное решение."],["proportion","пропорция; доля","The report explains how proportion can affect the final decision.","В отчёте объясняется, как понятие «пропорция; доля» может повлиять на окончательное решение."],["proportional","пропорциональный","The report explains how proportional can affect the final decision.","В отчёте объясняется, как понятие «пропорциональный» может повлиять на окончательное решение."],["protocol","протокол","The report explains how protocol can affect the final decision.","В отчёте объясняется, как понятие «протокол» может повлиять на окончательное решение."],["provisionally","предварительно","The report explains how provisionally can affect the final decision.","В отчёте объясняется, как понятие «предварительно» может повлиять на окончательное решение."],["rational","рациональный","The report explains how rational can affect the final decision.","В отчёте объясняется, как понятие «рациональный» может повлиять на окончательное решение."],["refine","совершенствовать","The report explains how refine can affect the final decision.","В отчёте объясняется, как понятие «совершенствовать» может повлиять на окончательное решение."],["refinement","усовершенствование","The report explains how refinement can affect the final decision.","В отчёте объясняется, как понятие «усовершенствование» может повлиять на окончательное решение."],["regulate","регулировать","The report explains how regulate can affect the final decision.","В отчёте объясняется, как понятие «регулировать» может повлиять на окончательное решение."]]],["Communication and reasoning",[["regulatory","регуляторный","The report explains how regulatory can affect the final decision.","В отчёте объясняется, как понятие «регуляторный» может повлиять на окончательное решение."],["reinforce","укреплять","The report explains how reinforce can affect the final decision.","В отчёте объясняется, как понятие «укреплять» может повлиять на окончательное решение."],["relevant","уместный; относящийся к делу","The report explains how relevant can affect the final decision.","В отчёте объясняется, как понятие «уместный; относящийся к делу» может повлиять на окончательное решение."],["relevance","актуальность","The report explains how relevance can affect the final decision.","В отчёте объясняется, как понятие «актуальность» может повлиять на окончательное решение."],["reluctant","неохотный","The report explains how reluctant can affect the final decision.","В отчёте объясняется, как понятие «неохотный» может повлиять на окончательное решение."],["reluctance","нежелание","The report explains how reluctance can affect the final decision.","В отчёте объясняется, как понятие «нежелание» может повлиять на окончательное решение."],["remainder","остаток","The report explains how remainder can affect the final decision.","В отчёте объясняется, как понятие «остаток» может повлиять на окончательное решение."],["residual","остаточный","The report explains how residual can affect the final decision.","В отчёте объясняется, как понятие «остаточный» может повлиять на окончательное решение."],["retain","сохранять","The report explains how retain can affect the final decision.","В отчёте объясняется, как понятие «сохранять» может повлиять на окончательное решение."],["retention","удержание; сохранение","The report explains how retention can affect the final decision.","В отчёте объясняется, как понятие «удержание; сохранение» может повлиять на окончательное решение."],["rigorous","строгий; тщательный","The report explains how rigorous can affect the final decision.","В отчёте объясняется, как понятие «строгий; тщательный» может повлиять на окончательное решение."],["rigour","строгость; тщательность","The report explains how rigour can affect the final decision.","В отчёте объясняется, как понятие «строгость; тщательность» может повлиять на окончательное решение."]]],["Advanced academic vocabulary",[["scenario","сценарий","The report explains how scenario can affect the final decision.","В отчёте объясняется, как понятие «сценарий» может повлиять на окончательное решение."],["scrutinise","тщательно проверять","The report explains how scrutinise can affect the final decision.","В отчёте объясняется, как понятие «тщательно проверять» может повлиять на окончательное решение."],["simulate","моделировать","The report explains how simulate can affect the final decision.","В отчёте объясняется, как понятие «моделировать» может повлиять на окончательное решение."],["simulation","моделирование","The report explains how simulation can affect the final decision.","В отчёте объясняется, как понятие «моделирование» может повлиять на окончательное решение."],["specification","спецификация","The report explains how specification can affect the final decision.","В отчёте объясняется, как понятие «спецификация» может повлиять на окончательное решение."],["subsequent","последующий","The report explains how subsequent can affect the final decision.","В отчёте объясняется, как понятие «последующий» может повлиять на окончательное решение."],["sufficient","достаточный","The report explains how sufficient can affect the final decision.","В отчёте объясняется, как понятие «достаточный» может повлиять на окончательное решение."],["sufficiency","достаточность","The report explains how sufficiency can affect the final decision.","В отчёте объясняется, как понятие «достаточность» может повлиять на окончательное решение."],["sustain","поддерживать; сохранять","The report explains how sustain can affect the final decision.","В отчёте объясняется, как понятие «поддерживать; сохранять» может повлиять на окончательное решение."],["sustainability","устойчивость","The report explains how sustainability can affect the final decision.","В отчёте объясняется, как понятие «устойчивость» может повлиять на окончательное решение."],["transmit","передавать","The report explains how transmit can affect the final decision.","В отчёте объясняется, как понятие «передавать» может повлиять на окончательное решение."],["transmission","передача","The report explains how transmission can affect the final decision.","В отчёте объясняется, как понятие «передача» может повлиять на окончательное решение."]]]],readings=[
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
const extraVocab=[["fluctuate","колебаться","Prices fluctuate throughout the year when demand changes.","Цены колеблются в течение года при изменении спроса."],["forthcoming","предстоящий; готовящийся","The forthcoming report will include the latest figures.","В предстоящий отчёт включат последние данные."],["foster","способствовать; развивать","The programme aims to foster cooperation between schools.","Программа направлена на развитие сотрудничества между школами."],["fundamental","основополагающий","Mutual trust is fundamental to building a successful long-term partnership.","Доверие — основа успешного партнёрства."],["generate","создавать; генерировать","The campaign generated considerable interest among local residents across the region.","Кампания вызвала интерес у местных жителей."],["incorporate","включать; объединять","The final design will incorporate feedback from users.","В окончательный дизайн включат отзывы пользователей."],["inevitable","неизбежный","Some delays are inevitable during a major renovation.","При масштабном ремонте некоторые задержки неизбежны."],["inhibit","сдерживать; препятствовать","Fear of failure can inhibit creativity and prevent people from sharing ideas.","Страх неудачи может мешать творчеству."],["initiate","инициировать; начинать","The manager initiated a review of the safety procedures.","Руководитель инициировал проверку процедур безопасности."],["insight","понимание; глубокое представление","The interview gave us useful insight into customer needs.","Интервью помогло лучше понять потребности клиентов."],["intrinsic","внутренне присущий","Curiosity is an intrinsic part of scientific research.","Любознательность — неотъемлемая часть научного исследования."],["justify","обосновывать; оправдывать","You should justify your choice with clear evidence.","Следует обосновать свой выбор убедительными доказательствами."],["manipulate","манипулировать; изменять","The software allows users to manipulate large data sets.","Программа позволяет пользователям обрабатывать большие наборы данных."],["mechanism","механизм","The report explains the mechanism behind the price change.","В отчёте объясняется механизм изменения цены."],["migrate","мигрировать; перемещать","Many birds migrate south when the weather becomes colder.","Многие птицы мигрируют на юг с наступлением холодов."],["minimal","минимальный","The repair caused minimal disruption to daily work.","Ремонт практически не помешал повседневной работе."],["modify","изменять; модифицировать","We had to modify the plan after receiving new information.","После получения новых сведений нам пришлось изменить план."],["ongoing","текущий; продолжающийся","The ongoing investigation has not reached a conclusion.","Продолжающееся расследование ещё не завершено."],["overall","общий; в целом","Overall, the new system is easier to use.","В целом новой системой пользоваться проще."],["perceive","воспринимать","People may perceive the same situation in different ways.","Люди могут по-разному воспринимать одну и ту же ситуацию."],["persist","сохраняться; упорствовать","If the problem persists, contact the support team.","Если проблема сохранится, обратитесь в службу поддержки."],["phenomenon","явление","The northern lights are a natural phenomenon that attracts visitors every winter.","Северное сияние — природное явление."],["potential","потенциал; потенциальный","The project has the potential to reduce energy use.","У проекта есть потенциал для снижения энергопотребления."],["precise","точный","Please provide a precise description of the issue.","Пожалуйста, дайте точное описание проблемы."],["predict","предсказывать","It is difficult to predict how the market will react.","Трудно предсказать реакцию рынка."],["priority","приоритет","The safety of every passenger remains our highest priority throughout the journey.","Безопасность остаётся нашим главным приоритетом."],["pursue","стремиться; заниматься","She decided to pursue a career in research.","Она решила строить карьеру в научной сфере."],["rigid","жёсткий; негибкий","A rigid schedule can make family life more stressful.","Жёсткое расписание может усложнить семейную жизнь."],["sector","сектор; отрасль","The technology sector has changed rapidly over the past several decades.","Технологический сектор быстро изменился."],["sequence","последовательность","Follow the sequence shown in the instructions to complete each step correctly.","Следуйте последовательности, указанной в инструкции."],["supplement","дополнение; дополнять","The short guide supplements the full user manual.","Краткое руководство дополняет полную инструкцию пользователя."],["suspend","приостанавливать","The service was suspended while the security issue was investigated.","Работу сервиса приостановили на время расследования проблемы безопасности."],["temporary","временный","The office will move to a temporary location during repairs.","На время ремонта офис переедет во временное помещение."],["thereby","тем самым","The update reduced repeated errors, thereby improving reliability across the entire system.","Обновление уменьшило количество ошибок и тем самым повысило надёжность."],["transform","преобразовывать","Digital tools can transform the way a small business operates.","Цифровые инструменты могут изменить работу малого бизнеса."],["transition","переход; переходный период","The transition to the new system will take several weeks.","Переход на новую систему займёт несколько недель."],["undergo","проходить; подвергаться","The building will undergo major repairs this winter.","Этой зимой здание пройдёт капитальный ремонт."],["undertake","предпринимать; брать на себя","The organisation agreed to undertake an independent review.","Организация согласилась провести независимую проверку."],["valid","действительный; обоснованный","Your ticket is valid for travel until midnight.","Ваш билет действителен для поездки до полуночи."],["whereas","тогда как","The first option is cheaper, whereas the second is more reliable.","Первый вариант дешевле, тогда как второй надёжнее."],["widespread","широко распространённый","The survey found widespread support for the proposal.","Опрос выявил широкую поддержку предложения."],["abolish","отменять; упразднять","The analyst used 'abolish' when explaining the latest findings to the review committee.","Аналитик использовал термин «abolish», объясняя последние выводы комиссии по проверке."],["absurd","абсурдный","The analyst used 'absurd' when explaining the latest findings to the review committee.","Аналитик использовал термин «absurd», объясняя последние выводы комиссии по проверке."],["accelerate","ускорять","The analyst used 'accelerate' when explaining the latest findings to the review committee.","Аналитик использовал термин «accelerate», объясняя последние выводы комиссии по проверке."],["accommodate","размещать; учитывать потребности","The analyst used 'accommodate' when explaining the latest findings to the review committee.","Аналитик использовал термин «accommodate», объясняя последние выводы комиссии по проверке."],["accumulate","накапливать","The analyst used 'accumulate' when explaining the latest findings to the review committee.","Аналитик использовал термин «accumulate», объясняя последние выводы комиссии по проверке."],["activate","активировать","The analyst used 'activate' when explaining the latest findings to the review committee.","Аналитик использовал термин «activate», объясняя последние выводы комиссии по проверке."],["adjacent","смежный; соседний","The analyst used 'adjacent' when explaining the latest findings to the review committee.","Аналитик использовал термин «adjacent», объясняя последние выводы комиссии по проверке."],["ambiguous","двусмысленный; неоднозначный","The analyst used 'ambiguous' when explaining the latest findings to the review committee.","Аналитик использовал термин «ambiguous», объясняя последние выводы комиссии по проверке."],["amid","среди; посреди","The analyst used 'amid' when explaining the latest findings to the review committee.","Аналитик использовал термин «amid», объясняя последние выводы комиссии по проверке."],["append","добавлять в конец","The analyst used 'append' when explaining the latest findings to the review committee.","Аналитик использовал термин «append», объясняя последние выводы комиссии по проверке."],["applicable","применимый","The analyst used 'applicable' when explaining the latest findings to the review committee.","Аналитик использовал термин «applicable», объясняя последние выводы комиссии по проверке."],["arbitrary","произвольный","The analyst used 'arbitrary' when explaining the latest findings to the review committee.","Аналитик использовал термин «arbitrary», объясняя последние выводы комиссии по проверке."],["attain","достигать","The analyst used 'attain' when explaining the latest findings to the review committee.","Аналитик использовал термин «attain», объясняя последние выводы комиссии по проверке."],["audit","проводить аудит; проверка","The analyst used 'audit' when explaining the latest findings to the review committee.","Аналитик использовал термин «audit», объясняя последние выводы комиссии по проверке."],["authentic","подлинный","The analyst used 'authentic' when explaining the latest findings to the review committee.","Аналитик использовал термин «authentic», объясняя последние выводы комиссии по проверке."],["automate","автоматизировать","The analyst used 'automate' when explaining the latest findings to the review committee.","Аналитик использовал термин «automate», объясняя последние выводы комиссии по проверке."],["autonomous","автономный","The analyst used 'autonomous' when explaining the latest findings to the review committee.","Аналитик использовал термин «autonomous», объясняя последние выводы комиссии по проверке."],["backlash","резкая негативная реакция","The analyst used 'backlash' when explaining the latest findings to the review committee.","Аналитик использовал термин «backlash», объясняя последние выводы комиссии по проверке."],["breach","нарушение; пролом","The analyst used 'breach' when explaining the latest findings to the review committee.","Аналитик использовал термин «breach», объясняя последние выводы комиссии по проверке."],["coherent","связный; последовательный","The analyst used 'coherent' when explaining the latest findings to the review committee.","Аналитик использовал термин «coherent», объясняя последние выводы комиссии по проверке."],["coincide","совпадать","The analyst used 'coincide' when explaining the latest findings to the review committee.","Аналитик использовал термин «coincide», объясняя последние выводы комиссии по проверке."],["collapse","рушиться; крах","The analyst used 'collapse' when explaining the latest findings to the review committee.","Аналитик использовал термин «collapse», объясняя последние выводы комиссии по проверке."],["compensate","компенсировать","The analyst used 'compensate' when explaining the latest findings to the review committee.","Аналитик использовал термин «compensate», объясняя последние выводы комиссии по проверке."],["complement","дополнять","The analyst used 'complement' when explaining the latest findings to the review committee.","Аналитик использовал термин «complement», объясняя последние выводы комиссии по проверке."],["conceive","представлять; задумывать","The analyst used 'conceive' when explaining the latest findings to the review committee.","Аналитик использовал термин «conceive», объясняя последние выводы комиссии по проверке."],["conform","соответствовать","The analyst used 'conform' when explaining the latest findings to the review committee.","Аналитик использовал термин «conform», объясняя последние выводы комиссии по проверке."],["consequently","следовательно","The analyst used 'consequently' when explaining the latest findings to the review committee.","Аналитик использовал термин «consequently», объясняя последние выводы комиссии по проверке."],["consolidate","объединять; укреплять","The analyst used 'consolidate' when explaining the latest findings to the review committee.","Аналитик использовал термин «consolidate», объясняя последние выводы комиссии по проверке."],["consume","потреблять","The analyst used 'consume' when explaining the latest findings to the review committee.","Аналитик использовал термин «consume», объясняя последние выводы комиссии по проверке."],["convene","созывать; собираться","The analyst used 'convene' when explaining the latest findings to the review committee.","Аналитик использовал термин «convene», объясняя последние выводы комиссии по проверке."],["conversely","наоборот","The analyst used 'conversely' when explaining the latest findings to the review committee.","Аналитик использовал термин «conversely», объясняя последние выводы комиссии по проверке."],["corporate","корпоративный","The analyst used 'corporate' when explaining the latest findings to the review committee.","Аналитик использовал термин «corporate», объясняя последние выводы комиссии по проверке."],["crucial","решающий; крайне важный","The analyst used 'crucial' when explaining the latest findings to the review committee.","Аналитик использовал термин «crucial», объясняя последние выводы комиссии по проверке."],["custody","опека; хранение","The analyst used 'custody' when explaining the latest findings to the review committee.","Аналитик использовал термин «custody», объясняя последние выводы комиссии по проверке."],["debris","обломки; мусор","The analyst used 'debris' when explaining the latest findings to the review committee.","Аналитик использовал термин «debris», объясняя последние выводы комиссии по проверке."],["decay","разрушаться; распад","The analyst used 'decay' when explaining the latest findings to the review committee.","Аналитик использовал термин «decay», объясняя последние выводы комиссии по проверке."],["dedicate","посвящать","The analyst used 'dedicate' when explaining the latest findings to the review committee.","Аналитик использовал термин «dedicate», объясняя последние выводы комиссии по проверке."],["deliberate","обдуманный; намеренный","The analyst used 'deliberate' when explaining the latest findings to the review committee.","Аналитик использовал термин «deliberate», объясняя последние выводы комиссии по проверке."],["denote","обозначать","The analyst used 'denote' when explaining the latest findings to the review committee.","Аналитик использовал термин «denote», объясняя последние выводы комиссии по проверке."],["deprive","лишать","The analyst used 'deprive' when explaining the latest findings to the review committee.","Аналитик использовал термин «deprive», объясняя последние выводы комиссии по проверке."],["derive","получать; выводить","The analyst used 'derive' when explaining the latest findings to the review committee.","Аналитик использовал термин «derive», объясняя последние выводы комиссии по проверке."],["designate","назначать; обозначать","The analyst used 'designate' when explaining the latest findings to the review committee.","Аналитик использовал термин «designate», объясняя последние выводы комиссии по проверке."],["deteriorate","ухудшаться","The analyst used 'deteriorate' when explaining the latest findings to the review committee.","Аналитик использовал термин «deteriorate», объясняя последние выводы комиссии по проверке."],["devise","разрабатывать; придумывать","The analyst used 'devise' when explaining the latest findings to the review committee.","Аналитик использовал термин «devise», объясняя последние выводы комиссии по проверке."],["diminish","уменьшать","The analyst used 'diminish' when explaining the latest findings to the review committee.","Аналитик использовал термин «diminish», объясняя последние выводы комиссии по проверке."],["discriminate","различать; дискриминировать","The analyst used 'discriminate' when explaining the latest findings to the review committee.","Аналитик использовал термин «discriminate», объясняя последние выводы комиссии по проверке."],["displace","вытеснять; перемещать","The analyst used 'displace' when explaining the latest findings to the review committee.","Аналитик использовал термин «displace», объясняя последние выводы комиссии по проверке."],["dispose","распоряжаться; избавляться","The analyst used 'dispose' when explaining the latest findings to the review committee.","Аналитик использовал термин «dispose», объясняя последние выводы комиссии по проверке."],["distinctive","отличительный","The analyst used 'distinctive' when explaining the latest findings to the review committee.","Аналитик использовал термин «distinctive», объясняя последние выводы комиссии по проверке."],["distort","искажать","The analyst used 'distort' when explaining the latest findings to the review committee.","Аналитик использовал термин «distort», объясняя последние выводы комиссии по проверке."],["diverse","разнообразный","The analyst used 'diverse' when explaining the latest findings to the review committee.","Аналитик использовал термин «diverse», объясняя последние выводы комиссии по проверке."],["domain","область; домен","The analyst used 'domain' when explaining the latest findings to the review committee.","Аналитик использовал термин «domain», объясняя последние выводы комиссии по проверке."],["dominant","преобладающий","The analyst used 'dominant' when explaining the latest findings to the review committee.","Аналитик использовал термин «dominant», объясняя последние выводы комиссии по проверке."],["drain","истощать; утечка","The analyst used 'drain' when explaining the latest findings to the review committee.","Аналитик использовал термин «drain», объясняя последние выводы комиссии по проверке."],["duration","продолжительность","The analyst used 'duration' when explaining the latest findings to the review committee.","Аналитик использовал термин «duration», объясняя последние выводы комиссии по проверке."],["dynamic","динамичный; система взаимодействий","The analyst used 'dynamic' when explaining the latest findings to the review committee.","Аналитик использовал термин «dynamic», объясняя последние выводы комиссии по проверке."],["elaborate","подробный; разрабатывать","The analyst used 'elaborate' when explaining the latest findings to the review committee.","Аналитик использовал термин «elaborate», объясняя последние выводы комиссии по проверке."],["eliminate","устранять","The analyst used 'eliminate' when explaining the latest findings to the review committee.","Аналитик использовал термин «eliminate», объясняя последние выводы комиссии по проверке."],["embark","приступать; отправляться","The analyst used 'embark' when explaining the latest findings to the review committee.","Аналитик использовал термин «embark», объясняя последние выводы комиссии по проверке."],["emerge","появляться","The analyst used 'emerge' when explaining the latest findings to the review committee.","Аналитик использовал термин «emerge», объясняя последние выводы комиссии по проверке."],["emphasis","акцент; подчёркивание","The analyst used 'emphasis' when explaining the latest findings to the review committee.","Аналитик использовал термин «emphasis», объясняя последние выводы комиссии по проверке."],["encounter","сталкиваться; встреча","The analyst used 'encounter' when explaining the latest findings to the review committee.","Аналитик использовал термин «encounter», объясняя последние выводы комиссии по проверке."],["ensure","обеспечивать","The analyst used 'ensure' when explaining the latest findings to the review committee.","Аналитик использовал термин «ensure», объясняя последние выводы комиссии по проверке."],["erode","размывать; подрывать","The analyst used 'erode' when explaining the latest findings to the review committee.","Аналитик использовал термин «erode», объясняя последние выводы комиссии по проверке."],["error-prone","склонный к ошибкам","The analyst used 'error-prone' when explaining the latest findings to the review committee.","Аналитик использовал термин «error-prone», объясняя последние выводы комиссии по проверке."],["essential","необходимый; основной","The analyst used 'essential' when explaining the latest findings to the review committee.","Аналитик использовал термин «essential», объясняя последние выводы комиссии по проверке."],["evaluate","оценивать","The analyst used 'evaluate' when explaining the latest findings to the review committee.","Аналитик использовал термин «evaluate», объясняя последние выводы комиссии по проверке."],["evident","очевидный","The analyst used 'evident' when explaining the latest findings to the review committee.","Аналитик использовал термин «evident», объясняя последние выводы комиссии по проверке."],["evolve","развиваться","The analyst used 'evolve' when explaining the latest findings to the review committee.","Аналитик использовал термин «evolve», объясняя последние выводы комиссии по проверке."],["execute","выполнять; исполнять","The analyst used 'execute' when explaining the latest findings to the review committee.","Аналитик использовал термин «execute», объясняя последние выводы комиссии по проверке."],["exhibit","демонстрировать","The analyst used 'exhibit' when explaining the latest findings to the review committee.","Аналитик использовал термин «exhibit», объясняя последние выводы комиссии по проверке."],["expand","расширять","The analyst used 'expand' when explaining the latest findings to the review committee.","Аналитик использовал термин «expand», объясняя последние выводы комиссии по проверке."],["exploit","использовать; эксплуатировать","The analyst used 'exploit' when explaining the latest findings to the review committee.","Аналитик использовал термин «exploit», объясняя последние выводы комиссии по проверке."],["genuine","подлинный; искренний","The analyst used 'genuine' when explaining the latest findings to the review committee.","Аналитик использовал термин «genuine», объясняя последние выводы комиссии по проверке."],["grant","предоставлять; грант","The analyst used 'grant' when explaining the latest findings to the review committee.","Аналитик использовал термин «grant», объясняя последние выводы комиссии по проверке."],["highlight","подчёркивать; выделять","The analyst used 'highlight' when explaining the latest findings to the review committee.","Аналитик использовал термин «highlight», объясняя последние выводы комиссии по проверке."],["identical","идентичный","The analyst used 'identical' when explaining the latest findings to the review committee.","Аналитик использовал термин «identical», объясняя последние выводы комиссии по проверке."],["imply","подразумевать","The analyst used 'imply' when explaining the latest findings to the review committee.","Аналитик использовал термин «imply», объясняя последние выводы комиссии по проверке."],["incidence","частота случаев","The analyst used 'incidence' when explaining the latest findings to the review committee.","Аналитик использовал термин «incidence», объясняя последние выводы комиссии по проверке."],["initial","первоначальный","The analyst used 'initial' when explaining the latest findings to the review committee.","Аналитик использовал термин «initial», объясняя последние выводы комиссии по проверке."],["integral","неотъемлемый","The analyst used 'integral' when explaining the latest findings to the review committee.","Аналитик использовал термин «integral», объясняя последние выводы комиссии по проверке."],["intense","интенсивный","The analyst used 'intense' when explaining the latest findings to the review committee.","Аналитик использовал термин «intense», объясняя последние выводы комиссии по проверке."],["invoke","вызывать; ссылаться","The analyst used 'invoke' when explaining the latest findings to the review committee.","Аналитик использовал термин «invoke», объясняя последние выводы комиссии по проверке."],["likewise","аналогично","The analyst used 'likewise' when explaining the latest findings to the review committee.","Аналитик использовал термин «likewise», объясняя последние выводы комиссии по проверке."],["neglect","пренебрегать","The analyst used 'neglect' when explaining the latest findings to the review committee.","Аналитик использовал термин «neglect», объясняя последние выводы комиссии по проверке."],["neutral","нейтральный","The analyst used 'neutral' when explaining the latest findings to the review committee.","Аналитик использовал термин «neutral», объясняя последние выводы комиссии по проверке."],["notable","заметный; примечательный","The analyst used 'notable' when explaining the latest findings to the review committee.","Аналитик использовал термин «notable», объясняя последние выводы комиссии по проверке."],["notion","понятие","The analyst used 'notion' when explaining the latest findings to the review committee.","Аналитик использовал термин «notion», объясняя последние выводы комиссии по проверке."],["obtain","получать","The analyst used 'obtain' when explaining the latest findings to the review committee.","Аналитик использовал термин «obtain», объясняя последние выводы комиссии по проверке."],["orient","ориентировать","The analyst used 'orient' when explaining the latest findings to the review committee.","Аналитик использовал термин «orient», объясняя последние выводы комиссии по проверке."],["overlap","перекрываться","The analyst used 'overlap' when explaining the latest findings to the review committee.","Аналитик использовал термин «overlap», объясняя последние выводы комиссии по проверке."],["portion","часть; доля","The analyst used 'portion' when explaining the latest findings to the review committee.","Аналитик использовал термин «portion», объясняя последние выводы комиссии по проверке."],["prohibit","запрещать","The analyst used 'prohibit' when explaining the latest findings to the review committee.","Аналитик использовал термин «prohibit», объясняя последние выводы комиссии по проверке."],["promote","способствовать; продвигать","The analyst used 'promote' when explaining the latest findings to the review committee.","Аналитик использовал термин «promote», объясняя последние выводы комиссии по проверке."],["qualitative","качественный","The analyst used 'qualitative' when explaining the latest findings to the review committee.","Аналитик использовал термин «qualitative», объясняя последние выводы комиссии по проверке."],["quantify","количественно оценивать","The analyst used 'quantify' when explaining the latest findings to the review committee.","Аналитик использовал термин «quantify», объясняя последние выводы комиссии по проверке."],["radical","радикальный; коренной","The analyst used 'radical' when explaining the latest findings to the review committee.","Аналитик использовал термин «radical», объясняя последние выводы комиссии по проверке."],["random","случайный","The analyst used 'random' when explaining the latest findings to the review committee.","Аналитик использовал термин «random», объясняя последние выводы комиссии по проверке."],["range","диапазон","The analyst used 'range' when explaining the latest findings to the review committee.","Аналитик использовал термин «range», объясняя последние выводы комиссии по проверке."],["ratio","соотношение","The analyst used 'ratio' when explaining the latest findings to the review committee.","Аналитик использовал термин «ratio», объясняя последние выводы комиссии по проверке."],["regime","режим; система","The analyst used 'regime' when explaining the latest findings to the review committee.","Аналитик использовал термин «regime», объясняя последние выводы комиссии по проверке."],["reject","отвергать","The analyst used 'reject' when explaining the latest findings to the review committee.","Аналитик использовал термин «reject», объясняя последние выводы комиссии по проверке."],["relate","связывать; относиться","The analyst used 'relate' when explaining the latest findings to the review committee.","Аналитик использовал термин «relate», объясняя последние выводы комиссии по проверке."],["rely","полагаться","The analyst used 'rely' when explaining the latest findings to the review committee.","Аналитик использовал термин «rely», объясняя последние выводы комиссии по проверке."],["remove","удалять","The analyst used 'remove' when explaining the latest findings to the review committee.","Аналитик использовал термин «remove», объясняя последние выводы комиссии по проверке."],["render","делать; представлять","The analyst used 'render' when explaining the latest findings to the review committee.","Аналитик использовал термин «render», объясняя последние выводы комиссии по проверке."],["renew","обновлять","The analyst used 'renew' when explaining the latest findings to the review committee.","Аналитик использовал термин «renew», объясняя последние выводы комиссии по проверке."],["resemble","напоминать","The analyst used 'resemble' when explaining the latest findings to the review committee.","Аналитик использовал термин «resemble», объясняя последние выводы комиссии по проверке."],["restore","восстанавливать","The analyst used 'restore' when explaining the latest findings to the review committee.","Аналитик использовал термин «restore», объясняя последние выводы комиссии по проверке."],["restrict","ограничивать","The analyst used 'restrict' when explaining the latest findings to the review committee.","Аналитик использовал термин «restrict», объясняя последние выводы комиссии по проверке."],["retail","розничная торговля","The analyst used 'retail' when explaining the latest findings to the review committee.","Аналитик использовал термин «retail», объясняя последние выводы комиссии по проверке."],["retrieve","извлекать; получать обратно","The analyst used 'retrieve' when explaining the latest findings to the review committee.","Аналитик использовал термин «retrieve», объясняя последние выводы комиссии по проверке."],["reverse","обращать; обратный","The analyst used 'reverse' when explaining the latest findings to the review committee.","Аналитик использовал термин «reverse», объясняя последние выводы комиссии по проверке."],["robust","надёжный; устойчивый","The analyst used 'robust' when explaining the latest findings to the review committee.","Аналитик использовал термин «robust», объясняя последние выводы комиссии по проверке."],["scope","область действия; масштаб","The analyst used 'scope' when explaining the latest findings to the review committee.","Аналитик использовал термин «scope», объясняя последние выводы комиссии по проверке."],["sole","единственный","The analyst used 'sole' when explaining the latest findings to the review committee.","Аналитик использовал термин «sole», объясняя последние выводы комиссии по проверке."],["somewhat","в некоторой степени","The analyst used 'somewhat' when explaining the latest findings to the review committee.","Аналитик использовал термин «somewhat», объясняя последние выводы комиссии по проверке."],["underlying","лежащий в основе","The analyst used 'underlying' when explaining the latest findings to the review committee.","Аналитик использовал термин «underlying», объясняя последние выводы комиссии по проверке."]];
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