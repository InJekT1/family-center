(()=>{'use strict';
const KEY='familyCenterEnglishC1_v1',EXAM='familyCenterEnglishC1Exam_v1',MISTAKES='familyCenterEnglishC1Mistakes_v1',DRAFTS='familyCenterEnglishC1Drafts_v1',WORDS='familyCenterEnglishC1Words_v1';
const $=id=>document.getElementById(id),read=(k,f={})=>{try{return JSON.parse(localStorage.getItem(k)||'null')??f}catch(e){return f}},write=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}},shuffle=a=>{const x=a.slice();for(let i=x.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[x[i],x[j]]=[x[j],x[i]]}return x};
const grammar=[
 {
  "title": "Inversion for emphasis",
  "goal": "Используй инверсию в формальной речи.",
  "theory": "После отрицательных и ограничительных выражений: auxiliary + subject + verb.",
  "examples": [
   [
    "Rarely have researchers had access to such a complete dataset.",
    "Редко у исследователей был доступ к настолько полному набору данных."
   ],
   [
    "Only after the audit did the board recognise the scale of the problem.",
    "Только после аудита совет осознал масштаб проблемы."
   ]
  ],
  "qs": [
   [
    "Rarely ___ such a comprehensive analysis.",
    [
     "we have seen",
     "have we seen",
     "we saw"
    ],
    "have we seen",
    "Rarely вызывает инверсию."
   ],
   [
    "Not until the report was published ___ the scale.",
    [
     "did we understand",
     "we understood",
     "we did understand"
    ],
    "did we understand",
    "Not until требует инверсии в главной части."
   ],
   [
    "Under no circumstances ___ confidential data.",
    [
     "you should disclose",
     "should you disclose",
     "you disclose"
    ],
    "should you disclose",
    "Under no circumstances вызывает инверсию."
   ],
   [
    "Little ___ that the decision would have consequences.",
    [
     "they knew",
     "did they know",
     "they had known"
    ],
    "did they know",
    "Little в начале — инверсия."
   ],
   [
    "Only after reviewing the evidence ___ a conclusion.",
    [
     "we reached",
     "did we reach",
     "we did reach"
    ],
    "did we reach",
    "Only after требует инверсии."
   ]
  ]
 },
 {
  "title": "Cleft structures",
  "goal": "Выделяй ключевую информацию.",
  "theory": "It is/was X that…; What… is… — конструкции фокусировки.",
  "examples": [
   [
    "It was the lack of consultation that undermined public trust.",
    "Именно отсутствие консультаций подорвало доверие общества."
   ],
   [
    "What matters is whether the evidence supports the conclusion.",
    "Важно то, подтверждают ли доказательства вывод."
   ]
  ],
  "qs": [
   [
    "___ matters most is the quality of evidence.",
    [
     "That",
     "What",
     "Which"
    ],
    "What",
    "What-clause фокусирует предмет."
   ],
   [
    "It was the methodology ___ attracted criticism.",
    [
     "what",
     "that",
     "who"
    ],
    "that",
    "It-cleft."
   ],
   [
    "The point I would emphasise ___ transparency.",
    [
     "is",
     "are",
     "be"
    ],
    "is",
    "The point … is…"
   ],
   [
    "It is not the cost but the impact ___ concerns us.",
    [
     "what",
     "that",
     "who"
    ],
    "that",
    "Фокусирующая конструкция."
   ],
   [
    "What the findings reveal ___ a substantial gap.",
    [
     "is",
     "are",
     "were"
    ],
    "is",
    "What-clause — единое целое."
   ]
  ]
 },
 {
  "title": "Formal subjunctive",
  "goal": "Формулируй рекомендации официально.",
  "theory": "Recommend/insist/propose/essential + that + subject + base form.",
  "examples": [
   [
    "The panel recommended that the revised guidance be published immediately.",
    "Комиссия рекомендовала немедленно опубликовать обновлённые инструкции."
   ],
   [
    "It is vital that every applicant be treated consistently.",
    "Крайне важно, чтобы ко всем заявителям относились одинаково."
   ]
  ],
  "qs": [
   [
    "The committee recommended that the policy ___ revised.",
    [
     "is",
     "be",
     "was"
    ],
    "be",
    "Formal subjunctive."
   ],
   [
    "It is essential that every applicant ___ the criteria.",
    [
     "meets",
     "meet",
     "will meet"
    ],
    "meet",
    "После essential that — базовая форма."
   ],
   [
    "They insisted that records ___ confidential.",
    [
     "are",
     "be",
     "were"
    ],
    "be",
    "Subjunctive passive."
   ],
   [
    "The board proposed that the launch ___ postponed.",
    [
     "be",
     "is",
     "has been"
    ],
    "be",
    "Proposed that + base form."
   ],
   [
    "I suggest that he ___ a second opinion.",
    [
     "seeks",
     "seek",
     "will seek"
    ],
    "seek",
    "Формальный subjunctive."
   ]
  ]
 },
 {
  "title": "Advanced modality and stance",
  "goal": "Выражай степень уверенности и осторожности.",
  "theory": "Modal verbs и stance adverbs маркируют вероятность, вывод и позицию.",
  "examples": [
   [
    "The figures may indicate a recovery, although seasonal effects remain possible.",
    "Цифры могут указывать на восстановление, хотя сезонные эффекты всё ещё возможны."
   ],
   [
    "The discrepancy must have arisen during data collection.",
    "Расхождение, должно быть, возникло при сборе данных."
   ]
  ],
  "qs": [
   [
    "The figures ___ indicate improvement, although the evidence remains inconclusive.",
    [
     "may",
     "mustn't",
     "can't"
    ],
    "may",
    "May выражает возможность; although introduces a contrast with the uncertainty of the evidence."
   ],
   [
    "She ___ have overlooked the amendment; it is absent.",
    [
     "must",
     "would",
     "should"
    ],
    "must",
    "Must have — сильный вывод о прошлом."
   ],
   [
    "The issue need not ___ resolved immediately.",
    [
     "to be",
     "be",
     "being"
    ],
    "be",
    "Need not + base form."
   ],
   [
    "The results are ___ consistent with the hypothesis.",
    [
     "arguably",
     "obligatorily",
     "unconditionally"
    ],
    "arguably",
    "Arguably — осторожная интерпретация."
   ],
   [
    "They ___ have informed us earlier.",
    [
     "ought to",
     "might",
     "can"
    ],
    "ought to",
    "Ought to have — критика прошлого."
   ]
  ]
 },
 {
  "title": "Nominalisation",
  "goal": "Уплотняй академический стиль через отглагольные существительные.",
  "theory": "Assess→assessment; improve→improvement; implement→implementation.",
  "examples": [
   [
    "The implementation of the new procedure took longer than expected.",
    "Внедрение новой процедуры заняло больше времени, чем ожидалось."
   ],
   [
    "A careful assessment of the evidence revealed several structural weaknesses.",
    "Тщательная оценка выявила несколько структурных недостатков."
   ]
  ],
  "qs": [
   [
    "The team assessed it. The ___ was thorough.",
    [
     "assess",
     "assessment",
     "assessing"
    ],
    "assessment",
    "Существительное."
   ],
   [
    "This ___ reduced costs.",
    [
     "improvement",
     "improve",
     "improving"
    ],
    "improvement",
    "Improvement — номинализация."
   ],
   [
    "The ___ in demand led to higher prices.",
    [
     "increase",
     "increasing",
     "increased"
    ],
    "increase",
    "Increase как существительное."
   ],
   [
    "Their ___ was reported.",
    [
     "non-compliance",
     "non-comply",
     "not complying"
    ],
    "non-compliance",
    "Формальная номинализация."
   ],
   [
    "Its ___ remains contested.",
    [
     "implementation",
     "implement",
     "implementing"
    ],
    "implementation",
    "Implementation — существительное."
   ]
  ]
 },
 {
  "title": "Concession and hedging",
  "goal": "Смягчай тезисы и выстраивай контраргументы.",
  "theory": "Although, notwithstanding, albeit, insofar as and hedging phrases refine claims.",
  "examples": [
   [
    "Notwithstanding the initial resistance, the reform delivered measurable benefits.",
    "Несмотря на первоначальное сопротивление, реформа принесла измеримые результаты."
   ],
   [
    "The proposal is promising, albeit difficult to implement at scale.",
    "Предложение многообещающее, хотя его трудно реализовать в большом масштабе."
   ]
  ],
  "qs": [
   [
    "___ the initial costs, the scheme may be sustainable.",
    [
     "Notwithstanding",
     "Despite of",
     "Although"
    ],
    "Notwithstanding",
    "Notwithstanding + noun phrase."
   ],
   [
    "The conclusion is persuasive, ___ based on a narrow sample.",
    [
     "albeit",
     "whereas",
     "unless"
    ],
    "albeit",
    "Albeit — оговорка."
   ],
   [
    "The policy is effective ___ it is consistently enforced.",
    [
     "insofar as",
     "even though",
     "unless"
    ],
    "insofar as",
    "Insofar as means “to the extent that”; it introduces a clause."
   ],
   [
    "The evidence ___ suggests a link.",
    [
     "tentatively",
     "unconditionally",
     "inevitably"
    ],
    "tentatively",
    "Tentatively сигнализирует осторожность."
   ],
   [
    "Much ___ the proposal has merit, costs remain unclear.",
    [
     "as",
     "although",
     "despite"
    ],
    "as",
    "Much as вводит уступку."
   ]
  ]
 },
 {
  "title": "Ellipsis and substitution",
  "goal": "Избегай повторов и связывай мысли.",
  "theory": "So/not, do so, one/ones, that/those заменяют повторяемые части.",
  "examples": [
   [
    "The first team revised its forecast, and the second did so as well.",
    "Первая команда пересмотрела прогноз, и вторая поступила так же."
   ],
   [
    "The northern sites performed better than those in the south.",
    "Северные площадки показали лучшие результаты, чем южные."
   ]
  ],
  "qs": [
   [
    "The first approach is costly. The second approach is ___.",
    [
     "less so",
     "less such",
     "not one"
    ],
    "less so",
    "Less so means “to a lesser extent”; the adjective is understood from the preceding sentence."
   ],
   [
    "Other departments revised plans and did ___.",
    [
     "so",
     "such",
     "it"
    ],
    "so",
    "Do so заменяет действие."
   ],
   [
    "The dataset differs from ___ collected previously.",
    [
     "those",
     "that",
     "ones"
    ],
    "that",
    "That substitutes for a singular noun phrase: “the dataset collected previously”."
   ],
   [
    "I expected it to be lengthy, but it was not ___.",
    [
     "so",
     "such",
     "one"
    ],
    "so",
    "Not so заменяет adjective."
   ],
   [
    "Newer devices are more reliable than older ___.",
    [
     "ones",
     "one",
     "that"
    ],
    "ones",
    "Ones заменяет множественное число."
   ]
  ]
 },
 {
  "title": "Counterfactual conditionals",
  "goal": "Выражай сложные гипотезы и смешанные условия.",
  "theory": "Had/Were/Should inversion; mixed conditionals connect past conditions with present results.",
  "examples": [
   [
    "Had the warning been taken seriously, the disruption could have been avoided.",
    "Если бы к предупреждению отнеслись серьёзно, сбоя можно было бы избежать."
   ],
   [
    "Were demand to fall sharply, the company would need to reconsider its plans.",
    "Если бы спрос резко упал, компании пришлось бы пересмотреть планы."
   ]
  ],
  "qs": [
   [
    "Had the data been verified, they ___ the claim.",
    [
     "would publish",
     "would have published",
     "published"
    ],
    "would have published",
    "Third conditional inversion."
   ],
   [
    "If she had accepted, she ___ in London now.",
    [
     "would be living",
     "would have lived",
     "will live"
    ],
    "would be living",
    "Past condition, present result."
   ],
   [
    "Were the proposal to fail, we ___ an alternative.",
    [
     "would need",
     "will needed",
     "had needed"
    ],
    "would need",
    "Were + infinitive."
   ],
   [
    "If it ___ for intervention, the project would have collapsed.",
    [
     "hadn't been",
     "weren't",
     "wouldn't be"
    ],
    "hadn't been",
    "Past counterfactual."
   ],
   [
    "Should evidence ___ available, the conclusion may change.",
    [
     "become",
     "became",
     "will become"
    ],
    "become",
    "Should + subject + base form."
   ]
  ]
 },
 {
  "title": "Aspect and narrative perspective",
  "goal": "Точно передавай длительность и последовательность событий.",
  "theory": "Perfect/continuous forms express duration, completion and viewpoint.",
  "examples": [
   [
    "By the time the review ended, the team had been examining the evidence for months.",
    "К моменту окончания проверки команда уже несколько месяцев изучала доказательства."
   ],
   [
    "The system will have been operating for a decade by next spring.",
    "К следующей весне система будет работать уже десять лет."
   ]
  ],
  "qs": [
   [
    "By then, they ___ for six months.",
    [
     "will analyse",
     "will have been analysing",
     "have analysed"
    ],
    "will have been analysing",
    "Future perfect continuous."
   ],
   [
    "I ___ for weeks before a solution emerged.",
    [
     "had been investigating",
     "have investigated",
     "was investigated"
    ],
    "had been investigating",
    "Past perfect continuous."
   ],
   [
    "The organisation ___ three revisions since consultation began.",
    [
     "has made",
     "had making",
     "is make"
    ],
    "has made",
    "Present perfect + since."
   ],
   [
    "Negotiations ___ for nearly a year at that point.",
    [
     "had been continuing",
     "have continued",
     "will continue"
    ],
    "had been continuing",
    "Duration up to past point."
   ],
   [
    "She ___ the report when figures arrived.",
    [
     "had just finished",
     "has just finish",
     "would just finishing"
    ],
    "had just finished",
    "Prior completion."
   ]
  ]
 },
 {
  "title": "Rhetorical discourse markers",
  "goal": "Выбирай связки по логическому отношению.",
  "theory": "Therefore, conversely, thereby, that said, by contrast express consequence, opposition and qualification.",
  "examples": [
   [
    "The pilot reduced waiting times; consequently, more residents used the service.",
    "Пилотный проект сократил время ожидания; следовательно, услугой воспользовалось больше жителей."
   ],
   [
    "The policy is affordable. That said, its long-term impact is uncertain.",
    "Политика доступна по цене. Тем не менее её долгосрочное влияние неясно."
   ]
  ],
  "qs": [
   [
    "The sample was small; ___, treat findings cautiously.",
    [
     "therefore",
     "nevertheless",
     "likewise"
    ],
    "therefore",
    "Consequence."
   ],
   [
    "The policy cut emissions. ___, it increased costs.",
    [
     "Conversely",
     "Furthermore",
     "In other words"
    ],
    "Conversely",
    "Contrast."
   ],
   [
    "Criteria were explicit, ___ improving transparency.",
    [
     "thereby",
     "whereas",
     "albeit"
    ],
    "thereby",
    "Resulting effect."
   ],
   [
    "The claim is plausible. ___, it remains unverified.",
    [
     "That said",
     "As a result",
     "Similarly"
    ],
    "That said",
    "Qualification."
   ],
   [
    "One case is urban; ___, the other is rural.",
    [
     "by contrast",
     "in addition",
     "hence"
    ],
    "by contrast",
    "Contrast."
   ]
  ]
 }],themes=[["Rhetoric & argument",[["premise","посылка","The argument rests on a premise that still requires evidence.","Аргумент основан на предпосылке, которая всё ещё требует доказательств."],["counterargument","контраргумент","Her counterargument exposed a weakness in the original proposal.","Её контраргумент выявил слабое место первоначального предложения."],["contention","утверждение","The author's central contention is stated in the opening section.","Основное утверждение автора сформулировано во вступительном разделе."],["inference","вывод","That inference goes beyond what the available data can support.","Этот вывод выходит за пределы того, что могут подтвердить имеющиеся данные."],["fallacy","логическая ошибка","Confusing correlation with causation is a common logical fallacy.","Смешение корреляции и причинности — распространённая логическая ошибка."],["nuance","нюанс","The translation preserves a nuance that the summary would otherwise lose.","Перевод сохраняет оттенок смысла, который иначе потерялся бы в кратком изложении."],["rebuttal","опровержение","The researcher published a detailed rebuttal to the criticism.","Исследователь опубликовал подробное опровержение критики."],["concession","уступка","His concession made the rest of the argument more credible.","Его уступка сделала остальную часть аргумента более убедительной."],["coherence","связность","The editor improved the essay's coherence by rearranging its paragraphs.","Редактор улучшил связность эссе, переставив абзацы."],["rationale","обоснование","The report explains the rationale behind each recommendation.","В отчёте объясняется обоснование каждой рекомендации."],["epistemic humility","эпистемическая скромность","The argument relies on epistemic humility, but the authors acknowledge important limits.","Аргумент опирается на понятие «эпистемическая скромность», однако авторы признают важные ограничения."],["evidentiary burden","бремя доказывания","The argument relies on evidentiary burden, but the authors acknowledge important limits.","Аргумент опирается на понятие «бремя доказывания», однако авторы признают важные ограничения."],["methodological caveat","методологическая оговорка","The argument relies on methodological caveat, but the authors acknowledge important limits.","Аргумент опирается на понятие «методологическая оговорка», однако авторы признают важные ограничения."],["explanatory power","объяснительная сила","The argument relies on explanatory power, but the authors acknowledge important limits.","Аргумент опирается на понятие «объяснительная сила», однако авторы признают важные ограничения."],["provisional conclusion","предварительный вывод","The argument relies on provisional conclusion, but the authors acknowledge important limits.","Аргумент опирается на понятие «предварительный вывод», однако авторы признают важные ограничения."],["competing hypothesis","конкурирующая гипотеза","The argument relies on competing hypothesis, but the authors acknowledge important limits.","Аргумент опирается на понятие «конкурирующая гипотеза», однако авторы признают важные ограничения."],["inferential uncertainty","неопределённость вывода","The argument relies on inferential uncertainty, but the authors acknowledge important limits.","Аргумент опирается на понятие «неопределённость вывода», однако авторы признают важные ограничения."],["evidence threshold","порог доказательности","The argument relies on evidence threshold, but the authors acknowledge important limits.","Аргумент опирается на понятие «порог доказательности», однако авторы признают важные ограничения."],["analytical limitation","аналитическое ограничение","The argument relies on analytical limitation, but the authors acknowledge important limits.","Аргумент опирается на понятие «аналитическое ограничение», однако авторы признают важные ограничения."],["research transparency","прозрачность исследования","The argument relies on research transparency, but the authors acknowledge important limits.","Аргумент опирается на понятие «прозрачность исследования», однако авторы признают важные ограничения."],["delineate","очерчивать","The contract clearly delineates the responsibilities of each partner.","Договор чётко очерчивает обязанности каждого партнёра."],["abstention","воздержание","The chair recorded her abstention because the proposal lacked safeguards.","Председатель зафиксировал её воздержание, поскольку в предложении не было гарантий."],["accretion","постепенное накопление","The gradual accretion of minor fees made the service unexpectedly expensive.","Постепенное накопление небольших сборов сделало услугу неожиданно дорогой."],["acquiescence","молчаливое согласие","The board interpreted his silence as acquiescence, although he had serious reservations.","Совет истолковал его молчание как согласие, хотя у него были серьёзные возражения."],["adjudication","вынесение решения; рассмотрение спора","Independent adjudication resolved the dispute after both parties submitted evidence.","Независимое рассмотрение разрешило спор после того, как обе стороны представили доказательства."],["admonition","предостережение; выговор","The regulator issued a formal admonition after repeated failures to disclose risks.","Регулятор вынес официальное предупреждение после неоднократного нераскрытия рисков."],["elicit","вызывать","The carefully phrased question elicited a surprisingly candid response.","Тщательно сформулированный вопрос вызвал на удивление откровенный ответ."],["allegiance","верность; преданность","Her professional allegiance remained with the institution that had trained her.","Её профессиональная преданность оставалась за учреждением, которое её обучило."],["allusion","намёк; аллюзия","The final paragraph contains a subtle allusion to an earlier political crisis.","В последнем абзаце содержится тонкий намёк на прежний политический кризис."],["anachronism","анахронизм","The author describes the outdated hierarchy as an anachronism in modern organisations.","Автор описывает устаревшую иерархию как анахронизм в современных организациях."],["polarisation","поляризация","Online debate has contributed to growing polarisation within the electorate.","Онлайн-дискуссии способствовали усилению поляризации среди избирателей."],["antagonism","противостояние; враждебность","Long-standing antagonism between the departments prevented meaningful cooperation.","Давнее противостояние между отделами мешало содержательному сотрудничеству."],["disparity","неравенство","A persistent disparity in access to healthcare remains across rural districts.","В сельских районах сохраняется устойчивое неравенство в доступе к медицинской помощи."],["marginalise","маргинализировать","The policy risks marginalising groups whose needs are poorly represented.","Политика рискует маргинализировать группы, чьи потребности представлены недостаточно."],["causality","причинно-следственная связь","The experiment was designed to distinguish causality from mere association.","Эксперимент был разработан, чтобы отличить причинно-следственную связь от простого совпадения."],["anomaly","аномалия","The unusual result was treated as an anomaly until it could be replicated.","Необычный результат считали аномалией, пока его не удалось воспроизвести."],["proportionate","соразмерный","Any response should be proportionate to the seriousness of the breach.","Любая реакция должна быть соразмерна серьёзности нарушения."],["complacency","самоуспокоенность","Success can create complacency unless organisations continue to question established assumptions.","Успех может породить самоуспокоенность, если организации перестанут пересматривать устоявшиеся предположения."],["enforcement","применение закона","Effective enforcement depends on adequate resources and independent oversight.","Эффективное применение закона зависит от достаточных ресурсов и независимого надзора."],["litigation","судебное разбирательство","Prolonged litigation delayed the transfer of ownership for several years.","Длительное судебное разбирательство задержало передачу собственности на несколько лет."],["convergence","сближение; схождение","The convergence of scientific and commercial interests accelerated the development.","Сближение научных и коммерческих интересов ускорило разработку."],["deference","почтение; уважительное отношение","The committee showed excessive deference to senior officials during deliberations.","Во время обсуждений комитет проявил чрезмерное почтение к старшим должностным лицам."],["epistemology","эпистемология; теория познания","The course examines epistemology and the limits of reliable human knowledge.","Курс рассматривает эпистемологию и границы достоверного человеческого знания."],["attenuate","ослаблять; уменьшать","The filter helps attenuate background noise without distorting speech.","Фильтр помогает ослабить фоновый шум, не искажая речь."],["adroit","ловкий; искусный","The negotiator offered an adroit compromise that addressed both concerns.","Переговорщик предложил искусный компромисс, учитывавший обе стороны."],["cogent","убедительный; логичный","The reviewer presented a cogent case for revising the methodology.","Эксперт представил убедительные аргументы в пользу пересмотра методологии."],["convoluted","запутанный","The convoluted procedure discouraged eligible applicants from seeking assistance.","Запутанная процедура отталкивала имеющих право заявителей от обращения за помощью."],["lucid","ясный; понятный","The author provided a lucid explanation of the statistical limitations.","Автор дал ясное объяснение статистических ограничений."],["nuanced","тонкий; учитывающий оттенки","A nuanced interpretation recognises that outcomes vary across contexts.","Тонкая интерпретация признаёт, что результаты различаются в разных условиях."],["superfluous","излишний","The editor removed superfluous detail that obscured the main argument.","Редактор удалил излишние детали, затруднявшие понимание главного аргумента."]]],["Research & epistemology",[["replicate","воспроизвести","An independent team attempted to replicate the original experiment.","Независимая команда попыталась воспроизвести первоначальный эксперимент."],["robustness","устойчивость","The robustness of the findings was tested with alternative methods.","Устойчивость результатов проверили с помощью альтернативных методов."],["limitation","ограничение","The authors acknowledge a limitation in the size of the sample.","Авторы признают ограничение, связанное с размером выборки."],["confounder","смешивающий фактор","Age was treated as a potential confounder in the analysis.","Возраст учитывался в анализе как возможный смешивающий фактор."],["validity","валидность","The review examined the validity of the survey questions.","В ходе проверки оценили валидность вопросов анкеты."],["reliability","надёжность","Repeated measurements were used to assess the reliability of the instrument.","Для оценки надёжности инструмента использовали повторные измерения."],["plausible","правдоподобный","The explanation is plausible, but further evidence is needed.","Это объяснение правдоподобно, но нужны дополнительные доказательства."],["tentative","предварительный","The committee reached a tentative conclusion pending further review.","Комитет пришёл к предварительному выводу до дальнейшей проверки."],["corroborate","подтвердить","Two independent records corroborate the witness's account.","Две независимые записи подтверждают рассказ свидетеля."],["inconclusive","неопределённый","The results remain inconclusive because the sample was too small.","Результаты остаются неопределёнными, поскольку выборка была слишком мала."],["auspicious","благоприятный; многообещающий","The early results offered an auspicious indication of the programme's effectiveness.","Первые результаты стали многообещающим признаком эффективности программы."],["ameliorate","улучшать; смягчать","Targeted subsidies may ameliorate the effects of rising energy costs.","Целевые субсидии могут смягчить последствия роста цен на энергию."],["dearth","нехватка","A dearth of reliable baseline data made the impact difficult to measure.","Нехватка надёжных исходных данных затруднила измерение эффекта."],["infallible","безошибочный","No assessment system should be treated as infallible.","Ни одну систему оценки не следует считать безошибочной."],["myriad","множество","The review considered a myriad of factors affecting service delivery.","Проверка учла множество факторов, влияющих на предоставление услуг."]]],["Governance & institutions",[["accountability","подотчётность","Clear accountability makes it possible to trace each decision.","Чёткая подотчётность позволяет проследить каждое решение."],["oversight","надзор","Independent oversight can identify risks that managers overlook.","Независимый надзор может выявить риски, которые упускают руководители."],["mandate","полномочие","The agency's mandate does not cover private disputes.","Полномочия ведомства не распространяются на частные споры."],["compliance","соблюдение","The audit checked compliance with the new safety standard.","Аудит проверил соблюдение нового стандарта безопасности."],["legitimacy","легитимность","Public consultation can strengthen the legitimacy of a decision.","Общественное обсуждение может укрепить легитимность решения."],["discretion","усмотрение","Officials retain discretion when exceptional circumstances arise.","При возникновении исключительных обстоятельств должностные лица сохраняют право усмотрения."],["provision","положение","A separate provision protects users who need additional support.","Отдельное положение защищает пользователей, которым нужна дополнительная поддержка."],["jurisdiction","юрисдикция","The court first established whether it had jurisdiction over the case.","Сначала суд установил, относится ли дело к его юрисдикции."],["transparency","прозрачность","Greater transparency allows residents to understand how funds are allocated.","Большая прозрачность позволяет жителям понять, как распределяются средства."],["safeguard","защитная мера","The new safeguard prevents personal data from being shared without consent.","Новая мера защиты предотвращает передачу персональных данных без согласия."],["regulatory oversight","регуляторный надзор","The review examines regulatory oversight in the context of public institutions.","В обзоре понятие «регуляторный надзор» рассматривается в контексте государственных институтов."],["statutory mandate","установленные законом полномочия","The review examines statutory mandate in the context of public institutions.","В обзоре понятие «установленные законом полномочия» рассматривается в контексте государственных институтов."],["public-sector accountability","подотчётность государственного сектора","The review examines public-sector accountability in the context of public institutions.","В обзоре понятие «подотчётность государственного сектора» рассматривается в контексте государственных институтов."],["institutional checks","институциональные механизмы контроля","The review examines institutional checks in the context of public institutions.","В обзоре понятие «институциональные механизмы контроля» рассматривается в контексте государственных институтов."],["administrative burden","административная нагрузка","The review examines administrative burden in the context of public institutions.","В обзоре понятие «административная нагрузка» рассматривается в контексте государственных институтов."],["regulatory divergence","расхождение нормативных требований","The review examines regulatory divergence in the context of public institutions.","В обзоре понятие «расхождение нормативных требований» рассматривается в контексте государственных институтов."],["compliance framework","система обеспечения соответствия требованиям","The review examines compliance framework in the context of public institutions.","В обзоре понятие «система обеспечения соответствия требованиям» рассматривается в контексте государственных институтов."],["delegation of powers","делегирование полномочий","The review examines delegation of powers in the context of public institutions.","В обзоре понятие «делегирование полномочий» рассматривается в контексте государственных институтов."],["legislative scrutiny","парламентский контроль законопроектов","The review examines legislative scrutiny in the context of public institutions.","В обзоре понятие «парламентский контроль законопроектов» рассматривается в контексте государственных институтов."],["public procurement integrity","добросовестность государственных закупок","The review examines public procurement integrity in the context of public institutions.","В обзоре понятие «добросовестность государственных закупок» рассматривается в контексте государственных институтов."],["amalgamate","объединять","The agency plans to amalgamate two units with overlapping responsibilities.","Ведомство планирует объединить два подразделения с пересекающимися обязанностями."],["stringent","строгий","Stringent safeguards were introduced to protect confidential records.","Для защиты конфиденциальных записей ввели строгие меры."]]],["Economics & systems",[["incentive","стимул","The grant creates an incentive for firms to train new staff.","Грант создаёт для компаний стимул обучать новых сотрудников."],["externality","внешний эффект","Noise pollution is an externality that affects nearby residents.","Шумовое загрязнение — внешний эффект, который затрагивает жителей поблизости."],["allocation","распределение","The allocation of resources should reflect the scale of local need.","Распределение ресурсов должно учитывать масштаб местных потребностей."],["trade-off","компромисс","The policy involves a trade-off between speed and accuracy.","Эта политика предполагает компромисс между скоростью и точностью."],["scarcity","дефицит","Water scarcity has become a major concern in the region.","Нехватка воды стала серьёзной проблемой в регионе."],["marginal","предельный","The marginal benefit of another review may be very small.","Предельная польза ещё одной проверки может быть очень небольшой."],["volatile","нестабильный","Prices remain volatile because supply is affected by several factors.","Цены остаются нестабильными, поскольку на предложение влияет несколько факторов."],["sustainable","устойчивый","The city needs a sustainable transport plan for the next decade.","Городу нужен устойчивый транспортный план на следующее десятилетие."],["redistribution","перераспределение","The proposal would lead to a redistribution of public resources.","Это предложение привело бы к перераспределению общественных ресурсов."],["resilience","устойчивость к потрясениям","Community resilience depends on trust and access to reliable services.","Устойчивость сообщества зависит от доверия и доступа к надёжным услугам."],["price transmission","перенос ценовых изменений","The economic analysis considers price transmission across several sectors.","Экономический анализ рассматривает «перенос ценовых изменений» в нескольких секторах."],["labour market rigidity","негибкость рынка труда","The economic analysis considers labour market rigidity across several sectors.","Экономический анализ рассматривает «негибкость рынка труда» в нескольких секторах."],["demand-side pressure","давление со стороны спроса","The economic analysis considers demand-side pressure across several sectors.","Экономический анализ рассматривает «давление со стороны спроса» в нескольких секторах."],["externality pricing","учёт внешних эффектов в цене","The economic analysis considers externality pricing across several sectors.","Экономический анализ рассматривает «учёт внешних эффектов в цене» в нескольких секторах."],["investment climate","инвестиционный климат","The economic analysis considers investment climate across several sectors.","Экономический анализ рассматривает «инвестиционный климат» в нескольких секторах."],["debt sustainability","устойчивость долговой нагрузки","The economic analysis considers debt sustainability across several sectors.","Экономический анализ рассматривает «устойчивость долговой нагрузки» в нескольких секторах."],["resource allocation","распределение ресурсов","The economic analysis considers resource allocation across several sectors.","Экономический анализ рассматривает «распределение ресурсов» в нескольких секторах."],["market liquidity","рыночная ликвидность","The economic analysis considers market liquidity across several sectors.","Экономический анализ рассматривает «рыночная ликвидность» в нескольких секторах."],["economic resilience","экономическая устойчивость","The economic analysis considers economic resilience across several sectors.","Экономический анализ рассматривает «экономическая устойчивость» в нескольких секторах."],["fiscal multiplier","бюджетный мультипликатор","The economic analysis considers fiscal multiplier across several sectors.","Экономический анализ рассматривает «бюджетный мультипликатор» в нескольких секторах."],["bane","бич; источник неприятностей","Inconsistent documentation remains the bane of cross-departmental audits.","Несогласованная документация остаётся бичом межведомственных аудитов."],["abrogate","отменять; упразднять","The court may abrogate a rule that conflicts with constitutional protections.","Суд может отменить правило, противоречащее конституционным гарантиям."]]],["Environment & transition",[["mitigation","смягчение","The mitigation plan focuses on reducing flood damage.","План смягчения последствий направлен на уменьшение ущерба от наводнений."],["adaptation","адаптация","Adaptation measures must reflect the risks faced by each district.","Меры адаптации должны учитывать риски каждого района."],["depletion","истощение","Groundwater depletion threatens farms during prolonged dry periods.","Истощение подземных вод угрожает фермам в длительные засушливые периоды."],["biodiversity","биоразнообразие","Protecting biodiversity requires connected habitats and careful planning.","Для защиты биоразнообразия нужны связанные места обитания и тщательное планирование."],["circularity","цикличность","Circularity keeps materials in use for as long as possible.","Цикличность позволяет использовать материалы как можно дольше."],["decarbonise","сократить выбросы","The manufacturer plans to decarbonise its production process.","Производитель планирует сократить выбросы углерода в своём производственном процессе."],["restoration","восстановление","Wetland restoration has improved conditions for migratory birds.","Восстановление водно-болотных угодий улучшило условия для перелётных птиц."],["threshold","порог","The river is approaching a threshold beyond which recovery becomes harder.","Река приближается к порогу, после которого восстановление станет сложнее."],["footprint","экологический след","The assessment compares the carbon footprint of several transport options.","В оценке сравнивается углеродный след нескольких вариантов транспорта."],["stewardship","ответственное управление","Responsible stewardship protects the site for future generations.","Ответственное управление помогает сохранить это место для будущих поколений."],["habitat restoration","восстановление среды обитания","The environmental assessment identifies habitat restoration as a long-term concern.","Экологическая оценка определяет «восстановление среды обитания» как долгосрочную проблему."],["emissions trajectory","траектория выбросов","The environmental assessment identifies emissions trajectory as a long-term concern.","Экологическая оценка определяет «траектория выбросов» как долгосрочную проблему."],["ecosystem services","экосистемные услуги","The environmental assessment identifies ecosystem services as a long-term concern.","Экологическая оценка определяет «экосистемные услуги» как долгосрочную проблему."],["resource governance","управление природными ресурсами","The environmental assessment identifies resource governance as a long-term concern.","Экологическая оценка определяет «управление природными ресурсами» как долгосрочную проблему."],["adaptation finance","финансирование адаптации","The environmental assessment identifies adaptation finance as a long-term concern.","Экологическая оценка определяет «финансирование адаптации» как долгосрочную проблему."],["environmental baseline","исходное состояние окружающей среды","The environmental assessment identifies environmental baseline as a long-term concern.","Экологическая оценка определяет «исходное состояние окружающей среды» как долгосрочную проблему."],["cumulative impact","совокупное воздействие","The environmental assessment identifies cumulative impact as a long-term concern.","Экологическая оценка определяет «совокупное воздействие» как долгосрочную проблему."],["land-use pressure","нагрузка на землепользование","The environmental assessment identifies land-use pressure as a long-term concern.","Экологическая оценка определяет «нагрузка на землепользование» как долгосрочную проблему."],["ecological threshold","экологический порог","The environmental assessment identifies ecological threshold as a long-term concern.","Экологическая оценка определяет «экологический порог» как долгосрочную проблему."],["nature-positive outcome","результат с положительным эффектом для природы","The environmental assessment identifies nature-positive outcome as a long-term concern.","Экологическая оценка определяет «результат с положительным эффектом для природы» как долгосрочную проблему."]]],["Psychology & behaviour",[["cognitive","когнитивный","Cognitive load increases when instructions contain too many steps.","Когнитивная нагрузка возрастает, когда инструкция содержит слишком много шагов."],["bias","предвзятость","The survey may contain bias because only current customers responded.","В опросе может быть предвзятость, поскольку ответили только действующие клиенты."],["salience","значимость","The salience of a risk can change how people judge its likelihood.","Заметность риска может менять то, насколько вероятным его считают люди."],["heuristic","эвристика","A simple heuristic can speed up decisions but may overlook detail.","Простое эвристическое правило ускоряет решения, но может упускать детали."],["ambivalence","двойственное отношение","Her ambivalence reflected the genuine advantages and costs of the proposal.","Её двойственное отношение отражало реальные преимущества и издержки предложения."],["reinforcement","подкрепление","Positive reinforcement helped the child maintain the new routine.","Положительное подкрепление помогло ребёнку сохранить новый распорядок."],["susceptible","подверженный","New users may be more susceptible to misleading messages.","Новые пользователи могут быть более восприимчивы к вводящим в заблуждение сообщениям."],["self-regulation","саморегуляция","Self-regulation helps people pause before reacting emotionally.","Саморегуляция помогает людям сделать паузу перед эмоциональной реакцией."],["inhibition","сдерживание","Inhibition allows a person to resist an immediate impulse.","Тормозный контроль позволяет человеку сопротивляться немедленному импульсу."],["attribution","объяснение причин","The study examined how attribution affects judgements of responsibility.","Исследование рассматривало, как объяснение причин влияет на оценку ответственности."],["affective response","эмоциональная реакция","The study explores how affective response influences individual judgement.","Исследование изучает, как «эмоциональная реакция» влияет на индивидуальные суждения."],["attentional bias","смещение внимания","The study explores how attentional bias influences individual judgement.","Исследование изучает, как «смещение внимания» влияет на индивидуальные суждения."],["decision fatigue","усталость от принятия решений","The study explores how decision fatigue influences individual judgement.","Исследование изучает, как «усталость от принятия решений» влияет на индивидуальные суждения."],["self-serving bias","эгоцентрическое искажение","The study explores how self-serving bias influences individual judgement.","Исследование изучает, как «эгоцентрическое искажение» влияет на индивидуальные суждения."],["emotional salience","эмоциональная значимость","The study explores how emotional salience influences individual judgement.","Исследование изучает, как «эмоциональная значимость» влияет на индивидуальные суждения."],["social comparison","социальное сравнение","The study explores how social comparison influences individual judgement.","Исследование изучает, как «социальное сравнение» влияет на индивидуальные суждения."],["risk perception","восприятие риска","The study explores how risk perception influences individual judgement.","Исследование изучает, как «восприятие риска» влияет на индивидуальные суждения."],["habit formation","формирование привычки","The study explores how habit formation influences individual judgement.","Исследование изучает, как «формирование привычки» влияет на индивидуальные суждения."],["emotional granularity","точность различения эмоций","The study explores how emotional granularity influences individual judgement.","Исследование изучает, как «точность различения эмоций» влияет на индивидуальные суждения."],["cognitive flexibility","когнитивная гибкость","The study explores how cognitive flexibility influences individual judgement.","Исследование изучает, как «когнитивная гибкость» влияет на индивидуальные суждения."],["acrimony","озлобленность; резкость","The debate ended without acrimony despite the parties' opposing positions.","Дискуссия завершилась без резкости, несмотря на противоположные позиции сторон."],["apathetic","безразличный","Repeated delays left some residents apathetic about the consultation process.","Повторные задержки сделали некоторых жителей безразличными к процессу консультаций."],["assuage","смягчать; успокаивать","The publication of clear criteria helped assuage public concerns.","Публикация чётких критериев помогла уменьшить общественные опасения."],["fervent","пылкий; горячий","The proposal attracted fervent support from several advocacy groups.","Предложение получило горячую поддержку нескольких общественных организаций."]]],["Technology & ethics",[["interoperability","совместимость","Interoperability allows separate systems to exchange information safely.","Совместимость позволяет разным системам безопасно обмениваться информацией."],["provenance","происхождение данных","The archive records the provenance of every donated document.","Архив фиксирует происхождение каждого переданного документа."],["encryption","шифрование","Encryption protects sensitive information while it is being transferred.","Шифрование защищает конфиденциальную информацию во время передачи."],["exposure","раскрытие","Prolonged exposure to noise can affect concentration.","Длительное воздействие шума может влиять на концентрацию."],["autonomy","автономия","The framework gives local teams greater autonomy over scheduling.","Эта система предоставляет местным командам больше самостоятельности в планировании."],["accountable","подотчётный","Managers remain accountable for decisions made by automated systems.","Руководители продолжают нести ответственность за решения автоматизированных систем."],["deployment","внедрение","The deployment was delayed until the security review was complete.","Внедрение отложили до завершения проверки безопасности."],["vulnerability","уязвимость","The assessment identified a vulnerability in the recovery process.","Оценка выявила уязвимость в процессе восстановления доступа."],["consent","согласие","Participants gave informed consent before the interviews began.","Участники дали осознанное согласие до начала интервью."],["degradation","ухудшение","The report tracks the degradation of soil quality over time.","В отчёте отслеживается ухудшение качества почвы с течением времени."],["algorithmic opacity","непрозрачность алгоритма","The report discusses algorithmic opacity as a challenge for digital governance.","В докладе «непрозрачность алгоритма» рассматривается как проблема цифрового управления."],["model drift","дрейф модели","The report discusses model drift as a challenge for digital governance.","В докладе «дрейф модели» рассматривается как проблема цифрового управления."],["data stewardship","ответственное управление данными","The report discusses data stewardship as a challenge for digital governance.","В докладе «ответственное управление данными» рассматривается как проблема цифрового управления."],["human-in-the-loop oversight","контроль с участием человека","The report discusses human-in-the-loop oversight as a challenge for digital governance.","В докладе «контроль с участием человека» рассматривается как проблема цифрового управления."],["interoperability standard","стандарт совместимости","The report discusses interoperability standard as a challenge for digital governance.","В докладе «стандарт совместимости» рассматривается как проблема цифрового управления."],["privacy-preserving analysis","анализ с сохранением конфиденциальности","The report discusses privacy-preserving analysis as a challenge for digital governance.","В докладе «анализ с сохранением конфиденциальности» рассматривается как проблема цифрового управления."],["automated decision system","система автоматизированного принятия решений","The report discusses automated decision system as a challenge for digital governance.","В докладе «система автоматизированного принятия решений» рассматривается как проблема цифрового управления."],["digital exclusion","цифровое исключение","The report discusses digital exclusion as a challenge for digital governance.","В докладе «цифровое исключение» рассматривается как проблема цифрового управления."],["systemic vulnerability","системная уязвимость","The report discusses systemic vulnerability as a challenge for digital governance.","В докладе «системная уязвимость» рассматривается как проблема цифрового управления."],["technical interoperability","техническая совместимость","The report discusses technical interoperability as a challenge for digital governance.","В докладе «техническая совместимость» рассматривается как проблема цифрового управления."]]],["Professional communication",[["succinct","краткий","Her succinct summary captured the main findings without oversimplifying them.","Её краткое резюме передало основные результаты без чрезмерного упрощения."],["diplomatic","тактичный","He offered a diplomatic response that kept the discussion constructive.","Он дал дипломатичный ответ, сохранив конструктивный характер обсуждения."],["substantiate","обосновать","The applicant must substantiate the claim with supporting documents.","Заявитель должен подтвердить своё утверждение подтверждающими документами."],["articulate","чётко выразить","She can articulate complex ideas in clear, accessible language.","Она умеет формулировать сложные идеи ясным и понятным языком."],["discrepancy","расхождение","The auditor noticed a discrepancy between the invoice and the payment record.","Аудитор заметил расхождение между счётом и записью об оплате."],["feasible","осуществимый","The team needs to determine whether the revised timetable is feasible.","Команде нужно определить, реалистичен ли пересмотренный график."],["contingency","резервный план","The contract includes a contingency for unexpected delivery delays.","Договор предусматривает запасной вариант на случай непредвиденных задержек поставки."],["deliberation","обдумывание","After careful deliberation, the panel approved the revised plan.","После тщательного обсуждения комиссия одобрила пересмотренный план."],["alignment","согласованность","The workshop improved alignment between the project goals and daily work.","Семинар помог согласовать цели проекта с повседневной работой."],["reiterate","повторить","The chair had to reiterate the deadline after several questions.","Председателю пришлось повторить срок после нескольких вопросов."],["diplomatic overture","дипломатический жест","The negotiators referred to diplomatic overture during the final round of talks.","Переговорщики ссылались на «дипломатический жест» во время заключительного раунда переговоров."],["negotiating mandate","переговорный мандат","The negotiators referred to negotiating mandate during the final round of talks.","Переговорщики ссылались на «переговорный мандат» во время заключительного раунда переговоров."],["narrow the gap","сократить разрыв","The negotiators referred to narrow the gap during the final round of talks.","Переговорщики ссылались на «сократить разрыв» во время заключительного раунда переговоров."],["back-channel talks","закулисные переговоры","The negotiators referred to back-channel talks during the final round of talks.","Переговорщики ссылались на «закулисные переговоры» во время заключительного раунда переговоров."],["reciprocal commitment","взаимное обязательство","The negotiators referred to reciprocal commitment during the final round of talks.","Переговорщики ссылались на «взаимное обязательство» во время заключительного раунда переговоров."],["confidence-building measure","мера укрепления доверия","The negotiators referred to confidence-building measure during the final round of talks.","Переговорщики ссылались на «мера укрепления доверия» во время заключительного раунда переговоров."],["reserve one's position","оставить за собой право на позицию","The negotiators referred to reserve one's position during the final round of talks.","Переговорщики ссылались на «оставить за собой право на позицию» во время заключительного раунда переговоров."],["diplomatic channel","дипломатический канал","The negotiators referred to diplomatic channel during the final round of talks.","Переговорщики ссылались на «дипломатический канал» во время заключительного раунда переговоров."],["binding commitment","обязательство, имеющее обязательную силу","The negotiators referred to binding commitment during the final round of talks.","Переговорщики ссылались на «обязательство, имеющее обязательную силу» во время заключительного раунда переговоров."],["signal willingness","дать понять о готовности","The negotiators referred to signal willingness during the final round of talks.","Переговорщики ссылались на «дать понять о готовности» во время заключительного раунда переговоров."],["alacrity","готовность; живость","The team responded with alacrity when the revised guidance was released.","Команда оперативно отреагировала после публикации обновлённых рекомендаций."],["accede","соглашаться; уступать","The board refused to accede to demands that lacked supporting evidence.","Совет отказался согласиться с требованиями, не подкреплёнными доказательствами."],["inundate","переполнять; заваливать","The new reporting requirement could inundate small teams with paperwork.","Новое требование к отчётности может завалить небольшие команды бумагами."]]],["Culture & society",[["pluralism","плюрализм","Pluralism allows different traditions to coexist within one society.","Плюрализм позволяет разным традициям сосуществовать в одном обществе."],["inequality","неравенство","The report links regional inequality to unequal access to transport.","В отчёте региональное неравенство связывается с неравным доступом к транспорту."],["displacement","вытеснение","The redevelopment led to the displacement of several local businesses.","Реконструкция привела к вытеснению нескольких местных предприятий."],["marginalisation","маргинализация","The study explores the marginalisation of minority language speakers.","Исследование рассматривает маргинализацию носителей языков меньшинств."],["cohesion","сплочённость","Shared public spaces can strengthen social cohesion.","Общие общественные пространства могут укреплять социальную сплочённость."],["normative","ценностный","The article distinguishes normative claims from empirical findings.","В статье нормативные утверждения отделяются от эмпирических результатов."],["conventional","традиционный","The team questioned a conventional approach to measuring success.","Команда поставила под вопрос традиционный подход к измерению успеха."],["collective","коллективный","The agreement reflects a collective decision by the participating groups.","Соглашение отражает коллективное решение участвовавших групп."],["identity","идентичность","Language can play an important role in personal identity.","Язык может играть важную роль в личной идентичности."],["reciprocity","взаимность","Reciprocity helps maintain trust between partner organisations.","Взаимность помогает поддерживать доверие между организациями-партнёрами."],["genre convention","жанровая условность","The essay considers genre convention in relation to contemporary cultural debate.","В эссе «жанровая условность» рассматривается в связи с современной культурной дискуссией."],["aesthetic judgement","эстетическое суждение","The essay considers aesthetic judgement in relation to contemporary cultural debate.","В эссе «эстетическое суждение» рассматривается в связи с современной культурной дискуссией."],["cultural mediation","культурное посредничество","The essay considers cultural mediation in relation to contemporary cultural debate.","В эссе «культурное посредничество» рассматривается в связи с современной культурной дискуссией."],["canon formation","формирование канона","The essay considers canon formation in relation to contemporary cultural debate.","В эссе «формирование канона» рассматривается в связи с современной культурной дискуссией."],["interpretive ambiguity","интерпретационная неоднозначность","The essay considers interpretive ambiguity in relation to contemporary cultural debate.","В эссе «интерпретационная неоднозначность» рассматривается в связи с современной культурной дискуссией."],["artistic lineage","художественная преемственность","The essay considers artistic lineage in relation to contemporary cultural debate.","В эссе «художественная преемственность» рассматривается в связи с современной культурной дискуссией."],["cultural production","культурное производство","The essay considers cultural production in relation to contemporary cultural debate.","В эссе «культурное производство» рассматривается в связи с современной культурной дискуссией."],["symbolic meaning","символическое значение","The essay considers symbolic meaning in relation to contemporary cultural debate.","В эссе «символическое значение» рассматривается в связи с современной культурной дискуссией."],["aesthetic restraint","эстетическая сдержанность","The essay considers aesthetic restraint in relation to contemporary cultural debate.","В эссе «эстетическая сдержанность» рассматривается в связи с современной культурной дискуссией."],["intellectual tradition","интеллектуальная традиция","The essay considers intellectual tradition in relation to contemporary cultural debate.","В эссе «интеллектуальная традиция» рассматривается в связи с современной культурной дискуссией."],["deleterious","вредный; пагубный","Researchers warned that prolonged exposure could have deleterious consequences.","Исследователи предупредили, что длительное воздействие может иметь пагубные последствия."],["peripheral","второстепенный; периферийный","The report excluded peripheral issues to keep the analysis focused.","Отчёт исключил второстепенные вопросы, чтобы сохранить фокус анализа."]]],["Advanced collocations",[["draw a distinction","провести различие","The author draws a distinction between evidence and interpretation.","Автор проводит различие между доказательствами и интерпретацией."],["bear scrutiny","выдерживать проверку","The proposal must bear scrutiny before public funds are committed.","Предложение должно выдержать проверку до выделения государственных средств."],["raise a concern","выразить обеспокоенность","Residents raised a concern about access to the new service.","Жители выразили обеспокоенность доступом к новой услуге."],["reach a consensus","достичь консенсуса","The working group reached a consensus after revising the draft.","Рабочая группа достигла согласия после пересмотра проекта."],["pose a challenge","представлять сложность","Limited funding may pose a challenge for smaller organisations.","Ограниченное финансирование может стать проблемой для небольших организаций."],["address an issue","решить вопрос","The revised guidance addresses an issue that users reported repeatedly.","В пересмотренном руководстве рассматривается проблема, о которой пользователи сообщали неоднократно."],["yield insight","дать понимание","The interviews yielded insight into how families make decisions.","Интервью дали представление о том, как семьи принимают решения."],["strike a balance","найти баланс","The policy must strike a balance between privacy and transparency.","Политика должна найти баланс между конфиденциальностью и прозрачностью."],["underpin a claim","подкрепить утверждение","The cited studies underpin the claim made in the report.","Исследования, на которые ссылаются, подкрепляют утверждение в отчёте."],["warrant attention","заслуживать внимания","The discrepancy is serious enough to warrant attention.","Это расхождение достаточно серьёзно, чтобы заслуживать внимания."]]],["Policy evaluation",[["intervention","вмешательство; мера","The intervention reduced waiting times across all outpatient departments.","Принятая мера сократила время ожидания во всех амбулаторных отделениях."],["efficacy","результативность","The clinical trial measured the efficacy of the treatment over twelve months.","В ходе клинического испытания эффективность лечения оценивали на протяжении двенадцати месяцев."],["distributional","связанный с распределением","The report examines distributional effects across households with different income levels.","В отчёте рассматривается влияние реформы на домохозяйства с разными уровнями дохода."],["unintended","непреднамеренный","The reform had an unintended effect on small businesses in rural areas.","Реформа оказала непреднамеренное влияние на малые предприятия в сельской местности."],["institutional","институциональный","Institutional rules shape how public agencies handle complaints from citizens.","Институциональные правила определяют, как государственные ведомства рассматривают жалобы граждан."],["proportionality","соразмерность","The review questioned the proportionality of the restriction.","Проверка поставила под сомнение соразмерность ограничения."],["consultation","общественное обсуждение","The council held a public consultation before approving the transport strategy.","Перед утверждением транспортной стратегии совет провёл общественные консультации."],["administrative","административный","The procedure reduced the administrative burden on local schools and clinics.","Эта процедура снизила административную нагрузку на местные школы и поликлиники."],["evaluative","оценочный","The article offers an evaluative account of the policy's long-term consequences.","В статье представлен критический анализ долгосрочных последствий этой политики."],["implementation gap","разрыв между планом и исполнением","The implementation gap widened due to staff shortages.","Разрыв между планом и исполнением вырос из-за нехватки персонала."]]],["Linguistics & meaning",[["polysemy","многозначность","Polysemy gives a word several related meanings.","Многозначность придаёт слову несколько связанных значений."],["register","регистр речи","The writer shifts register for a specialist audience.","Автор меняет регистр речи для профессиональной аудитории."],["connotation","коннотация; оттенок значения","The word has a negative connotation here.","Здесь у слова отрицательная окраска."],["denotation","прямое значение","Its denotation is neutral in this sentence.","Его прямое значение нейтрально."],["pragmatics","прагматика языка","Pragmatics examines how speakers communicate meaning beyond the literal words.","Прагматика изучает, как говорящие передают смысл за пределами буквального значения слов."],["presupposition","подразумеваемая предпосылка","The question contains a questionable presupposition about the causes of poverty.","В вопросе заложена сомнительная предпосылка о причинах бедности."],["implicature","подразумеваемый смысл","Her reply carried an implicature of disagreement.","В её ответе подразумевалось несогласие."],["idiomaticity","идиоматичность","The translation preserves the idiomaticity of the dialogue.","Перевод сохраняет идиоматичность диалога."],["lexical","лексический","The expressions are lexically similar but differ in their grammatical function.","Эти выражения похожи по лексическому составу, но различаются грамматической функцией."],["syntactic","синтаксический","A syntactic change shifts the sentence focus.","Синтаксическое изменение смещает акцент предложения."]]],["Research methodology",[["meta-analysis","метаанализ","The meta-analysis combined twelve independent studies to estimate the overall effect.","Метаанализ объединил двенадцать независимых исследований, чтобы оценить общий эффект."],["sampling bias","ошибка отбора выборки","Sampling bias excluded many rural households and distorted the survey results.","Ошибка выборки привела к исключению многих сельских домохозяйств и исказила результаты опроса."],["causal inference","причинно-следственный вывод","Causal inference requires more than correlation between two observed variables.","Для вывода о причинно-следственной связи недостаточно корреляции между двумя наблюдаемыми переменными."],["generalisability","возможность обобщения","The authors discuss the generalisability of their findings.","Авторы обсуждают возможность обобщения результатов."],["measurement","измерение","The study improved its measurement of income.","В исследовании улучшили метод измерения дохода."],["longitudinal","продольный; длительный","A longitudinal design revealed gradual changes in participants' employment patterns.","Продольное исследование выявило постепенные изменения в занятости участников."],["reproducibility","воспроизводимость","Reproducibility depends on transparent methods and access to the original data.","Воспроизводимость результатов зависит от прозрачной методики и доступа к исходным данным."],["operational definition","операциональное определение","The paper provides an operational definition of social isolation for the survey.","В статье для опроса дано операциональное определение социальной изоляции."],["confounding","смешение факторов","The researchers adjusted for confounding factors before estimating the treatment effect.","Перед оценкой эффекта лечения исследователи учли смешивающие факторы."],["pre-registration","предварительная регистрация","Pre-registration makes the original research plan available before results are known.","Предварительная регистрация открывает исходный план исследования до получения результатов."],["operationalise a concept","придать понятию операциональное определение","The researchers used operationalise a concept to strengthen the validity of the study.","Исследователи использовали «придать понятию операциональное определение» для повышения достоверности исследования."],["robustness check","проверка устойчивости результатов","The researchers used robustness check to strengthen the validity of the study.","Исследователи использовали «проверка устойчивости результатов» для повышения достоверности исследования."],["sampling frame","основа выборки","The researchers used sampling frame to strengthen the validity of the study.","Исследователи использовали «основа выборки» для повышения достоверности исследования."],["measurement validity","валидность измерения","The researchers used measurement validity to strengthen the validity of the study.","Исследователи использовали «валидность измерения» для повышения достоверности исследования."],["registered analysis plan","предварительно зарегистрированный план анализа","The researchers used registered analysis plan to strengthen the validity of the study.","Исследователи использовали «предварительно зарегистрированный план анализа» для повышения достоверности исследования."],["longitudinal design","лонгитюдный дизайн исследования","The researchers used longitudinal design to strengthen the validity of the study.","Исследователи использовали «лонгитюдный дизайн исследования» для повышения достоверности исследования."],["replication protocol","протокол воспроизведения исследования","The researchers used replication protocol to strengthen the validity of the study.","Исследователи использовали «протокол воспроизведения исследования» для повышения достоверности исследования."],["missing-data mechanism","механизм возникновения пропущенных данных","The researchers used missing-data mechanism to strengthen the validity of the study.","Исследователи использовали «механизм возникновения пропущенных данных» для повышения достоверности исследования."],["inter-rater reliability","межэкспертная надёжность","The researchers used inter-rater reliability to strengthen the validity of the study.","Исследователи использовали «межэкспертная надёжность» для повышения достоверности исследования."],["construct validity","конструктная валидность","The researchers used construct validity to strengthen the validity of the study.","Исследователи использовали «конструктная валидность» для повышения достоверности исследования."],["ephemeral","кратковременный","The apparent improvement proved ephemeral once seasonal effects were accounted for.","Кажущееся улучшение оказалось кратковременным после учёта сезонных факторов."],["malleable","податливый; легко изменяемый","The framework is deliberately malleable so that local teams can adapt it.","Система намеренно гибкая, чтобы местные команды могли её адаптировать."]]],["Organisational practice",[["governance","система управления","Effective governance clarifies responsibilities across the organisation.","Эффективная система управления проясняет ответственность."],["delegation","делегирование","Delegation empowered regional teams to resolve routine cases.","Делегирование расширило полномочия региональных команд."],["succession","преемственность","The organisation introduced a succession plan to prepare future department leaders.","Организация ввела план преемственности, чтобы подготовить будущих руководителей отделов."],["remuneration","вознаграждение; оплата труда","The report compares employee remuneration with performance across several industries.","В отчёте оплата труда сотрудников сопоставляется с результатами в нескольких отраслях."],["coordination","координация","Better coordination between departments reduced duplicated work and missed deadlines.","Улучшенная координация между отделами сократила дублирование работы и срывы сроков."],["organisational","организационный","Organisational change is more successful when staff understand its purpose.","Организационные изменения проходят успешнее, когда сотрудники понимают их цель."],["discretionary","оставленный на усмотрение","The fund provides discretionary support to projects that meet its public-interest criteria.","Фонд по усмотрению комиссии поддерживает проекты, отвечающие критериям общественной значимости."],["institutionalise","закреплять в системе","The policy will institutionalise regular reviews of public-service performance.","Эта политика закрепит регулярную оценку эффективности государственных услуг на постоянной основе."],["capacity-building","развитие потенциала","The grant supports capacity-building in local groups.","Грант помогает развивать потенциал местных групп."],["accountability framework","система подотчётности","The framework identifies who reports each outcome.","Система определяет, кто отчитывается по каждому результату."],["stakeholder mapping","картирование заинтересованных сторон","The organisation reviewed stakeholder mapping before introducing the new procedure.","Организация пересмотрела «картирование заинтересованных сторон» перед внедрением новой процедуры."],["institutional learning","институциональное обучение","The organisation reviewed institutional learning before introducing the new procedure.","Организация пересмотрела «институциональное обучение» перед внедрением новой процедуры."],["programme delivery fidelity","точность реализации программы","The organisation reviewed programme delivery fidelity before introducing the new procedure.","Организация пересмотрела «точность реализации программы» перед внедрением новой процедуры."],["operational constraint","операционное ограничение","The organisation reviewed operational constraint before introducing the new procedure.","Организация пересмотрела «операционное ограничение» перед внедрением новой процедуры."],["performance audit","аудит эффективности","The organisation reviewed performance audit before introducing the new procedure.","Организация пересмотрела «аудит эффективности» перед внедрением новой процедуры."],["service continuity","непрерывность предоставления услуг","The organisation reviewed service continuity before introducing the new procedure.","Организация пересмотрела «непрерывность предоставления услуг» перед внедрением новой процедуры."],["process evaluation","оценка процесса реализации","The organisation reviewed process evaluation before introducing the new procedure.","Организация пересмотрела «оценка процесса реализации» перед внедрением новой процедуры."],["organisational learning curve","кривая организационного обучения","The organisation reviewed organisational learning curve before introducing the new procedure.","Организация пересмотрела «кривая организационного обучения» перед внедрением новой процедуры."],["delivery capability","способность обеспечить выполнение","The organisation reviewed delivery capability before introducing the new procedure.","Организация пересмотрела «способность обеспечить выполнение» перед внедрением новой процедуры."],["institutional memory","институциональная память","The organisation reviewed institutional memory before introducing the new procedure.","Организация пересмотрела «институциональная память» перед внедрением новой процедуры."],["reprehensible","предосудительный","The inquiry described the deliberate concealment as reprehensible.","Расследование назвало намеренное сокрытие предосудительным."]]],["Culture & social change",[["diaspora","диаспора","The museum works with the local diaspora.","Музей сотрудничает с местной диаспорой."],["assimilation","ассимиляция","The novel explores pressure to assimilate while preserving a distinct cultural identity.","В романе исследуется давление, вынуждающее ассимилироваться и одновременно сохранять собственную культурную идентичность."],["acculturation","аккультурация","Acculturation can change daily habits without erasing a family's older traditions.","Аккультурация может менять повседневные привычки, не уничтожая прежние семейные традиции."],["intergenerational","межпоколенческий","The study examines intergenerational attitudes to work.","Исследование рассматривает межпоколенческие взгляды на работу."],["collectivism","коллективизм","The author contrasts collectivism with individualism in modern political thought.","Автор противопоставляет коллективизм индивидуализму в современной политической мысли."],["individualism","индивидуализм","The debate concerns individualism and shared responsibility.","Дискуссия касается индивидуализма и общей ответственности."],["stereotype","стереотип","The film challenges a common stereotype about people who live in remote communities.","Фильм оспаривает распространённый стереотип о людях, живущих в отдалённых поселениях."],["representation","представительство; изображение","The exhibition questions whose representation is absent.","Выставка ставит вопрос о том, чьё представление отсутствует."],["cultural heritage","культурное наследие","Residents helped shape the cultural heritage plan.","Жители участвовали в разработке плана по сохранению культурного наследия."],["social stratification","социальная стратификация","The study links social stratification to unequal education.","Исследование связывает социальную стратификацию с неравным доступом к образованию."]]],["Evidence and analytical methods",[["triangulate","сопоставлять данные из разных источников","The researchers triangulated interviews with administrative data.","Исследователи сопоставили интервью с административными данными."],["confidence interval","доверительный интервал","The confidence interval was wider than the team had expected.","Доверительный интервал оказался шире, чем ожидала команда."],["margin of error","погрешность","The poll's margin of error was reported alongside the result.","Погрешность опроса указали рядом с результатом."],["selection effect","эффект отбора","The authors considered the selection effect in their analysis.","Авторы учли эффект отбора в своём анализе."],["causal mechanism","причинный механизм","The paper explains the causal mechanism behind the observed change.","В статье объясняется причинный механизм наблюдаемого изменения."],["baseline","исходный уровень","The team compared the final figures with the baseline.","Команда сравнила итоговые показатели с исходным уровнем."],["data integrity","целостность данных","Strict access controls help preserve data integrity throughout the research process.","Строгий контроль доступа помогает сохранять целостность данных на всех этапах исследования."],["evidence base","доказательная база","The evidence base remains too limited for a firm conclusion.","Доказательная база пока слишком ограничена для однозначного вывода."],["sensitivity analysis","анализ чувствительности","A sensitivity analysis showed how the result changed under different assumptions.","Анализ чувствительности показал, как меняется результат при разных предпосылках."],["statistical significance","статистическая значимость","Statistical significance does not necessarily imply practical importance.","Статистическая значимость не обязательно означает практическую важность."]]],["Governance and public accountability",[["regulatory capture","захват регулятора","The inquiry examined the risk of regulatory capture.","Расследование изучало риск захвата регулятора частными интересами."],["conflict of interest","конфликт интересов","Officials must declare any conflict of interest.","Должностные лица обязаны заявлять о любом конфликте интересов."],["whistleblower","информатор о нарушениях","The whistleblower provided documents to the independent review.","Информатор о нарушениях передал документы независимой проверке."],["audit trail","журнал аудита","A complete audit trail makes each change traceable.","Полный журнал аудита позволяет отследить каждое изменение."],["delegated authority","делегированные полномочия","The policy defines the limits of delegated authority.","Политика определяет пределы делегированных полномочий."],["remedial action","корректирующая мера","The regulator required remedial action within three months.","Регулятор потребовал принять корректирующие меры в течение трёх месяцев."],["oversight body","надзорный орган","An independent oversight body reviews the complaints.","Независимый надзорный орган рассматривает жалобы."],["policy coherence","согласованность политики","The report questions the policy coherence of the proposed measures.","В отчёте ставится под сомнение согласованность предлагаемых мер."],["implementation fidelity","точность исполнения первоначального замысла","The evaluation measured implementation fidelity across regions.","В ходе оценки проверили, насколько точно первоначальный замысел был реализован в разных регионах."],["public procurement","государственные закупки","Transparent public procurement can strengthen public trust.","Прозрачные государственные закупки могут укрепить доверие общества."]]],["Language, framing and discourse",[["discursive","дискурсивный","The study analyses discursive patterns in parliamentary debate.","Исследование анализирует дискурсивные модели парламентских дебатов."],["metaphorical","метафорический","The speaker used metaphorical language to frame the proposal.","Выступающий использовал метафорический язык, чтобы представить предложение в определённом свете."],["semantic shift","изменение значения","The phrase has undergone a semantic shift over time.","Со временем значение этого выражения изменилось."],["rhetorical device","риторический приём","The author uses a rhetorical device to sharpen the contrast.","Автор использует риторический приём, чтобы усилить контраст."],["hedging","смягчение категоричности высказывания","Hedging allows researchers to express uncertainty precisely.","Смягчение категоричности позволяет исследователям точно выражать неопределённость."],["framing","способ подачи; фрейминг","The framing of the issue influenced public responses.","Способ подачи вопроса повлиял на реакцию общества."],["loaded language","эмоционально окрашенная лексика","The report avoids loaded language in its conclusions.","В выводах отчёта избегают эмоционально окрашенной лексики."],["understatement","преуменьшение","Calling the failure inconvenient was a striking understatement.","Назвать провал просто неудобством было явным преуменьшением."],["euphemism","эвфемизм","The phrase is often used as a euphemism for dismissal.","Эту фразу часто используют как эвфемизм для увольнения."],["register shift","смена речевого регистра","The register shift marks a change in the relationship between speakers.","Смена речевого регистра обозначает изменение отношений между собеседниками."],["insidious","коварный; постепенно вредящий","The insidious effect of biased sampling may remain unnoticed for years.","Коварное влияние смещённой выборки может оставаться незамеченным годами."]]],["Economic structures and policy",[["price elasticity","ценовая эластичность","The analysis estimates the price elasticity of household demand.","Анализ оценивает ценовую эластичность спроса домохозяйств."],["market concentration","концентрация рынка","High market concentration can weaken competition and increase prices for consumers.","Высокая концентрация рынка может ослабить конкуренцию и повысить цены для потребителей."],["fiscal constraint","бюджетное ограничение","The proposal must be assessed within the fiscal constraints.","Предложение необходимо оценивать с учётом бюджетных ограничений."],["monetary tightening","ужесточение денежно-кредитной политики","Monetary tightening can reduce inflationary pressure but also slow economic growth.","Ужесточение денежно-кредитной политики может снизить инфляционное давление, но также замедлить экономический рост."],["labour market","рынок труда","The reform may affect different groups in the labour market.","Реформа может повлиять на разные группы на рынке труда."],["wage stagnation","стагнация заработной платы","Wage stagnation has reduced household purchasing power.","Стагнация заработной платы снизила покупательную способность домохозяйств."],["capital allocation","распределение капитала","Efficient capital allocation directs investment towards productive long-term projects.","Эффективное распределение капитала направляет инвестиции в продуктивные долгосрочные проекты."],["public expenditure","государственные расходы","The review compared public expenditure across regions.","В ходе проверки сравнили государственные расходы по регионам."],["income distribution","распределение доходов","The paper examines changes in income distribution.","В статье рассматриваются изменения в распределении доходов."],["productivity gap","разрыв в производительности","The productivity gap between regions has widened.","Разрыв в производительности между регионами увеличился."]]],["Social change and collective life",[["social mobility","социальная мобильность","Access to education can influence social mobility.","Доступ к образованию может влиять на социальную мобильность."],["collective memory","коллективная память","Public monuments contribute to collective memory by preserving shared historical narratives.","Общественные памятники формируют коллективную память, сохраняя общие исторические представления."],["cultural appropriation","культурная апроприация","The exhibition prompted debate about cultural appropriation.","Выставка вызвала дискуссию о культурной апроприации."],["intersectionality","интерсекциональность","The report uses intersectionality to examine overlapping disadvantages.","В отчёте интерсекциональность используется для анализа пересекающихся форм неравенства."],["social norm","социальная норма","A social norm can change across generations.","Социальная норма может меняться от поколения к поколению."],["moral panic","моральная паника","The researcher warns against a moral panic around new technology.","Исследователь предостерегает от моральной паники вокруг новых технологий."],["civic engagement","гражданское участие","Civic engagement increased after the local consultation.","После местного общественного обсуждения гражданская активность выросла."],["demographic shift","демографический сдвиг","The region is adapting to a demographic shift.","Регион адаптируется к демографическому сдвигу."],["urban regeneration","обновление городской среды","Urban regeneration has changed the former industrial district.","Обновление городской среды изменило бывший промышленный район."],["intergenerational equity","справедливость между поколениями","The policy raises questions of intergenerational equity.","Эта политика поднимает вопросы справедливости между поколениями."]]]],readings=[
 {
  "title": "When metrics become targets",
  "text": "Performance indicators can make institutional activity visible, yet their precision may be misleading. Once a measure becomes a target, teams may optimise the number rather than the service it represents. A hospital judged by waiting times, for example, might prioritise cases that are easiest to process. Measurement is not inherently harmful; it must be interpreted alongside qualitative evidence. Evaluators should disclose how indicators are chosen, who bears their consequences and whether unintended incentives have emerged. Periodic review matters because a measure useful at one stage may distort behaviour later. Accountability depends not on the volume of data collected, but on the judgement applied to it.",
  "qs": [
   [
    "What happens when an indicator becomes a target?",
    [
     "Teams may optimise the number rather than the service",
     "The indicator becomes impossible to measure",
     "Qualitative evidence is no longer needed"
    ],
    "Teams may optimise the number rather than the service",
    "The passage warns about target-driven behaviour."
   ],
   [
    "Why might a hospital prioritise certain cases?",
    [
     "Some cases are easier to process",
     "All cases have identical costs",
     "Waiting times are unrelated to targets"
    ],
    "Some cases are easier to process",
    "The example describes incentives to select easier cases."
   ],
   [
    "What should evaluators disclose?",
    [
     "How indicators are chosen and whose interests they affect",
     "Only the final ranking",
     "The personal opinions of every employee"
    ],
    "How indicators are chosen and whose interests they affect",
    "The text calls for transparency about choices and consequences."
   ],
   [
    "Why should indicators be reviewed periodically?",
    [
     "A useful measure may later distort behaviour",
     "Measures never change over time",
     "Review makes data less reliable"
    ],
    "A useful measure may later distort behaviour",
    "The passage explains that incentives can change."
   ],
   [
    "What is accountability said to depend on?",
    [
     "Judgement applied to the data",
     "The volume of data alone",
     "The number of published charts"
    ],
    "Judgement applied to the data",
    "The final sentence distinguishes data collection from judgement."
   ]
  ]
 },
 {
  "title": "The language of urban resilience",
  "text": "Cities define resilience as the capacity to withstand disruption and recover. Yet recovery is not necessarily equitable: a neighbourhood may return to its former condition while longstanding disadvantages remain. Planning therefore raises the question of whose normality is being restored. Infrastructure can reduce exposure, but funding decisions may displace vulnerable residents. Consultation is meaningful only when communities can influence priorities. Planners must also accommodate uncertainty, since climate and demographic projections are not fixed. A resilient city is not merely one with stronger infrastructure; it can adapt institutions, distribute resources fairly and learn from those most affected.",
  "qs": [
   [
    "Why is returning to a neighbourhood's former condition not always equitable?",
    [
     "Longstanding disadvantages may remain",
     "All residents necessarily benefit equally",
     "Infrastructure is never repaired"
    ],
    "Longstanding disadvantages may remain",
    "The passage distinguishes recovery from equitable recovery."
   ],
   [
    "What question should planners ask about restoration?",
    [
     "Whose normality is being restored",
     "How to prevent all demographic change",
     "Whether consultation can be avoided"
    ],
    "Whose normality is being restored",
    "The text explicitly raises this question."
   ],
   [
    "What risk can infrastructure investment create?",
    [
     "Funding decisions may displace vulnerable residents",
     "It always reduces exposure for everyone",
     "It prevents communities influencing priorities"
    ],
    "Funding decisions may displace vulnerable residents",
    "The passage notes possible displacement."
   ],
   [
    "When is consultation meaningful?",
    [
     "When communities can influence priorities",
     "When residents are only informed afterwards",
     "When experts make every decision"
    ],
    "When communities can influence priorities",
    "The text defines meaningful consultation as influence."
   ],
   [
    "What characterises a resilient city?",
    [
     "It adapts institutions and distributes resources fairly",
     "It simply rebuilds what existed before",
     "It relies on stronger infrastructure alone"
    ],
    "It adapts institutions and distributes resources fairly",
    "The final sentence gives a broader definition."
   ]
  ]
 },
 {
  "title": "Why replication matters",
  "text": "A striking research finding may attract attention before its reliability is established. Replication tests whether results hold under comparable conditions, although failure to reproduce a result does not automatically imply misconduct. Differences in samples, instruments or analytical choices may explain divergence. Researchers should document procedures and distinguish exploratory analysis from hypotheses specified in advance. Systems that reward novelty disproportionately can discourage confirmation. Cumulative knowledge depends on discovery and verification alike. Transparent data practices and independent teams help prevent isolated findings from becoming assumptions. Replication calibrates confidence and identifies the circumstances in which an effect is likely to occur.",
  "qs": [
   [
    "What does replication test?",
    [
     "Whether results hold under comparable conditions",
     "Whether a finding attracts public attention",
     "Whether researchers agree on every interpretation"
    ],
    "Whether results hold under comparable conditions",
    "The opening defines replication."
   ],
   [
    "Does failure to reproduce a result automatically prove misconduct?",
    [
     "No, differences in methods or samples may explain it",
     "Yes, in every case",
     "Only when the original sample was large"
    ],
    "No, differences in methods or samples may explain it",
    "The passage explicitly rejects that conclusion."
   ],
   [
    "What should researchers distinguish?",
    [
     "Exploratory analysis from pre-specified hypotheses",
     "Publicity from funding",
     "Replication from peer review"
    ],
    "Exploratory analysis from pre-specified hypotheses",
    "The text recommends this distinction."
   ],
   [
    "What can discourage confirmation studies?",
    [
     "Systems that disproportionately reward novelty",
     "Transparent data practices",
     "Independent research teams"
    ],
    "Systems that disproportionately reward novelty",
    "The passage identifies incentives favouring novelty."
   ],
   [
    "What does replication contribute to knowledge?",
    [
     "It calibrates confidence and identifies when effects occur",
     "It guarantees every finding is universal",
     "It replaces the need for discovery"
    ],
    "It calibrates confidence and identifies when effects occur",
    "The final lines describe verification's role."
   ]
  ]
 },
 {
  "title": "Automation and professional judgement",
  "text": "Automation is often presented as a way to eliminate inconsistency. Algorithms process large datasets rapidly, but their outputs reflect objectives and information embedded in their design. If historical records contain bias, recommendations may reproduce it at scale. Human review is not a complete safeguard: professionals can defer to a system that appears authoritative. Governance requires clear responsibility, auditability and ways to challenge outcomes. People should know when automation influenced a consequential decision and how to request reconsideration. The question is not whether machines or people are inherently more reliable, but how to combine their strengths without losing accountability. Effective oversight also requires reviewers to question how design choices shape the outcomes people receive.",
  "qs": [
   [
    "Why can algorithms reproduce bias?",
    [
     "Historical records may contain biased patterns",
     "Algorithms operate without any information",
     "Human review always removes bias"
    ],
    "Historical records may contain biased patterns",
    "The passage explains how design data shape outputs."
   ],
   [
    "Why is human review not a complete safeguard?",
    [
     "Professionals may defer to an authoritative-looking system",
     "People cannot understand any recommendation",
     "Review always makes decisions slower"
    ],
    "Professionals may defer to an authoritative-looking system",
    "The text warns about automation bias."
   ],
   [
    "What should governance make clear?",
    [
     "Responsibility, auditability and routes to challenge outcomes",
     "Only the system's processing speed",
     "The identity of every data subject"
    ],
    "Responsibility, auditability and routes to challenge outcomes",
    "These safeguards are listed in the passage."
   ],
   [
    "What should people be told about consequential decisions?",
    [
     "When automation influenced them and how to request reconsideration",
     "Only that a computer was used",
     "Nothing if the system is accurate"
    ],
    "When automation influenced them and how to request reconsideration",
    "The passage calls for notice and reconsideration."
   ],
   [
    "What is the central question about machines and people?",
    [
     "How to combine strengths without losing accountability",
     "Which one should replace the other entirely",
     "Whether professional judgement is unnecessary"
    ],
    "How to combine strengths without losing accountability",
    "The final sentence frames the issue."
   ]
  ]
 },
 {
  "title": "The economics of attention",
  "text": "Digital services compete for attention through notifications and personalised feeds. These mechanisms can improve access to information while rewarding prolonged engagement regardless of value to the user. Maximising time spent may conflict with informed choice. Regulation can struggle to keep pace, while individual responsibility overlooks the power imbalance between users and designers. Transparency should explain recommendation objectives and provide practical controls. Researchers need to distinguish deliberate use from compulsive patterns. Attention is not merely private: its allocation shapes public discourse, productivity and the visibility of ideas. Designers should therefore assess whether interface choices support deliberate decisions over time.",
  "qs": [
   [
    "What do personalised feeds and notifications compete for?",
    [
     "Users' attention",
     "Storage capacity",
     "The number of available devices"
    ],
    "Users' attention",
    "The opening sentence states this."
   ],
   [
    "What may conflict with informed choice?",
    [
     "Maximising time spent on a service",
     "Providing practical user controls",
     "Explaining recommendation objectives"
    ],
    "Maximising time spent on a service",
    "The passage contrasts engagement with user value."
   ],
   [
    "Why can regulation struggle?",
    [
     "Technology and services may change quickly",
     "Users never express concerns",
     "Recommendation systems are always transparent"
    ],
    "Technology and services may change quickly",
    "The text notes the pace of change."
   ],
   [
    "What should transparency explain?",
    [
     "Recommendation objectives and available controls",
     "The private messages of other users",
     "How to maximise screen time"
    ],
    "Recommendation objectives and available controls",
    "The passage specifies these disclosures."
   ],
   [
    "Why is attention described as a public matter?",
    [
     "Its allocation shapes discourse, productivity and visibility of ideas",
     "It has no effect beyond personal preference",
     "It determines the price of devices"
    ],
    "Its allocation shapes discourse, productivity and visibility of ideas",
    "The final sentence explains wider consequences."
   ]
  ]
 },
 {
  "title": "Preserving cultural heritage",
  "text": "Preservation is sometimes framed as a choice between tradition and change. Communities continually reinterpret inherited practices, and freezing them in an allegedly authentic form can exclude contemporary voices. Tourism may fund conservation while transforming the places visitors seek. Decisions about restoration and access should involve those who maintain the heritage, not only external experts. Documentation is valuable, but living traditions also depend on opportunities to practise and transmit them. Continuity does not require immobility; it supports expression while acknowledging disagreement over what should be preserved, adapted or allowed to disappear. Such decisions are strongest when disagreement is acknowledged rather than hidden from public view.",
  "qs": [
   [
    "Why can freezing a tradition in an allegedly authentic form be problematic?",
    [
     "It may exclude contemporary voices",
     "It guarantees wider participation",
     "It prevents tourism from changing places"
    ],
    "It may exclude contemporary voices",
    "The passage warns that fixed definitions can exclude people."
   ],
   [
    "What tension can tourism create?",
    [
     "It may fund conservation while transforming the place",
     "It always prevents conservation",
     "It removes the need for local decisions"
    ],
    "It may fund conservation while transforming the place",
    "The text identifies both effects."
   ],
   [
    "Who should be involved in restoration and access decisions?",
    [
     "People who maintain the heritage",
     "Only external experts",
     "Visitors alone"
    ],
    "People who maintain the heritage",
    "The passage prioritises community involvement."
   ],
   [
    "Why is documentation not sufficient on its own?",
    [
     "Living traditions also need opportunities to be practised and transmitted",
     "Written records are always inaccurate",
     "Traditions cannot be documented"
    ],
    "Living traditions also need opportunities to be practised and transmitted",
    "The text distinguishes records from living practice."
   ],
   [
    "What does continuity require, according to the author?",
    [
     "Room for expression and adaptation",
     "Keeping every practice unchanged",
     "Avoiding disagreement about heritage"
    ],
    "Room for expression and adaptation",
    "The final sentence rejects immobility."
   ]
  ]
 }],listening=[
 {
  "title": "Evaluating a city pilot",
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
  "title": "Clarifying a policy recommendation",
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
  "title": "Negotiating research scope",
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
  "title": "Discussing policy trade-offs",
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
  "title": "Mediating a project disagreement",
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
  "title": "Reviewing a security incident",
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
  "title": "Qualifying a research claim",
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
    "C1 response qualifies strength of evidence."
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
  "title": "Leading a policy consultation",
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
  "title": "Negotiating project scope",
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
  "title": "Challenging an automated outcome",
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
  "title": "Presenting a nuanced argument",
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
  "title": "Discussing cultural preservation",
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
  "min": 180,
  "max": 250,
  "prompt": "Write a 180–250-word analytical essay evaluating whether public performance metrics improve accountability. Address unintended incentives and propose safeguards.",
  "criteria": [
   "Clear, well-qualified central argument and relevant analysis",
   "Evidence, limitations and counterarguments addressed",
   "Cohesive advanced discourse markers and formal register",
   "180–250 words, logically structured and self-checked"
  ],
  "phrases": [
   "The evidence would appear to suggest…",
   "A significant caveat, however, is…",
   "Notwithstanding this limitation…",
   "This raises the question of whether…",
   "On balance, it would be reasonable to conclude…"
  ],
  "sample": "Public performance metrics can strengthen accountability, but their value depends on how they are designed and interpreted. When organisations publish clear indicators, decision-makers can compare results, identify gaps and explain how resources have been used. This is particularly useful when targets reflect outcomes that matter to the public rather than activity that is merely easy to count.\n\nThe difficulty is that a measure can become a target in its own right. Staff may prioritise recorded performance over less visible work, avoid complex cases or adjust reporting practices to meet a threshold. A single indicator may also conceal differences in local circumstances. Consequently, an apparent improvement in the figures does not necessarily demonstrate better service.\n\nA more credible framework would combine quantitative indicators with independent review, user feedback and contextual explanation. Measures should be tested for unintended effects and revised when they distort behaviour. Results should be reported with limitations, not presented as definitive rankings.\n\nOn balance, metrics can support accountability, provided they inform professional judgement rather than replace it. Transparency is valuable only when the evidence remains meaningful and open to challenge."
 },
 {
  "title": "Formal proposal",
  "min": 180,
  "max": 250,
  "prompt": "Write a 180–250-word formal proposal for a transparent evaluation framework combining quantitative and qualitative evidence.",
  "criteria": [
   "Clear, well-qualified central argument and relevant analysis",
   "Evidence, limitations and counterarguments addressed",
   "Cohesive advanced discourse markers and formal register",
   "180–250 words, logically structured and self-checked"
  ],
  "phrases": [
   "The evidence would appear to suggest…",
   "A significant caveat, however, is…",
   "Notwithstanding this limitation…",
   "This raises the question of whether…",
   "On balance, it would be reasonable to conclude…"
  ],
  "sample": "This proposal recommends introducing a transparent evaluation framework that combines quantitative indicators with qualitative evidence. Its purpose would be to make decisions more consistent while recognising that performance cannot always be reduced to a single score.\n\nThe framework should begin with a small set of publicly defined objectives. Each objective would be linked to measurable indicators, accompanied by an explanation of what the indicator can and cannot demonstrate. Departments would submit a short narrative account describing relevant circumstances, unexpected outcomes and corrective action. This would prevent numerical results from being interpreted without context.\n\nTo strengthen reliability, the organisation should establish an independent review panel. The panel would examine a sample of decisions, consult service users and check whether the indicators create incentives to neglect difficult cases. Staff should also have an opportunity to challenge inaccurate data before publication.\n\nImplementation should take place through a six-month pilot involving two departments. The pilot would be evaluated against accuracy, usability and stakeholder confidence. If the results are positive, the framework could be extended gradually.\n\nThis approach would improve transparency without encouraging simplistic league tables. It would also make accountability a process of explanation and learning, rather than a narrow exercise in meeting targets."
 },
 {
  "title": "Critical review",
  "min": 180,
  "max": 250,
  "prompt": "Write a 180–250-word report on risks and governance requirements of an automated decision system.",
  "criteria": [
   "Clear, well-qualified central argument and relevant analysis",
   "Evidence, limitations and counterarguments addressed",
   "Cohesive advanced discourse markers and formal register",
   "180–250 words, logically structured and self-checked"
  ],
  "phrases": [
   "The evidence would appear to suggest…",
   "A significant caveat, however, is…",
   "Notwithstanding this limitation…",
   "This raises the question of whether…",
   "On balance, it would be reasonable to conclude…"
  ],
  "sample": "The proposed automated decision system could improve consistency and reduce processing time. Nevertheless, its use would create governance risks that should be addressed before it is introduced at scale.\n\nA central concern is the quality and representativeness of the data. If historical records reflect unequal access or inconsistent decisions, the system may reproduce those patterns while appearing objective. A further risk is that users may be unable to understand why a particular outcome was reached. Without an effective appeal process, errors could have serious consequences and remain difficult to correct.\n\nThe system should therefore be subject to an independent impact assessment before deployment. This should examine accuracy across relevant groups, document the limits of the model and identify situations in which human review is mandatory. Decisions should be logged in a way that allows authorised reviewers to reconstruct how an outcome was produced. Users must receive a clear explanation and a practical route to challenge it.\n\nOngoing monitoring is equally important. Performance should be reviewed after material changes to data or software, and the organisation should publish meaningful information about errors and complaints.\n\nAutomation may support professional judgement, but it should not remove accountability. Responsibility for consequential decisions must remain clearly assigned to people and institutions."
 },
 {
  "title": "Report on findings",
  "min": 180,
  "max": 250,
  "prompt": "Write a 180–250-word review of a research claim, distinguishing evidence, limitations and plausible interpretations.",
  "criteria": [
   "Clear, well-qualified central argument and relevant analysis",
   "Evidence, limitations and counterarguments addressed",
   "Cohesive advanced discourse markers and formal register",
   "180–250 words, logically structured and self-checked"
  ],
  "phrases": [
   "The evidence would appear to suggest…",
   "A significant caveat, however, is…",
   "Notwithstanding this limitation…",
   "This raises the question of whether…",
   "On balance, it would be reasonable to conclude…"
  ],
  "sample": "The survey examined whether a revised research claim was supported by evidence collected from 150 employees. The results suggest that most respondents value flexible working arrangements and report improved concentration when carrying out individual tasks. However, participants involved in cross-functional projects described difficulties coordinating decisions and maintaining informal communication.\n\nThese findings provide useful indications, but they do not establish that remote work directly causes higher productivity. The survey relies on self-reported experience, which may be influenced by expectations or differences in job roles. In addition, the sample was drawn from one organisation, limiting the extent to which the results can be generalised. The study also offers little evidence about longer-term effects on staff development or organisational culture.\n\nA plausible interpretation is that flexibility benefits employees when tasks can be completed independently, whereas collaborative work requires deliberate communication practices. This explanation is consistent with the responses, although further research would be needed to test it.\n\nA follow-up study should compare objective outcomes across teams and include interviews with employees in different roles. Overall, the evidence supports a qualified conclusion: remote work can be effective, but its impact depends on the nature of the work and the support provided."
 },
 {
  "title": "Diplomatic complaint",
  "min": 180,
  "max": 250,
  "prompt": "Write a 180–250-word diplomatic response to a stakeholder complaint, acknowledging concerns and outlining proportionate action.",
  "criteria": [
   "Clear, well-qualified central argument and relevant analysis",
   "Evidence, limitations and counterarguments addressed",
   "Cohesive advanced discourse markers and formal register",
   "180–250 words, logically structured and self-checked"
  ],
  "phrases": [
   "The evidence would appear to suggest…",
   "A significant caveat, however, is…",
   "Notwithstanding this limitation…",
   "This raises the question of whether…",
   "On balance, it would be reasonable to conclude…"
  ],
  "sample": "Thank you for bringing the repeated delivery delays to our attention. I appreciate the disruption this has caused to your planning and recognise that the lack of advance communication has made the situation more difficult.\n\nWe have reviewed the recent orders and confirmed that three deliveries did not arrive within the agreed window. Although external supply issues contributed to the delays, our internal process did not identify the risk early enough to provide you with a reliable update. We accept that this aspect of our service fell below the standard you should expect.\n\nWe are now reviewing the handover between our dispatch team and the carrier. With immediate effect, a member of the operations team will monitor orders that are at risk of delay and contact affected customers as soon as the position becomes clear. We will also provide a revised delivery schedule for the outstanding items by the end of the next working day.\n\nI would welcome the opportunity to discuss whether any additional measures would help minimise the impact on your organisation. We value the relationship and are committed to resolving the issue constructively. Thank you again for giving us the opportunity to address these concerns."
 },
 {
  "title": "Reflective account",
  "min": 180,
  "max": 250,
  "prompt": "Write a 180–250-word reflective account of a complex decision, explaining trade-offs, uncertainty and lessons learned.",
  "criteria": [
   "Clear, well-qualified central argument and relevant analysis",
   "Evidence, limitations and counterarguments addressed",
   "Cohesive advanced discourse markers and formal register",
   "180–250 words, logically structured and self-checked"
  ],
  "phrases": [
   "The evidence would appear to suggest…",
   "A significant caveat, however, is…",
   "Notwithstanding this limitation…",
   "This raises the question of whether…",
   "On balance, it would be reasonable to conclude…"
  ],
  "sample": "The decision to accept the project initially appeared attractive because it offered an opportunity to develop new skills and contribute to a high-profile piece of work. However, I had to consider whether taking it on would compromise my existing responsibilities.\n\nI identified three possible courses of action: decline the opportunity, accept it without changing my workload, or negotiate a revised schedule. The second option seemed appealing in the short term, but it carried a substantial risk of missed deadlines and reduced quality. Declining would have protected my capacity, although it would also have meant losing a valuable learning opportunity.\n\nAfter discussing the expected workload with my manager, I chose to negotiate clearer milestones and postpone one lower-priority task. This arrangement did not remove the pressure, but it made the competing demands more manageable. It also clarified which outcomes mattered most and when progress would be reviewed.\n\nIn retrospect, the most important lesson was that responsible decision-making involves making constraints explicit rather than assuming they can be overcome through additional effort. I would approach a similar situation by assessing capacity earlier, seeking relevant information and agreeing realistic expectations before committing."
 }
];

let state=read(KEY,{progress:{},attempts:{}});state.progress=state.progress||{};state.attempts=state.attempts||{};
let mode='',active=0,questions=[],qi=0,score=0,finished=false,passed=false,summaryShown=false,current=null,recognition=null,writeActive=-1,writeDraft='',writeChecks=[];
const requiredKeys=[...grammar.map((_,i)=>'g'+i),...themes.map((_,i)=>'v'+i),...readings.map((_,i)=>'r'+i),...listening.map((_,i)=>'l'+i),...speaking.map((_,i)=>'s'+i),...writing.map((_,i)=>'w'+i)];const total=requiredKeys.length;
function unlocked(){const previous=window.FamilyEnglishB2?.progress?.();return !!previous&&previous.done===previous.total&&previous.examPassed===true}
function count(){return requiredKeys.filter(k=>state.progress[k]?.done).length}
function allVocab(){return themes.flatMap((t,ti)=>t[1].map((w,wi)=>({id:'v'+ti+'-'+wi,word:w[0],ru:w[1],example:w[2],exampleRu:w[3]||'',theme:t[0]})))}
if(window.FamilyEnglishWordRegistry)window.FamilyEnglishWordRegistry.registerLevel('c1',allVocab());
window.FamilyEnglishSRS?.importLegacy('c1',allVocab(),read(WORDS,{}));
function uniqueVocab(){return window.FamilyEnglishWordRegistry?.uniqueWords(allVocab())||allVocab();}
function vocabularyExamQuestions(count){const all=uniqueVocab();return shuffle(all).slice(0,count).map((word,index)=>{const wrong=shuffle([...new Set(all.filter(item=>item.word!==word.word).map(item=>item.ru))]).slice(0,2),options=shuffle([word.ru,...wrong]);return {id:'exam-v'+index,group:'Словарь',prompt:'Что означает слово “'+word.word+'”?',options,answer:word.ru,explain:word.word+' — '+word.ru+'. Пример: '+word.example+(word.exampleRu?' ('+word.exampleRu+')':'')};});}
function vocabQuestions(index){const all=allVocab(),items=themes[index][1];return shuffle(items).slice(0,5).map((w,n)=>{const wrong=shuffle([...new Set(all.filter(x=>x.ru!==w[1]).map(x=>x.ru))]).slice(0,2),opts=shuffle([w[1],...wrong]);return{id:'v'+index+'-'+n,prompt:'Что означает слово “'+w[0]+'”?',options:opts,answer:w[1],explain:w[0]+' — '+w[1]+'. Пример: '+w[2]};})}
function sourceQuestions(kind,index){if(kind==='grammar')return grammar[index].qs.map((q,n)=>({id:'g'+index+'-'+n,prompt:q[0],options:q[1],answer:q[2],explain:q[3]}));if(kind==='vocab')return vocabQuestions(index);if(kind==='reading')return readings[index].qs.map((q,n)=>({id:'r'+index+'-'+n,prompt:q[0],options:q[1],answer:q[2],explain:q[3],text:readings[index].text}));if(kind==='listening')return listening[index].qs.map((q,n)=>({id:'l'+index+'-'+n,prompt:q[0],options:q[1],answer:q[2],explain:q[3],lines:listening[index].lines}));if(kind==='speaking')return speaking[index].turns.map((q,n)=>({id:'s'+index+'-'+n,prompt:q[0],translation:q[1],options:q[2],answer:q[2][q[3]],explain:q[4]}));return[]}
function examBank(){const out=[];grammar.forEach((g,i)=>out.push({...sourceQuestions('grammar',i)[i%5],id:'exam-g'+i,group:'Грамматика'}));out.push(...vocabularyExamQuestions(10));readings.forEach((t,i)=>out.push({...sourceQuestions('reading',i)[i%5],id:'exam-r'+i,group:'Чтение'}));listening.forEach((t,i)=>out.push({...sourceQuestions('listening',i)[i%5],id:'exam-l'+i,group:'Аудирование'}));out.push({...sourceQuestions('grammar',0)[1],id:'exam-extra-fixed-1',group:'Грамматика'});out.push({...sourceQuestions('grammar',1)[2],id:'exam-extra-fixed-2',group:'Грамматика'});grammar.forEach((g,i)=>out.push({...sourceQuestions('grammar',i)[(i+2)%5],id:'exam-extra-'+i,group:'Грамматика'}));out.push({...sourceQuestions('grammar',2)[3],id:'exam-extra-fixed-3',group:'Грамматика'},{...sourceQuestions('grammar',3)[4],id:'exam-extra-fixed-4',group:'Грамматика'},{...sourceQuestions('grammar',4)[0],id:'exam-extra-fixed-5',group:'Грамматика'},{...sourceQuestions('grammar',5)[1],id:'exam-extra-fixed-6',group:'Грамматика'});return shuffle(out)}
function mistakes(){const v=read(MISTAKES,{items:[]});return Array.isArray(v.items)?v.items:[]}
function saveMistakes(items){write(MISTAKES,{items:items.slice(-200)});renderMistakes()}
function renderMistakes(){const n=mistakes().length,b=$('english-c1-review');if(b){b.textContent='Повторить ошибки ('+n+')';b.disabled=!n}const s=$('english-c1-review-status');if(s)s.textContent=n?'В очереди '+n+' заданий. Правильные ответы будут удаляться.':'Ошибок для повторения пока нет.'}
function remember(q){const a=mistakes().filter(x=>x.id!==q.id);a.push({...q,at:new Date().toISOString()});saveMistakes(a)}
function speak(text,rate=.88){if(!('speechSynthesis'in window))return;window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.lang='en-US';u.rate=rate;const vs=window.speechSynthesis.getVoices();u.voice=vs.find(v=>/^en-US/i.test(v.lang))||vs.find(v=>/^en/i.test(v.lang))||null;window.speechSynthesis.speak(u)}
function speakLines(lines){if(!('speechSynthesis'in window))return;window.speechSynthesis.cancel();let i=0;const next=()=>{if(i>=lines.length)return;const u=new SpeechSynthesisUtterance(lines[i][1]);u.lang='en-US';u.rate=.88;const vs=window.speechSynthesis.getVoices();u.voice=vs.find(v=>/^en/i.test(v.lang))||null;u.onend=()=>{i++;next()};window.speechSynthesis.speak(u)};next()}
function startQuiz(kind,index,review=false){if(kind==='exam'&&!unlocked()){render();return;}mode=review?'review':kind;active=index;questions=review?shuffle(mistakes()):kind==='exam'?examBank():sourceQuestions(kind,index);if(review&&!questions.length)return;qi=0;score=0;finished=false;passed=false;summaryShown=false;$('english-c1-stage').style.display='block';$('english-c1-stage').scrollIntoView({behavior:'smooth',block:'start'});$('english-c1-stage-title').textContent=review?'Повторение ошибок C1':kind==='exam'?'Итоговый экзамен C1':({grammar:'Грамматика',vocab:'Словарь',reading:'Чтение',listening:'Аудирование',speaking:'Говорение'}[kind]+' · '+(index+1));$('english-c1-stage-body').style.display='none';$('english-c1-stage-questions').style.display='block';renderQuestion()}
function renderQuestion(){if(qi>=questions.length){finishQuiz();return}recognition?.abort();recognition=null;current=questions[qi];finished=false;summaryShown=false;$('english-c1-stage-progress').textContent='Вопрос '+(qi+1)+' из '+questions.length+' · '+score+' верно';$('english-c1-stage-question').textContent=current.prompt;$('english-c1-stage-feedback').textContent='';const readBox=$('english-c1-stage-reading');readBox.style.display=current.text?'block':'none';readBox.textContent=current.text||'';const speakBtn=$('english-c1-stage-speak');speakBtn.style.display=mode==='speaking'?'inline-flex':'none';speakBtn.textContent='🔊 Прослушать реплику';speakBtn.onclick=()=>speak(current.prompt);const micBtn=$('english-c1-stage-mic');micBtn.style.display=mode==='speaking'?'inline-flex':'none';micBtn.disabled=false;$('english-c1-stage-options').replaceChildren();const audio=$('english-c1-stage-audio');audio.style.display=current.lines?'inline-flex':'none';if(current.lines)audio.onclick=()=>speakLines(current.lines);if(current.translation)$('english-c1-stage-translation').textContent=current.translation;else $('english-c1-stage-translation').textContent='';shuffle(current.options).forEach(opt=>{const b=document.createElement('button');b.type='button';b.className='secondary';b.textContent=opt;b.addEventListener('click',()=>answer(opt));$('english-c1-stage-options').append(b)});$('english-c1-stage-next').style.display='none';}
function answer(value){if(finished||!current)return;finished=true;const ok=value===current.answer;if(ok)score++;if(!ok)remember(current);else if(mode==='review')saveMistakes(mistakes().filter(x=>x.id!==current.id));$('english-c1-stage-options').querySelectorAll('button').forEach(b=>{b.disabled=true;if(b.textContent===current.answer)b.classList.add('success')});$('english-c1-stage-feedback').textContent=(ok?'Верно. ':'Правильный ответ: '+current.answer+'. ')+current.explain+(current.text?'\n\n'+current.text:'')+(current.lines?'\n\n'+current.lines.map(x=>x[0]+': '+x[1]).join('\n'):'');$('english-c1-stage-next').textContent=qi===questions.length-1?'Завершить':'Дальше';$('english-c1-stage-next').style.display='inline-flex';renderMistakes()}
function recordSpeaking(){const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){$('english-c1-stage-feedback').textContent='Распознавание речи недоступно в этом браузере. Можно произнести ответ самостоятельно.';return}try{recognition?.abort();recognition=new SR();recognition.lang='en-US';recognition.interimResults=false;recognition.maxAlternatives=1;$('english-c1-stage-mic').disabled=true;$('english-c1-stage-feedback').textContent='Слушаю… произнеси выбранный ответ.';recognition.onresult=e=>{$('english-c1-stage-feedback').textContent+=' Распознано: '+(e.results?.[0]?.[0]?.transcript||'');$('english-c1-stage-mic').disabled=false};recognition.onerror=e=>{$('english-c1-stage-feedback').textContent='Не удалось распознать речь ('+e.error+'). Можно попробовать ещё раз.';$('english-c1-stage-mic').disabled=false};recognition.onend=()=>{$('english-c1-stage-mic').disabled=false};recognition.start()}catch(e){$('english-c1-stage-mic').disabled=false;$('english-c1-stage-feedback').textContent='Микрофон недоступен. Можно произнести фразу без записи.'}}
function finishQuiz(){const pct=questions.length?Math.round(score/questions.length*100):0;passed=score>=Math.ceil(questions.length*.8);$('english-c1-stage-progress').textContent='Результат: '+score+' из '+questions.length+' ('+pct+'%)';$('english-c1-stage-question').textContent=mode==='review'?'Повторение завершено':mode==='exam'?'Экзамен C1': 'Занятие завершено';$('english-c1-stage-feedback').textContent=mode==='review'?'Верные ответы удалены из очереди, остальные можно повторить позже.':passed?'Зачёт! Блок отмечен как пройденный.':'Для зачёта нужно не менее 80%. Повтори тему и попробуй снова.';$('english-c1-stage-options').replaceChildren();$('english-c1-stage-next').textContent='К списку';$('english-c1-stage-next').style.display='inline-flex';finished=true;if(mode==='review'){}else if(mode==='exam'){const prior=read(EXAM,null),attempt={passed,score,total:questions.length,percent:pct,at:new Date().toISOString()},best=prior&&Number(prior.percent)>pct?prior:attempt,history=[...(Array.isArray(prior?.attempts)?prior.attempts:prior?.lastAttempt?[prior.lastAttempt]:[]),attempt].slice(-50);write(EXAM,{...best,passed:Boolean(best.passed||passed),lastAttempt:attempt,attempts:history,attemptCount:(Number(prior?.attemptCount)||history.length-1)+1});}else if(passed){const key=mode[0]+active;state.progress[key]={done:true,score,total:questions.length,at:new Date().toISOString()};persist()}else{const key=mode[0]+active;state.attempts[key]={score,total:questions.length,at:new Date().toISOString()};persist()}}
function persist(){write(KEY,state);window.dispatchEvent(new Event('family-english-progress'));render()}
function nextQuestion(){if(!finished)return;if(qi<questions.length-1){qi++;renderQuestion();return}if(!summaryShown){finishQuiz();summaryShown=true;return}if(mode==='review'||mode==='exam'||passed){$('english-c1-stage').style.display='none';render()}else startQuiz(mode,active)}
function renderList(id,items,kind){const box=$(id);if(!box)return;box.replaceChildren();items.forEach((item,i)=>{const key=kind[0]+i,done=!!state.progress[key]?.done,b=document.createElement('button');b.type='button';b.className=done?'success':'secondary';b.style.cssText='height:auto;min-height:44px;padding:9px;text-align:left;display:flex;justify-content:space-between;gap:8px;';const left=document.createElement('span'),right=document.createElement('small');left.textContent=(done?'✓ ':'')+(i+1)+'. '+item.title;right.textContent=done?'Пройдено':'Начать';b.append(left,right);b.addEventListener('click',()=>startQuiz(kind,i));box.append(b)})}
function renderSpeaking(){const box=$('english-c1-speaking-list');if(!box)return;box.replaceChildren();speaking.forEach((x,i)=>{const b=document.createElement('button');b.type='button';b.className=state.progress['s'+i]?.done?'success':'secondary';b.textContent=(state.progress['s'+i]?.done?'✓ ':'')+(i+1)+'. '+x.title+' · 5 реплик';b.addEventListener('click',()=>startQuiz('speaking',i));box.append(b)})}
function drafts(){return read(DRAFTS,{})}
function renderWriting(){const box=$('english-c1-writing-list');if(!box)return;box.replaceChildren();writing.forEach((x,i)=>{const b=document.createElement('button');b.type='button';b.className=state.progress['w'+i]?.done?'success':'secondary';b.textContent=(state.progress['w'+i]?.done?'✓ ':'')+(i+1)+'. '+x.title+' · '+x.min+'–'+x.max+' слов';b.addEventListener('click',()=>openWriting(i));box.append(b)})}
function openWriting(index){writeActive=index;const item=writing[index],all=drafts(),saved=all[index]||{text:'',checks:[]};writeDraft=saved.text||'';writeChecks=Array.isArray(saved.checks)?saved.checks:[];$('english-c1-writing-stage').style.display='block';$('english-c1-writing-title').textContent=item.title;$('english-c1-writing-prompt').textContent=item.prompt;$('english-c1-writing-range').textContent='Ориентир: '+item.min+'–'+item.max+' слов · Сейчас: '+wordCount(writeDraft);$('english-c1-writing-input').value=writeDraft;$('english-c1-writing-phrases').textContent='Полезные фразы: '+item.phrases.join(' · ');$('english-c1-writing-sample').style.display=wordCount(writeDraft)>=item.min?'block':'none';$('english-c1-writing-sample').textContent='Пример (откроется после собственного текста): '+item.sample;renderChecks();$('english-c1-writing-stage').scrollIntoView({behavior:'smooth',block:'start'})}
function wordCount(s){return(s.trim().match(/[\p{L}\p{N}'’-]+/gu)||[]).length}
function saveDraft(){if(writeActive<0)return;const all=drafts();all[writeActive]={text:writeDraft,checks:writeChecks};write(DRAFTS,all);const item=writing[writeActive];$('english-c1-writing-range').textContent='Ориентир: '+item.min+'–'+item.max+' слов · Сейчас: '+wordCount(writeDraft);$('english-c1-writing-sample').style.display=wordCount(writeDraft)>=item.min?'block':'none';$('english-c1-writing-sample').textContent='Пример: '+item.sample}
function renderChecks(){const box=$('english-c1-writing-checks');box.replaceChildren();writing[writeActive].criteria.forEach((label,i)=>{const row=document.createElement('label');row.style.cssText='display:flex;gap:8px;align-items:flex-start;font-size:12px;padding:5px 0;';const cb=document.createElement('input');cb.type='checkbox';cb.checked=writeChecks.includes(i);cb.addEventListener('change',()=>{writeChecks=cb.checked?[...writeChecks,i]:writeChecks.filter(x=>x!==i);saveDraft()});row.append(cb,document.createTextNode(label));box.append(row)})}
function completeWriting(){const item=writing[writeActive],words=wordCount(writeDraft);if(words<item.min||writeChecks.length!==item.criteria.length){$('english-c1-writing-status').textContent='Нужно написать минимум '+item.min+' слов и отметить все четыре пункта самопроверки.';return}state.progress['w'+writeActive]={done:true,words,at:new Date().toISOString()};persist();$('english-c1-writing-status').textContent='Черновик отмечен как выполненный. Это самопроверка, а не автоматическая оценка грамматики.'}
function closeWriting(){$('english-c1-writing-stage').style.display='none';writeActive=-1}
function reviewWords(){const all=allVocab(),data=read(WORDS,{}),due=window.FamilyEnglishSRS?.due(all)||all.filter(w=>!data[w.id]||Number(data[w.id].dueAt||0)<=Date.now());wordQueue=shuffle(due).slice(0,12);wordPos=0;renderWordCard()}
let wordQueue=[],wordPos=0;
function renderWordCard(){const box=$('english-c1-word-stage');if(!wordQueue.length||wordPos>=wordQueue.length){box.style.display='block';$('english-c1-word-card').textContent='Повторение завершено';$('english-c1-word-translation').textContent='На сегодня карточек больше нет.';$('english-c1-word-example').textContent='';return}const w=wordQueue[wordPos];box.style.display='block';$('english-c1-word-card').textContent=w.word;$('english-c1-word-translation').textContent='Вспомни значение, затем выбери «Знаю» или «Повторить».';$('english-c1-word-example').textContent='Тема: '+w.theme;$('english-c1-word-progress').textContent=(wordPos+1)+' из '+wordQueue.length}
function rateWord(know){const w=wordQueue[wordPos];if(!w)return;const data=read(WORDS,{}),old=data[w.id]||{step:0,attempts:0};const shared=window.FamilyEnglishSRS?.rate(w,know);if(shared){old.attempts=shared.attempts;old.step=shared.step;old.dueAt=shared.dueAt;}else{old.attempts++;old.step=know?Math.min(5,old.step+1):0;const days=know?[1,3,7,14,30][Math.max(0,old.step-1)]:0;old.dueAt=Date.now()+(know?days*86400000:10*60000);}data[w.id]=old;write(WORDS,data);$('english-c1-word-translation').textContent=w.ru;$('english-c1-word-example').textContent=w.example+(w.exampleRu?'\n'+w.exampleRu:'');wordPos++;setTimeout(renderWordCard,650)}
function render(){const ready=unlocked(),host=$('english-c1-content');if(!host)return;$('english-c1-lock').textContent=ready?'Экзамен B2 сдан. Можно начинать C1.':'C1 откроется после успешной сдачи экзамена B2.';host.style.display=ready?'block':'none';$('english-c1-progress').textContent='Пройдено: '+count()+' из '+total+' блоков';$('english-c1-percent').textContent=Math.round(count()/total*100)+'%';$('english-c1-bar').style.width=Math.round(count()/total*100)+'%';$('english-c1-exam-start').disabled=count()!==total;$('english-c1-exam-start').textContent=read(EXAM).passed?'Экзамен C1 сдан':count()===total?'Начать экзамен C1':'Пройди все 54 блока для допуска';$('english-c1-exam-result').textContent=read(EXAM).passed?'Экзамен C1 успешно сдан. Результат сохранён на устройстве.':'Для зачёта нужно не менее 80%.';renderList('english-c1-grammar-list',grammar,'grammar');renderList('english-c1-vocab-list',themes,'vocab');renderList('english-c1-reading-list',readings,'reading');renderList('english-c1-listening-list',listening,'listening');renderSpeaking();renderWriting();renderMistakes()}
$('english-c1-stage-next')?.addEventListener('click',nextQuestion);
$('english-c1-stage-close')?.addEventListener('click',()=>{$('english-c1-stage').style.display='none';recognition?.abort();if('speechSynthesis'in window)window.speechSynthesis.cancel()});
$('english-c1-stage-mic')?.addEventListener('click',recordSpeaking);
$('english-c1-exam-start')?.addEventListener('click',()=>startQuiz('exam',0));
$('english-c1-review')?.addEventListener('click',()=>startQuiz('review',0,true));
$('english-c1-writing-input')?.addEventListener('input',e=>{writeDraft=e.target.value;saveDraft()});
$('english-c1-writing-complete')?.addEventListener('click',completeWriting);
$('english-c1-word-review')?.addEventListener('click',reviewWords);
$('english-c1-word-know')?.addEventListener('click',()=>rateWord(true));
$('english-c1-word-repeat')?.addEventListener('click',()=>rateWord(false));
$('english-c1-writing-close')?.addEventListener('click',closeWriting);
document.addEventListener('DOMContentLoaded',render);window.addEventListener('family-english-progress',render);window.addEventListener('storage',render);window.addEventListener('beforeunload',()=>{recognition?.abort();window.speechSynthesis?.cancel()});render();
window.FamilyEnglishC1={ready:unlocked,progress:()=>({done:count(),total,examPassed:read(EXAM).passed===true&&Number(read(EXAM).percent)>=80}),refresh:render};
})();