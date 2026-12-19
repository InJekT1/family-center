(()=>{'use strict';
const KEY='familyCenterEnglishC2_v1',EXAM='familyCenterEnglishC2Exam_v1',MISTAKES='familyCenterEnglishC2Mistakes_v1',DRAFTS='familyCenterEnglishC2Drafts_v1',WORDS='familyCenterEnglishC2Words_v1';
const $=id=>document.getElementById(id),read=(k,f={})=>{try{return JSON.parse(localStorage.getItem(k)||'null')??f}catch(e){return f}},write=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}},shuffle=a=>{const x=a.slice();for(let i=x.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[x[i],x[j]]=[x[j],x[i]]}return x};
const grammar=[
 {
  "title": "Advanced clefting and focus",
  "goal": "Выделяй контраст и ключевую информацию с помощью cleft-конструкций.",
  "theory": "Используй It is/was ... that/who для фокуса; What ... is ... для выделения целой идеи. Выбор конструкции зависит от того, какую часть сообщения нужно противопоставить.",
  "examples": [
   [
    "What the review exposed was not a lack of expertise but a failure to coordinate.",
    "Проверка выявила не недостаток компетенции, а неспособность координировать работу."
   ],
   [
    "It was the timing of the announcement that intensified public concern.",
    "Именно время объявления усилило обеспокоенность общества."
   ]
  ],
  "qs": [
   [
    "What the committee needs ___ a transparent account of the decision.",
    [
     "are",
     "is",
     "have been"
    ],
    "is",
    "What-clause в роли подлежащего обычно согласуется с единственным числом."
   ],
   [
    "It was the final paragraph ___ changed the interpretation.",
    [
     "which",
     "who",
     "that"
    ],
    "that",
    "В cleft-конструкции для фокуса используется that."
   ],
   [
    "___ matters most is whether the remedy is enforceable.",
    [
     "That",
     "What",
     "Which"
    ],
    "What",
    "What introduces the focused clause."
   ],
   [
    "It was not the cost but the delay ___ caused concern.",
    [
     "that",
     "what",
     "whose"
    ],
    "that",
    "That связывает выделенный элемент с придаточной частью."
   ],
   [
    "The point ___ I wish to emphasise is the long-term effect.",
    [
     "what",
     "that",
     "where"
    ],
    "that",
    "После point используется определительное that."
   ]
  ]
 },
 {
  "title": "Modal nuance and epistemic stance",
  "goal": "Точно выражай степень уверенности, необходимость и критику.",
  "theory": "Модальные формы различают вывод о прошлом (must have, may have), нереализованную обязанность (should have) и осторожную оценку (would appear to).",
  "examples": [
   [
    "The figures would appear to understate the scale of informal activity.",
    "Похоже, цифры занижают масштаб неформальной деятельности."
   ],
   [
    "The safeguards should have been introduced before the system went live.",
    "Меры защиты следовало внедрить до запуска системы."
   ]
  ],
  "qs": [
   [
    "The discrepancy ___ have resulted from a data-entry error.",
    [
     "must",
     "ought",
     "need"
    ],
    "must",
    "Must have выражает сильный вывод о прошлом."
   ],
   [
    "The proposal ___ appear attractive, but its costs are unclear.",
    [
     "would",
     "shall",
     "mustn't"
    ],
    "would",
    "Would appear to — осторожная оценка."
   ],
   [
    "They ___ have disclosed the conflict of interest.",
    [
     "should",
     "can",
     "may"
    ],
    "should",
    "Should have выражает критику невыполненной обязанности."
   ],
   [
    "The witness ___ have misunderstood the question; we cannot be certain.",
    [
     "might",
     "must",
     "will"
    ],
    "might",
    "Might have показывает возможность, а не уверенность."
   ],
   [
    "There is ___ reason to assume the figures are complete.",
    [
     "little",
     "few",
     "many"
    ],
    "little",
    "Little reason — устойчивое сочетание с неисчисляемым reason в значении основания."
   ]
  ]
 },
 {
  "title": "Ellipsis and substitution",
  "goal": "Избегай повторов и строй естественные сложные высказывания.",
  "theory": "So, neither, do so, one/ones и вспомогательные глаголы позволяют опускать уже понятные элементы. Важно сохранять грамматическую параллельность.",
  "examples": [
   [
    "The first proposal was rejected, and the second one was too.",
    "Первое предложение отклонили, и второе тоже."
   ],
   [
    "Some reviewers supported the change; others did not.",
    "Некоторые рецензенты поддержали изменение, другие — нет."
   ]
  ],
  "qs": [
   [
    "The northern branch expanded rapidly, and the southern one ___.",
    [
     "did so",
     "did it",
     "made"
    ],
    "did so",
    "Do so заменяет ранее названное действие."
   ],
   [
    "She had never chaired a hearing, and neither ___ I.",
    [
     "had",
     "did",
     "was"
    ],
    "had",
    "Neither + auxiliary + subject."
   ],
   [
    "Some applicants submitted references; others ___.",
    [
     "didn't",
     "not",
     "weren't"
    ],
    "didn't",
    "Вспомогательный глагол заменяет повтор действия."
   ],
   [
    "The revised model is more robust than the previous ___.",
    [
     "one",
     "ones",
     "it"
    ],
    "one",
    "One заменяет исчисляемое существительное в единственном числе."
   ],
   [
    "He promised to respond promptly, and he ___.",
    [
     "did",
     "so",
     "has"
    ],
    "did",
    "Did заменяет ранее названный глагол respond."
   ]
  ]
 },
 {
  "title": "Concession and complex contrast",
  "goal": "Строй сложные уступительные конструкции без потери логики.",
  "theory": "Уступку можно вводить с помощью much as, however + adjective/adverb, be that as it may, while/whereas и notwithstanding. Следи за порядком слов и пунктуацией.",
  "examples": [
   [
    "Much as the initiative is needed, its funding remains uncertain.",
    "Как бы ни была необходима эта инициатива, её финансирование остаётся неопределённым."
   ],
   [
    "Be that as it may, the evidence does not justify the conclusion.",
    "Как бы то ни было, доказательства не обосновывают этот вывод."
   ]
  ],
  "qs": [
   [
    "___ the policy is popular, its long-term effects remain unclear.",
    [
     "Much as",
     "Despite",
     "Nevertheless"
    ],
    "Much as",
    "Much as introduces a concessive clause."
   ],
   [
    "The method is costly. ___, it may prevent larger losses.",
    [
     "That said",
     "Inasmuch",
     "Whereas"
    ],
    "That said",
    "That said introduces a qualification."
   ],
   [
    "___ its apparent simplicity, the process is difficult to audit.",
    [
     "Notwithstanding",
     "Although",
     "However"
    ],
    "Notwithstanding",
    "Notwithstanding is followed by a noun phrase."
   ],
   [
    "Be that as it ___, further evidence is required.",
    [
     "may",
     "might",
     "does"
    ],
    "may",
    "Fixed expression: be that as it may."
   ],
   [
    "The first account is detailed, ___ the second is more balanced.",
    [
     "whereas",
     "despite",
     "albeit"
    ],
    "whereas",
    "Whereas contrasts two clauses."
   ]
  ]
 },
 {
  "title": "Inversion in formal argument",
  "goal": "Используй инверсию для акцента в формальном стиле.",
  "theory": "После only then, not until, under no circumstances, little и rarely вспомогательный глагол ставится перед подлежащим. Условную инверсию можно строить без if: Had..., Were..., Should....",
  "examples": [
   [
    "Not until the archive was opened did the scale of the omission become clear.",
    "Лишь после открытия архива стал ясен масштаб упущения."
   ],
   [
    "Had the assumptions been tested, the error might have been detected earlier.",
    "Если бы предположения проверили, ошибку могли бы обнаружить раньше."
   ]
  ],
  "qs": [
   [
    "Only when the records were compared ___ the inconsistency emerge.",
    [
     "did",
     "had",
     "was"
    ],
    "did",
    "Only when в начале требует инверсии в главной части."
   ],
   [
    "Under no circumstances ___ the original data be altered.",
    [
     "should",
     "it should",
     "does"
    ],
    "should",
    "Under no circumstances + modal + subject."
   ],
   [
    "Had the team checked the source, it ___ have avoided the error.",
    [
     "might",
     "will",
     "can"
    ],
    "might",
    "Had + subject — инверсия условного предложения третьего типа."
   ],
   [
    "Rarely ___ such a comprehensive account been published.",
    [
     "has",
     "have",
     "did"
    ],
    "has",
    "Rarely вызывает инверсию; account — единственное число."
   ],
   [
    "Should further evidence emerge, the panel ___ reconvene.",
    [
     "will",
     "would have",
     "had"
    ],
    "will",
    "Should в условной инверсии означает if."
   ]
  ]
 },
 {
  "title": "Nominalisation and information density",
  "goal": "Преобразуй глагольные идеи в компактный формальный стиль.",
  "theory": "Номинализация превращает действия и качества в существительные: assess → assessment, fail → failure. Не перегружай текст существительными: ясность важнее плотности.",
  "examples": [
   [
    "The committee's failure to consult residents undermined confidence.",
    "Неспособность комиссии проконсультироваться с жителями подорвала доверие."
   ],
   [
    "A reassessment of the evidence led to the withdrawal of the claim.",
    "Повторная оценка доказательств привела к отзыву утверждения."
   ]
  ],
  "qs": [
   [
    "The board decided to postpone the launch. Its ___ was announced yesterday.",
    [
     "decision",
     "deciding",
     "decisive"
    ],
    "decision",
    "Decision — существительное от decide."
   ],
   [
    "The system failed repeatedly. These repeated ___ affected users.",
    [
     "failures",
     "failing",
     "failed"
    ],
    "failures",
    "Failures — существительное во множественном числе."
   ],
   [
    "The team assessed the risk. The ___ took two weeks.",
    [
     "assessment",
     "assessing",
     "assessed"
    ],
    "assessment",
    "Assessment — номинализация глагола assess."
   ],
   [
    "They refused to disclose the figures. Their ___ raised concerns.",
    [
     "refusal",
     "refusing",
     "refused"
    ],
    "refusal",
    "Refusal — существительное от refuse."
   ],
   [
    "The policy was implemented gradually. Its gradual ___ reduced disruption.",
    [
     "implementation",
     "implementing",
     "implemented"
    ],
    "implementation",
    "Implementation — существительное от implement."
   ]
  ]
 },
 {
  "title": "Subjunctive and mandative structures",
  "goal": "Формулируй требования, рекомендации и необходимость.",
  "theory": "После recommend, insist, demand, essential и подобных слов в формальном английском используется base form: that it be done. В британском стиле возможна конструкция should + infinitive.",
  "examples": [
   [
    "The auditor insisted that the original records be retained.",
    "Аудитор настоял на сохранении исходных записей."
   ],
   [
    "It is essential that every exception be documented.",
    "Крайне важно документировать каждое исключение."
   ]
  ],
  "qs": [
   [
    "The panel recommended that the report ___ published in full.",
    [
     "be",
     "is",
     "was"
    ],
    "be",
    "Mandative subjunctive: base form после recommend."
   ],
   [
    "It is imperative that each request ___ logged.",
    [
     "be",
     "is",
     "has"
    ],
    "be",
    "После imperative that используется base form."
   ],
   [
    "They demanded that the supplier ___ the defect immediately.",
    [
     "rectify",
     "rectifies",
     "rectified"
    ],
    "rectify",
    "После demand that используется base form."
   ],
   [
    "The chair proposed that the meeting ___ adjourned.",
    [
     "be",
     "is",
     "being"
    ],
    "be",
    "Passive subjunctive: be + past participle."
   ],
   [
    "It was suggested that the review ___ independently.",
    [
     "be conducted",
     "is conducted",
     "conducted"
    ],
    "be conducted",
    "Формальная пассивная форма сослагательного наклонения."
   ]
  ]
 },
 {
  "title": "Counterfactual conditionals and mixed time",
  "goal": "Описывай сложные альтернативные сценарии.",
  "theory": "Смешанные условные предложения связывают прошлое условие с настоящим результатом или наоборот. Инверсия Had/Were/Should заменяет if в формальном стиле.",
  "examples": [
   [
    "If the data had been retained, we would now have a reliable baseline.",
    "Если бы данные сохранили, сейчас у нас была бы надёжная исходная точка."
   ],
   [
    "Were the assumptions different, the conclusion might change.",
    "Если бы предположения были другими, вывод мог бы измениться."
   ]
  ],
  "qs": [
   [
    "If the archive had survived, researchers ___ have access to the original files now.",
    [
     "would",
     "will",
     "had"
    ],
    "would",
    "Прошлое условие — настоящее следствие: mixed conditional."
   ],
   [
    "If I ___ in charge, I would publish the methodology.",
    [
     "were",
     "am",
     "had been"
    ],
    "were",
    "Were используется в нереальном условии."
   ],
   [
    "Had they acted sooner, the disruption ___ have been avoided.",
    [
     "could",
     "can",
     "will"
    ],
    "could",
    "Could have + past participle — возможный нереализованный результат."
   ],
   [
    "If the warning were clearer, fewer users ___ made the same mistake yesterday.",
    [
     "would have",
     "will have",
     "had"
    ],
    "would have",
    "Настоящее условие — прошлый результат."
   ],
   [
    "Were the proposal to fail, the board ___ need a contingency plan.",
    [
     "would",
     "will have",
     "had"
    ],
    "would",
    "Were + subject + to-infinitive — формальная условная инверсия."
   ]
  ]
 },
 {
  "title": "Discourse management and pragmatic precision",
  "goal": "Управляй ходом сложной дискуссии и уточняй позицию.",
  "theory": "Выражения to put this in perspective, for the avoidance of doubt, by the same token, that notwithstanding и insofar as задают точную связь между аргументами.",
  "examples": [
   [
    "For the avoidance of doubt, the estimate is not a spending commitment.",
    "Во избежание недоразумений: оценка не является обязательством потратить средства."
   ],
   [
    "By the same token, transparency must apply to unsuccessful projects.",
    "По той же логике прозрачность должна распространяться и на неудачные проекты."
   ]
  ],
  "qs": [
   [
    "___, the estimate should not be treated as a final budget.",
    [
     "For the avoidance of doubt",
     "By contrast to",
     "In the same"
    ],
    "For the avoidance of doubt",
    "Fixed phrase introducing clarification."
   ],
   [
    "The scheme benefits rural areas; ___, it may widen regional inequality.",
    [
     "that said",
     "inasmuch",
     "thereby"
    ],
    "that said",
    "That said introduces a qualification."
   ],
   [
    "The rule applies only ___ the data are publicly available.",
    [
     "insofar as",
     "nevertheless",
     "whereby"
    ],
    "insofar as",
    "Insofar as means to the extent that."
   ],
   [
    "___, the two proposals share the same underlying assumption.",
    [
     "By the same token",
     "In spite",
     "Whereas"
    ],
    "By the same token",
    "This phrase signals a parallel point."
   ],
   [
    "To put the matter ___ perspective, the change affects fewer than one per cent of users.",
    [
     "in",
     "on",
     "at"
    ],
    "in",
    "Fixed collocation: put something in perspective."
   ]
  ]
 },
 {
  "title": "Idiomatic collocation and register",
  "goal": "Используй точные устойчивые сочетания на уровне C2.",
  "theory": "На высоком уровне важны не редкие слова сами по себе, а естественные сочетания: lend credence, take precedence, draw a distinction, give rise to. Учитывай регистр и тип дополнения.",
  "examples": [
   [
    "The independent findings lend credence to the original hypothesis.",
    "Независимые результаты придают достоверность исходной гипотезе."
   ],
   [
    "Safety considerations must take precedence over convenience.",
    "Соображения безопасности должны иметь приоритет над удобством."
   ]
  ],
  "qs": [
   [
    "The new evidence may ___ credence to the account.",
    [
     "lend",
     "borrow",
     "give"
    ],
    "lend",
    "Lend credence to — придавать достоверность."
   ],
   [
    "In an emergency, public safety must take ___.",
    [
     "precedence",
     "preference",
     "priority over"
    ],
    "precedence",
    "Take precedence over — иметь приоритет."
   ],
   [
    "The report fails to ___ a distinction between correlation and causation.",
    [
     "draw",
     "make up",
     "do"
    ],
    "draw",
    "Draw a distinction between — проводить различие."
   ],
   [
    "The abrupt change could give ___ to unintended consequences.",
    [
     "rise",
     "raise",
     "growth"
    ],
    "rise",
    "Give rise to — приводить к чему-либо."
   ],
   [
    "The findings are broadly ___ with previous research.",
    [
     "consistent",
     "consequent",
     "consecutive"
    ],
    "consistent",
    "Consistent with — согласующийся с."
   ]
  ]
 }],themes=[["Governance & institutions",[["accountability","подотчётность","Public accountability requires transparent records."],["jurisdiction","юрисдикция","The court clarified its jurisdiction."],["oversight","надзор","Independent oversight reduced the risk."],["mandate","полномочия","The agency has a narrow mandate."],["legitimacy","легитимность","Public trust supports institutional legitimacy."],["compliance","соблюдение требований","Compliance must be independently verified."],["provision","положение документа","The provision applies to all contractors."],["abstruse","сложный для понимания; малопонятный","Although the theory is abstruse, its implications remain relevant to everyday policy.","Хотя теория сложна для понимания, её последствия важны для повседневной политики."],["discretion","усмотрение","Officials retain limited discretion."],["remit","сфера полномочий","The issue falls outside the committee's remit."],["institutional path dependence","институциональная зависимость от предшествующего пути","The governance review links institutional path dependence to the distribution of institutional authority."],["principal-agent problem","проблема принципала и агента","The governance review links principal-agent problem to the distribution of institutional authority."],["credible enforcement","надёжное обеспечение исполнения","The governance review links credible enforcement to the distribution of institutional authority."],["governance architecture","архитектура управления","The governance review links governance architecture to the distribution of institutional authority."],["regulatory arbitrage","регуляторный арбитраж","The governance review links regulatory arbitrage to the distribution of institutional authority."],["collective-action problem","проблема коллективного действия","The governance review links collective-action problem to the distribution of institutional authority."],["institutional equilibrium","институциональное равновесие","The governance review links institutional equilibrium to the distribution of institutional authority."],["delegated discretion","делегированное усмотрение","The governance review links delegated discretion to the distribution of institutional authority."],["accountability deficit","дефицит подотчётности","The governance review links accountability deficit to the distribution of institutional authority."],["coordination failure","сбой координации","The governance review links coordination failure to the distribution of institutional authority."]]],["Epistemology & evidence",[["corroborate","подтверждать","Several sources corroborate the account."],["inference","вывод","The inference is plausible but not certain."],["adumbrate","намечать; предварительно очерчивать","At the outset, the chair adumbrated a framework without committing to specific measures.","В начале председатель наметил общую схему, не связывая себя конкретными мерами."],["veracity","достоверность","The veracity of the claim remains disputed."],["premise","предпосылка","The argument rests on a questionable premise."],["falsifiable","опровержимый","A useful hypothesis should be falsifiable."],["conjecture","предположение","The explanation remains conjecture."],["discrepancy","расхождение","The audit identified a discrepancy."],["empirical","эмпирический","The policy needs empirical support."],["substantiation","обоснование","The allegation requires substantiation."],["epistemic warrant","эпистемическое обоснование","The philosophical account depends on epistemic warrant, which the author carefully distinguishes from related concepts."],["ontological commitment","онтологическое обязательство","The philosophical account depends on ontological commitment, which the author carefully distinguishes from related concepts."],["foundational premise","фундаментальная посылка","The philosophical account depends on foundational premise, which the author carefully distinguishes from related concepts."],["logical entailment","логическое следствие","The philosophical account depends on logical entailment, which the author carefully distinguishes from related concepts."],["hermeneutic circle","герменевтический круг","The philosophical account depends on hermeneutic circle, which the author carefully distinguishes from related concepts."],["conceptual necessity","концептуальная необходимость","The philosophical account depends on conceptual necessity, which the author carefully distinguishes from related concepts."],["modal ambiguity","модальная неоднозначность","The philosophical account depends on modal ambiguity, which the author carefully distinguishes from related concepts."],["counterfactual reasoning","контрфактическое рассуждение","The philosophical account depends on counterfactual reasoning, which the author carefully distinguishes from related concepts."],["normative force","нормативная сила","The philosophical account depends on normative force, which the author carefully distinguishes from related concepts."],["theoretical parsimony","теоретическая экономность","The philosophical account depends on theoretical parsimony, which the author carefully distinguishes from related concepts."]]],["Economics & incentives",[["externality","внешний эффект","Pollution is a negative externality."],["liquidity","ликвидность","The firm faced a temporary liquidity problem."],["volatility","изменчивость","Market volatility increased unexpectedly."],["elasticity","эластичность","Demand elasticity varies by product."],["allocation","распределение","Resource allocation should reflect need."],["disincentive","сдерживающий фактор","The fee may create a disincentive."],["subsidise","субсидировать","The programme will subsidise rural transport."],["fiscal","бюджетный","Fiscal constraints limit the options."],["marginal","предельный","The marginal benefit is relatively small."],["redistribution","перераспределение","Redistribution can reduce inequality."],["rent-seeking behaviour","извлечение ренты","The policy analysis examines rent-seeking behaviour under alternative economic assumptions."],["allocative inefficiency","неэффективность распределения ресурсов","The policy analysis examines allocative inefficiency under alternative economic assumptions."],["intertemporal trade-off","межвременной компромисс","The policy analysis examines intertemporal trade-off under alternative economic assumptions."],["market-clearing mechanism","механизм рыночного равновесия","The policy analysis examines market-clearing mechanism under alternative economic assumptions."],["distributional incidence","распределительное воздействие","The policy analysis examines distributional incidence under alternative economic assumptions."],["monetary accommodation","смягчение денежно-кредитной политики","The policy analysis examines monetary accommodation under alternative economic assumptions."],["fiscal headroom","бюджетный резерв","The policy analysis examines fiscal headroom under alternative economic assumptions."],["terms-of-trade shock","шок условий торговли","The policy analysis examines terms-of-trade shock under alternative economic assumptions."],["capital misallocation","неправильное распределение капитала","The policy analysis examines capital misallocation under alternative economic assumptions."],["path dependency","зависимость от предшествующего пути развития","The policy analysis examines path dependency under alternative economic assumptions."]]],["Law & accountability",[["precedent","прецедент","The ruling established a precedent."],["liability","ответственность","The contract defines liability clearly."],["redress","возмещение ущерба","Customers should have access to redress."],["injunction","судебный запрет","The court issued an injunction."],["negligence","халатность","The claim alleges professional negligence."],["waiver","отказ от права","The waiver must be explicit."],["disclosure","раскрытие информации","Disclosure rules protect investors."],["remedy","средство правовой защиты","The remedy must be proportionate."],["testimony","показания","The testimony contradicted the record."],["due process","надлежащая правовая процедура","Due process must be respected."],["constitutional convention","конституционный обычай","The judgment turns on constitutional convention, although the court leaves several questions unresolved."],["doctrinal coherence","доктринальная согласованность","The judgment turns on doctrinal coherence, although the court leaves several questions unresolved."],["least-restrictive-means test","тест наименее ограничительных средств","The judgment turns on least-restrictive-means test, although the court leaves several questions unresolved."],["judicial deference","судебное уважение к усмотрению властей","The judgment turns on judicial deference, although the court leaves several questions unresolved."],["extraterritorial jurisdiction","экстерриториальная юрисдикция","The judgment turns on extraterritorial jurisdiction, although the court leaves several questions unresolved."],["due diligence obligation","обязательство проявлять должную осмотрительность","The judgment turns on due diligence obligation, although the court leaves several questions unresolved."],["procedural safeguard","процессуальная гарантия","The judgment turns on procedural safeguard, although the court leaves several questions unresolved."],["statutory interpretation","толкование закона","The judgment turns on statutory interpretation, although the court leaves several questions unresolved."],["remedial jurisdiction","юрисдикция по предоставлению средств правовой защиты","The judgment turns on remedial jurisdiction, although the court leaves several questions unresolved."],["legal standing","право на обращение в суд","The judgment turns on legal standing, although the court leaves several questions unresolved."]]],["Technology & systems",[["interoperability","совместимость систем","Interoperability prevents isolated data systems."],["provenance","происхождение данных","Data provenance should be documented."],["obfuscation","маскировка","Obfuscation can hinder independent review."],["resilience","устойчивость","Resilience depends on tested recovery plans."],["latency","задержка","Latency increased during peak demand."],["degradation","ухудшение","Model degradation must be monitored."],["traceability","прослеживаемость","Traceability helps identify errors."],["redundancy","избыточность","Redundancy improves system reliability."],["extrapolation","экстраполяция","Extrapolation beyond the sample is risky."],["vulnerability","уязвимость","The assessment identified a vulnerability."]]],["Diplomacy & negotiation",[["concession","уступка","The final draft includes a concession."],["impasse","тупик","Negotiations reached an impasse."],["reciprocity","взаимность","Reciprocity can build confidence."],["backchannel","неофициальный канал","A backchannel helped restart talks."],["ratification","ратификация","The agreement requires ratification."],["standoff","противостояние","The standoff lasted several weeks."],["assurances","гарантии","Both sides requested written assurances."],["alignment","согласование","The teams sought policy alignment."],["mediation","посредничество","Mediation prevented further escalation."],["goodwill","добрая воля","The gesture was intended to restore goodwill."],["strategic ambiguity","стратегическая неопределённость","The diplomatic assessment treats strategic ambiguity as a central factor in regional stability."],["deterrence posture","позиция сдерживания","The diplomatic assessment treats deterrence posture as a central factor in regional stability."],["security dilemma","дилемма безопасности","The diplomatic assessment treats security dilemma as a central factor in regional stability."],["credible commitment","достоверное обязательство","The diplomatic assessment treats credible commitment as a central factor in regional stability."],["escalation threshold","порог эскалации","The diplomatic assessment treats escalation threshold as a central factor in regional stability."],["diplomatic signalling","дипломатическое сигнализирование","The diplomatic assessment treats diplomatic signalling as a central factor in regional stability."],["sovereignty claim","притязание на суверенитет","The diplomatic assessment treats sovereignty claim as a central factor in regional stability."],["multilateral framework","многосторонняя структура","The diplomatic assessment treats multilateral framework as a central factor in regional stability."],["geopolitical alignment","геополитическое сближение","The diplomatic assessment treats geopolitical alignment as a central factor in regional stability."],["negotiated settlement","урегулирование путём переговоров","The diplomatic assessment treats negotiated settlement as a central factor in regional stability."]]],["Culture & intellectual life",[["canon","канон","The novel became part of the literary canon."],["aesthetic","эстетический","The exhibition explores aesthetic judgement."],["subtext","подтекст","The dialogue contains political subtext."],["ambiguity","неоднозначность","The ending deliberately preserves ambiguity."],["attribution","установление авторства","Clear attribution recognises the original contributor."],["zeitgeist","дух времени","The film captured the zeitgeist."],["nuance","нюанс","The translation preserves every nuance."],["pastiche","стилизация","The work is a playful pastiche."],["discourse","дискурс","The debate changed public discourse."],["intertextuality","интертекстуальность","Intertextuality enriches the interpretation."],["aesthetic distance","эстетическая дистанция","The critic identifies aesthetic distance as a defining feature of the novel's structure."],["intertextual resonance","интертекстуальный резонанс","The critic identifies intertextual resonance as a defining feature of the novel's structure."],["unreliable narration","ненадёжное повествование","The critic identifies unreliable narration as a defining feature of the novel's structure."],["diegetic frame","диегетическая рамка","The critic identifies diegetic frame as a defining feature of the novel's structure."],["formal experimentation","формальный эксперимент","The critic identifies formal experimentation as a defining feature of the novel's structure."],["genre subversion","подрыв жанровых условностей","The critic identifies genre subversion as a defining feature of the novel's structure."],["symbolic register","символический регистр","The critic identifies symbolic register as a defining feature of the novel's structure."],["stylistic economy","стилистическая экономность","The critic identifies stylistic economy as a defining feature of the novel's structure."],["literary allusion","литературная аллюзия","The critic identifies literary allusion as a defining feature of the novel's structure."],["interpretive plurality","множественность интерпретаций","The critic identifies interpretive plurality as a defining feature of the novel's structure."]]],["Research & methodology",[["triangulation","триангуляция","Triangulation combines several evidence sources."],["replicability","воспроизводимость","Replicability strengthens scientific confidence."],["confounder","смешивающий фактор","The team controlled for a confounder."],["sampling frame","основа выборки","The sampling frame excluded remote areas."],["longitudinal","долгосрочный","A longitudinal study tracks change."],["operationalise","операционализировать","Researchers must operationalise the concept."],["robustness","устойчивость результатов","Robustness checks produced similar results."],["endogeneity","эндогенность","Endogeneity complicates causal interpretation."],["attrition","выбывание участников","Participant attrition affected the study."],["replication","повторное исследование","The replication confirmed the result."],["causal identification","идентификация причинного эффекта","The empirical strategy addresses causal identification before interpreting the estimated effect."],["endogeneity concern","проблема эндогенности","The empirical strategy addresses endogeneity concern before interpreting the estimated effect."],["identification strategy","стратегия идентификации","The empirical strategy addresses identification strategy before interpreting the estimated effect."],["measurement invariance","инвариантность измерения","The empirical strategy addresses measurement invariance before interpreting the estimated effect."],["posterior distribution","апостериорное распределение","The empirical strategy addresses posterior distribution before interpreting the estimated effect."],["prior specification","задание априорного распределения","The empirical strategy addresses prior specification before interpreting the estimated effect."],["robustness criterion","критерий устойчивости","The empirical strategy addresses robustness criterion before interpreting the estimated effect."],["model specification","спецификация модели","The empirical strategy addresses model specification before interpreting the estimated effect."],["external validity","внешняя валидность","The empirical strategy addresses external validity before interpreting the estimated effect."],["uncertainty quantification","количественная оценка неопределённости","The empirical strategy addresses uncertainty quantification before interpreting the estimated effect."]]],["Environment & systems change",[["biodiversity","биоразнообразие","Biodiversity supports resilient ecosystems."],["mitigation","смягчение последствий","Mitigation requires long-term investment."],["adaptation","адаптация","Adaptation plans must reflect local risks."],["sequestration","поглощение и хранение","Carbon sequestration varies by habitat."],["watershed","водосборный бассейн","The watershed crosses administrative borders."],["decarbonisation","декарбонизация","Decarbonisation changes industrial processes."],["circularity","цикличность","Circularity reduces material waste."],["regeneration","восстановление экосистемы","Regeneration can strengthen damaged habitats."],["reclamation","восстановление земель","Land reclamation requires careful monitoring."],["threshold","порог","The ecosystem may be near a threshold."]]],["Precision & rhetoric",[["salient","существенный","The most salient issue is affordability."],["cogent","убедительный","She presented a cogent argument."],["untenable","несостоятельный","The original assumption is untenable."],["ostensible","кажущийся","The ostensible purpose was consultation."],["pervasive","широко распространённый","The problem is pervasive across sectors."],["equivocal","двусмысленный","The response was deliberately equivocal."],["unequivocal","недвусмысленный","The evidence is not unequivocal."],["intractable","трудноразрешимый","The dispute proved intractable."],["provisional","предварительный","The figures are provisional."],["commensurate","соразмерный","The penalty should be commensurate with harm."],["rhetorical concession","риторическая уступка","The essay uses rhetorical concession to qualify its central claim without abandoning it."],["qualified endorsement","оговорённая поддержка","The essay uses qualified endorsement to qualify its central claim without abandoning it."],["strategic omission","стратегическое умолчание","The essay uses strategic omission to qualify its central claim without abandoning it."],["argumentative burden","бремя аргументации","The essay uses argumentative burden to qualify its central claim without abandoning it."],["semantic precision","семантическая точность","The essay uses semantic precision to qualify its central claim without abandoning it."],["deliberate understatement","намеренное преуменьшение","The essay uses deliberate understatement to qualify its central claim without abandoning it."],["inferential leap","логический скачок в рассуждении","The essay uses inferential leap to qualify its central claim without abandoning it."],["conceptual slippage","смысловое смещение понятия","The essay uses conceptual slippage to qualify its central claim without abandoning it."],["discursive asymmetry","дискурсивная асимметрия","The essay uses discursive asymmetry to qualify its central claim without abandoning it."],["nuanced qualification","тонкая оговорка","The essay uses nuanced qualification to qualify its central claim without abandoning it."]]],["Legal doctrine",[["enforceability","исполнимость","The court considered the enforceability of the clause.","Суд рассмотрел исполнимость этого положения."],["indemnity","обязательство возместить убытки","The agreement includes an indemnity for negligent handling.","Соглашение предусматривает возмещение убытков из-за небрежного обращения."],["arbitration","арбитраж","The parties chose international arbitration to resolve their contractual dispute.","Стороны выбрали международный арбитраж для разрешения договорного спора."],["apocryphal","недостоверный; апокрифический","The historian dismissed the apocryphal anecdote because no contemporary source supported it.","Историк отверг недостоверный рассказ, поскольку его не подтверждал ни один современный источник."],["fiduciary","фидуциарный","A fiduciary duty requires loyalty to the client.","Фидуциарная обязанность требует лояльности к клиенту."],["tortious","деликтный","The claimant alleged tortious conduct after the company ignored repeated safety warnings.","Истец заявил о деликтном правонарушении после того, как компания проигнорировала неоднократные предупреждения о безопасности."],["statutory","предусмотренный законом","The agency must follow its statutory duties.","Ведомство обязано выполнять предусмотренные законом обязанности."],["derogation","отступление от нормы","Any derogation from the standard requires a reasoned decision and public notice.","Любое отступление от стандарта требует мотивированного решения и публичного уведомления."],["admissibility","допустимость доказательства","The judge questioned the admissibility of the recording.","Судья поставил под вопрос допустимость записи."],["restitution","реституция; возврат полученного","The remedy may require restitution of the property.","Способ защиты может предусматривать возврат имущества."]]],["Philosophical analysis",[["epistemic","эпистемический","The disagreement is partly epistemic because the parties trust different sources of evidence.","Разногласие отчасти связано с познанием, поскольку стороны доверяют разным источникам доказательств."],["ontological","онтологический","The paper raises an ontological question about what counts as a social institution.","В статье ставится онтологический вопрос о том, что можно считать социальным институтом."],["teleological","телеологический","A teleological account explains practice by its purpose.","Телеологическое объяснение раскрывает практику через её цель."],["axiomatic","аксиоматический","The argument treats equal access as axiomatic.","В аргументации равный доступ рассматривается как аксиома."],["dialectical","диалектический","The author adopts a dialectical approach, examining how opposing forces shape change.","Автор использует диалектический подход и рассматривает, как противоположные силы формируют изменения."],["hermeneutic","герменевтический","A hermeneutic reading considers the historical context in which the text was written.","Герменевтическое прочтение учитывает исторический контекст, в котором был написан текст."],["reductive","чрезмерно упрощённый","It would be reductive to blame one factor alone.","Было бы чрезмерным упрощением винить только один фактор."],["incommensurable","несоизмеримый","The theories rely on partly incommensurable assumptions.","Теории опираются на отчасти несоизмеримые предпосылки."],["antithetical","прямо противоположный","The proposal is antithetical to equal treatment.","Предложение прямо противоречит равному обращению."],["prescriptive","предписывающий","The chapter is analytical rather than prescriptive.","Глава носит аналитический, а не предписывающий характер."]]],["Complex systems",[["nonlinearity","нелинейность","Nonlinearity can produce disproportionate effects when a system approaches a critical threshold.","Нелинейность может приводить к несоразмерным последствиям, когда система приближается к критическому порогу."],["path dependence","зависимость от предшествующего пути","Path dependence can preserve inefficient arrangements long after their original purpose disappears.","Зависимость от предшествующего пути может сохранять неэффективные порядки даже после исчезновения их первоначальной цели."],["cascading","каскадный","A cascading failure disrupted payment services and several connected systems.","Каскадный сбой нарушил работу платёжных сервисов и нескольких связанных систем."],["systemic","системный","The review found a systemic weakness that affected every regional office.","Проверка выявила системную слабость, затронувшую все региональные отделения."],["emergent","возникающий в результате взаимодействия","The model captures emergent patterns that cannot be explained by individual decisions alone.","Модель отражает возникающие закономерности, которые нельзя объяснить только отдельными решениями."],["stochastic","стохастический; вероятностный","A stochastic model represents uncertainty by assigning probabilities to possible outcomes.","Стохастическая модель описывает неопределённость, назначая вероятности возможным результатам."],["interdependency","взаимозависимость","Interdependency between power, water, and transport networks complicates emergency planning.","Взаимозависимость энергетических, водных и транспортных сетей усложняет планирование действий в чрезвычайных ситуациях."],["fragility","хрупкость; уязвимость","The crisis exposed the fragility of supply chains that relied on a single port.","Кризис выявил уязвимость цепочек поставок, зависевших от одного порта."],["irreversibility","необратимость","The assessment considered the irreversibility of environmental damage to the wetland.","При оценке учитывали необратимость экологического ущерба, нанесённого водно-болотным угодьям."],["endogenous","эндогенный","The analysis treats change as an endogenous process.","В анализе изменения рассматриваются как эндогенный процесс."],["emergent behaviour","эмерджентное поведение","The systems analysis uses emergent behaviour to explain how local disruptions can spread."],["nonlinear dynamics","нелинейная динамика","The systems analysis uses nonlinear dynamics to explain how local disruptions can spread."],["feedback mechanism","механизм обратной связи","The systems analysis uses feedback mechanism to explain how local disruptions can spread."],["systemic fragility","системная хрупкость","The systems analysis uses systemic fragility to explain how local disruptions can spread."],["threshold effect","пороговый эффект","The systems analysis uses threshold effect to explain how local disruptions can spread."],["adaptive capacity","адаптационный потенциал","The systems analysis uses adaptive capacity to explain how local disruptions can spread."],["cascade failure","каскадный отказ","The systems analysis uses cascade failure to explain how local disruptions can spread."],["network externality","сетевой внешний эффект","The systems analysis uses network externality to explain how local disruptions can spread."],["resilience engineering","проектирование устойчивости","The systems analysis uses resilience engineering to explain how local disruptions can spread."],["contagion mechanism","механизм распространения кризиса","The systems analysis uses contagion mechanism to explain how local disruptions can spread."]]],["Rhetorical precision",[["perspicacious","проницательный","Her perspicacious reading exposed a hidden assumption.","Её проницательное прочтение выявило скрытую предпосылку."],["trenchant","резкий и убедительный","The editorial offered a trenchant critique of the government's short-term economic strategy.","В редакционной статье была дана резкая и убедительная критика краткосрочной экономической стратегии правительства."],["circumscribe","ограничивать; очерчивать рамки","The agreement circumscribes the reuse of personal data.","Соглашение ограничивает повторное использование персональных данных."],["qualify","уточнять; смягчать категоричность","The researcher qualified the conclusion after discovering gaps in the underlying evidence.","Исследователь смягчил категоричность вывода, обнаружив пробелы в доказательной базе."],["conflate","смешивать разные понятия","The report conflates public approval with evidence that the policy is effective.","В отчёте смешиваются общественное одобрение и доказательства эффективности политики."],["elucidate","прояснять","The final section elucidates the two principles.","В заключительном разделе проясняются два принципа."],["assiduous","усердный; кропотливый","Her assiduous attention to detail prevented several costly errors during the review.","Её кропотливое внимание к деталям предотвратило несколько дорогостоящих ошибок во время проверки."],["substantive","существенный; содержательный","The parties reached substantive agreement on funding, although legal details remain unresolved.","Стороны достигли содержательного согласия по финансированию, хотя юридические детали ещё не урегулированы."],["perfunctory","формальный; для галочки","A perfunctory consultation cannot replace meaningful engagement with affected communities.","Формальная консультация не может заменить содержательное взаимодействие с затронутыми сообществами."],["invidious","несправедливый","The comparison creates an invidious distinction between groups with unequal access to resources.","Это сравнение создаёт несправедливое разделение между группами с неравным доступом к ресурсам."],["discursive positioning","дискурсивное позиционирование","The linguistic study examines discursive positioning in naturally occurring discourse."],["semantic prosody","семантическая просодия","The linguistic study examines semantic prosody in naturally occurring discourse."],["pragmatic implicature","прагматическая импликатура","The linguistic study examines pragmatic implicature in naturally occurring discourse."],["register shift","смена речевого регистра","The linguistic study examines register shift in naturally occurring discourse."],["metadiscursive cue","метадискурсивный маркер","The linguistic study examines metadiscursive cue in naturally occurring discourse."],["lexical entrenchment","лексическая закреплённость","The linguistic study examines lexical entrenchment in naturally occurring discourse."],["polysemy resolution","разрешение полисемии","The linguistic study examines polysemy resolution in naturally occurring discourse."],["indexical meaning","индексальное значение","The linguistic study examines indexical meaning in naturally occurring discourse."],["illocutionary force","иллокутивная сила","The linguistic study examines illocutionary force in naturally occurring discourse."],["marked construction","маркированная конструкция","The linguistic study examines marked construction in naturally occurring discourse."]]],["Institutional economics",[["rent-seeking","извлечение ренты","The reform aims to reduce rent-seeking by making public contracts more transparent.","Реформа направлена на сокращение извлечения ренты за счёт большей прозрачности государственных контрактов."],["fungibility","взаимозаменяемость","Fungibility makes the final use of funds harder to trace.","Взаимозаменяемость затрудняет отслеживание конечного использования средств."],["pecuniary","денежный; финансовый","The decision involved pecuniary incentives that could influence the experts' judgement.","При принятии решения учитывались денежные стимулы, способные повлиять на суждения экспертов."],["asymmetry","асимметрия","Information asymmetry can weaken consumer choice in complex financial markets.","Информационная асимметрия может ограничивать выбор потребителей на сложных финансовых рынках."],["monopsony","монопсония","A dominant employer may exercise monopsony power.","Крупнейший работодатель может обладать монопсонической властью."],["oligopoly","олигополия","In an oligopoly, firms influence one another's decisions.","В условиях олигополии компании влияют на решения друг друга."],["countercyclical","контрциклический","Countercyclical spending can support demand when private investment falls sharply.","Контрциклические расходы могут поддержать спрос, когда частные инвестиции резко сокращаются."],["insolvency","неплатёжеспособность","The directors sought advice as insolvency approached.","Руководители обратились за консультацией при угрозе неплатёжеспособности."],["solvency","платёжеспособность","The lender assessed long-term solvency before approving the infrastructure loan.","Кредитор оценил долгосрочную платёжеспособность перед одобрением инфраструктурного займа."],["arbitrage","арбитраж","The strategy relies on arbitrage between markets.","Стратегия основана на арбитраже между рынками."]]],["Advanced legal reasoning",[["estoppel","эстоппель; запрет противоречивого поведения","The claimant relied on estoppel after the other party changed its position.","Истец сослался на эстоппель после того, как другая сторона изменила свою позицию."],["severability","отделимость положения договора","The severability clause preserves the rest of the agreement if one term is invalid.","Положение об отделимости сохраняет остальную часть соглашения, если один пункт недействителен."],["jurisprudence","юриспруденция; судебная доктрина","The judgment draws on established jurisprudence concerning proportionality and due process.","В решении используется сложившаяся судебная доктрина соразмерности и надлежащей правовой процедуры."],["burden of proof","бремя доказывания","The burden of proof rests with the claimant.","Бремя доказывания лежит на истце."],["standard of review","стандарт судебной проверки","The court applied a deferential standard of review.","Суд применил стандарт проверки, предусматривающий уважение к усмотрению нижестоящего органа."],["remand","направлять дело на новое рассмотрение","The appeal court decided to remand the case.","Апелляционный суд решил направить дело на новое рассмотрение."],["injunctive relief","судебный запрет как средство защиты","The claimant sought injunctive relief to prevent disclosure.","Истец потребовал судебного запрета, чтобы предотвратить раскрытие информации."],["without prejudice","без ущерба для прав и позиций сторон","The offer was made without prejudice to the ongoing proceedings.","Предложение было сделано без ущерба для позиций сторон в текущем разбирательстве."],["prima facie","на первый взгляд; prima facie","The documents established a prima facie case of negligence.","Документы на первый взгляд подтверждали наличие халатности."],["proportionality test","тест на соразмерность","The court applied a proportionality test to the restriction.","Суд применил тест на соразмерность к этому ограничению."]]],["Logic and philosophy of knowledge",[["counterfactual","контрфактический","The paper uses a counterfactual scenario to test the claim.","В статье используется контрфактический сценарий для проверки утверждения."],["non sequitur","логически не следующий вывод","The conclusion is a non sequitur because the premises do not support it.","Вывод логически не следует из посылок, поскольку они его не подтверждают."],["tautology","тавтология","The definition risks becoming a tautology because it repeats the concept it should explain.","Это определение рискует превратиться в тавтологию, поскольку повторяет понятие, которое должно объяснять."],["parsimony","экономность объяснения","The principle of parsimony favours the less complicated explanation.","Принцип экономности объяснения отдаёт предпочтение менее сложной версии."],["ontic","онтический; относящийся к сущему","The author distinguishes ontic claims from ontological assumptions.","Автор различает онтические утверждения и онтологические предпосылки."],["normativity","нормативность","The chapter examines the normativity of legal principles.","В главе рассматривается нормативность правовых принципов."],["phenomenology","феноменология","The analysis draws on phenomenology to describe lived experience.","В анализе используется феноменология для описания переживаемого опыта."],["fallibilism","фаллибилизм; признание возможности ошибки","Fallibilism treats even well-supported beliefs as open to revision.","Фаллибилизм допускает пересмотр даже хорошо обоснованных убеждений."],["inference rule","правило вывода","The inference rule is valid only under stated conditions.","Правило вывода действительно только при указанных условиях."],["conceptual scheme","концептуальная схема","The debate concerns the conceptual scheme used to classify evidence.","Дискуссия касается концептуальной схемы, используемой для классификации доказательств."]]],["Complexity and adaptive systems",[["feedback loop","петля обратной связи","A feedback loop can amplify or dampen an initial change.","Петля обратной связи может усиливать или ослаблять первоначальное изменение."],["tipping point","точка перелома","The system may be approaching a tipping point.","Система может приближаться к точке перелома."],["contagion","эффект распространения; заражение","Financial contagion can spread across interconnected markets.","Финансовый эффект распространения может охватить взаимосвязанные рынки."],["bifurcation","бифуркация","The model identifies a bifurcation under changing conditions.","Модель выявляет бифуркацию при изменении условий."],["criticality","критичность; состояние на грани перехода","The network operates close to criticality, where a small disturbance may trigger wider disruption.","Сеть работает вблизи критического состояния, при котором небольшое возмущение может вызвать масштабный сбой."],["network effect","сетевой эффект","The platform's value grows through a network effect.","Ценность платформы растёт благодаря сетевому эффекту."],["modularity","модульность","Modularity allows the system to be adapted without a full redesign.","Модульность позволяет адаптировать систему без полной переработки."],["absorptive capacity","способность усваивать знания и технологии","The organisation invested in its absorptive capacity.","Организация инвестировала в развитие способности усваивать знания и технологии."],["coupling","связанность элементов системы","Tight coupling makes failures harder to contain.","Тесная связанность элементов системы затрудняет локализацию сбоев."],["decoupling","разделение взаимосвязанных процессов","Decoupling the services reduced the impact of outages.","Разделение служб снизило влияние сбоев."]]],["Rhetoric and literary analysis",[["zeugma","зевгма","The sentence uses zeugma to create a compact comic effect.","В предложении используется зевгма для создания лаконичного комического эффекта."],["anaphora","анафора","The repeated opening phrase is an example of anaphora.","Повторяющаяся начальная фраза — пример анафоры."],["chiasmus","хиазм","The slogan uses chiasmus to make the contrast memorable.","В лозунге используется хиазм, чтобы сделать контраст запоминающимся."],["litotes","литота","The phrase 'not uncommon' is a familiar example of litotes.","Выражение «не редкость» — знакомый пример литоты."],["metonymy","метонимия","The text uses metonymy when it refers to the crown.","В тексте используется метонимия, когда упоминается корона."],["synecdoche","синекдоха","The writer uses synecdoche by referring to workers as 'hands'.","Автор использует синекдоху, называя работников «руками»."],["parataxis","паратаксис","Parataxis places clauses side by side without subordination.","Паратаксис располагает предложения рядом без подчинения."],["hypotaxis","гипотаксис","Hypotaxis creates a hierarchy of dependent clauses.","Гипотаксис создаёт иерархию зависимых придаточных предложений."],["aporia","апория","The essay ends with an aporia rather than a firm answer.","Эссе заканчивается апорией, а не однозначным ответом."],["bathos","батос; резкий переход от возвышенного к низкому","The final detail creates bathos after the elevated opening.","Последняя деталь создаёт батос после возвышенного вступления."]]],["Political economy and diplomacy",[["realpolitik","реальная политика","The negotiations reflected realpolitik rather than shared ideals.","Переговоры отражали реальную политику, а не общие идеалы."],["supranational","наднациональный","The treaty created a supranational institution with authority over several policy areas.","Договор создал наднациональный институт, обладающий полномочиями в нескольких областях политики."],["subsidiarity","принцип субсидиарности","Subsidiarity assigns decisions to the lowest effective level.","Принцип субсидиарности относит принятие решений к наиболее низкому эффективному уровню."],["hegemony","гегемония","The author examines the cultural basis of hegemony.","Автор рассматривает культурные основы гегемонии."],["rentier","рентный; основанный на рентных доходах","The study analyses the incentives in a rentier economy.","Исследование анализирует стимулы в рентной экономике."],["seigniorage","сеньораж; доход от выпуска денег","Seigniorage can provide revenue to a monetary authority.","Сеньораж может приносить доход денежным властям."],["capital flight","бегство капитала","Uncertainty over property rights contributed to capital flight from the region.","Неопределённость в вопросах прав собственности способствовала оттоку капитала из региона."],["sovereign risk","суверенный риск","Investors reassessed sovereign risk after the fiscal crisis.","После бюджетного кризиса инвесторы пересмотрели оценку суверенного риска."],["policy conditionality","обусловленность политики требованиями","The loan included strict policy conditionality linked to changes in public spending.","Займ сопровождался строгими условиями экономической политики, связанными с изменением государственных расходов."],["strategic autonomy","стратегическая автономия","The agreement aims to strengthen strategic autonomy.","Соглашение направлено на укрепление стратегической автономии."]]]],readings=[
 {
  "title": "When a model becomes an authority",
  "text": "A predictive model can help institutions allocate attention, but its apparent precision may conceal choices that are neither neutral nor inevitable. Training data reflect past decisions; categories encode assumptions; and the threshold for intervention determines whose circumstances receive scrutiny. These choices do not make automated analysis useless. They make governance indispensable. A responsible institution should document the model's intended purpose, test performance across relevant groups, and provide a route for challenging consequential decisions. It should also distinguish between a signal that warrants investigation and evidence sufficient to justify action. The temptation to treat a numerical output as an answer is strongest when workloads are high and accountability is diffuse. Yet delegating judgement does not remove responsibility. It merely makes the chain of responsibility harder to see. Effective oversight therefore requires technical expertise, public explanation and the willingness to suspend a system when its limitations outweigh its benefits.",
  "qs": [
   [
    "What is the central warning of the passage?",
    [
     "Numerical outputs can conceal human choices and assumptions.",
     "Predictive models are always inaccurate.",
     "Institutions should avoid collecting data."
    ],
    "Numerical outputs can conceal human choices and assumptions.",
    "The passage argues for governance, not rejection."
   ],
   [
    "What distinction should institutions preserve?",
    [
     "Between a signal for investigation and sufficient evidence for action.",
     "Between public and private institutions.",
     "Between technical and non-technical staff."
    ],
    "Between a signal for investigation and sufficient evidence for action.",
    "The passage explicitly makes this distinction."
   ],
   [
    "Why can responsibility become harder to see?",
    [
     "Judgement is delegated through a complex chain.",
     "Models publish too many reports.",
     "Workloads are always low."
    ],
    "Judgement is delegated through a complex chain.",
    "The final lines describe diffuse responsibility."
   ],
   [
    "Which response is recommended?",
    [
     "Document purpose, test groups and enable challenges.",
     "Publish model source code in every case.",
     "Use one universal threshold."
    ],
    "Document purpose, test groups and enable challenges.",
    "These are the governance measures listed."
   ],
   [
    "What is the author's attitude?",
    [
     "Cautious but pragmatic.",
     "Entirely dismissive.",
     "Uncritically enthusiastic."
    ],
    "Cautious but pragmatic.",
    "The text recognises utility while insisting on oversight."
   ]
  ]
 },
 {
  "title": "The hidden cost of convenience",
  "text": "Digital services are often evaluated by the speed with which a user can complete a transaction. This measure is attractive because it is easy to collect and compare. However, a frictionless interface may simply transfer effort elsewhere: to support staff, family members, or people who cannot use the default route. A system that removes a confirmation step may reduce average completion time while increasing the cost of correcting mistakes. Likewise, an automated process may appear efficient until an unusual case requires human intervention. None of this implies that convenience is undesirable. Rather, it suggests that convenience should be assessed across the whole service, including recovery, accessibility and the distribution of effort. The most meaningful measure is not how quickly the typical user proceeds, but whether different users can reach a fair outcome without unreasonable assistance. Good design therefore treats exceptions as part of the service, not as evidence that the user has failed.",
  "qs": [
   [
    "What does the passage say about frictionless design?",
    [
     "It can shift effort and costs to other people.",
     "It always improves fairness.",
     "It removes the need for support."
    ],
    "It can shift effort and costs to other people.",
    "The passage highlights displaced effort."
   ],
   [
    "Why can average completion time mislead?",
    [
     "It may ignore the cost of correcting errors.",
     "It is impossible to calculate.",
     "It measures only staff satisfaction."
    ],
    "It may ignore the cost of correcting errors.",
    "The example concerns hidden correction costs."
   ],
   [
    "What should service evaluation include?",
    [
     "Recovery, accessibility and distribution of effort.",
     "Only speed and visual simplicity.",
     "The number of automated steps."
    ],
    "Recovery, accessibility and distribution of effort.",
    "These dimensions are explicitly named."
   ],
   [
    "How should exceptions be treated?",
    [
     "As part of the service design.",
     "As user failure.",
     "As rare events that can be ignored."
    ],
    "As part of the service design.",
    "The final sentence states this principle."
   ],
   [
    "What is the main point?",
    [
     "Convenience must be assessed across the whole user journey.",
     "Digital services should be slower.",
     "Automation should be removed."
    ],
    "Convenience must be assessed across the whole user journey.",
    "The author argues for broader evaluation."
   ]
  ]
 },
 {
  "title": "The limits of consensus",
  "text": "Consensus is frequently presented as the ideal outcome of deliberation. In practice, however, agreement can mean several different things: shared understanding, a negotiated compromise, reluctant acceptance, or the absence of an effective way to object. These states should not be confused. A decision reached after serious disagreement may be more robust than one produced by apparent unanimity, because the former has been tested against competing assumptions. The quality of a process therefore depends less on the number of objections than on whether participants can raise them without penalty and whether the final account records how they were addressed. This does not mean that every decision must remain open indefinitely. Institutions need ways to conclude discussion and assign responsibility. But closure should follow scrutiny rather than substitute for it. A mature culture of decision-making makes room for dissent, explains why alternatives were rejected and remains willing to revise a conclusion when material evidence changes.",
  "qs": [
   [
    "Which meanings of consensus are distinguished?",
    [
     "Shared understanding, compromise, reluctant acceptance and inability to object.",
     "Only unanimous voting and majority voting.",
     "Agreement between experts and the public."
    ],
    "Shared understanding, compromise, reluctant acceptance and inability to object.",
    "The passage lists these interpretations."
   ],
   [
    "Why might disagreement improve a decision?",
    [
     "It tests assumptions against competing views.",
     "It guarantees unanimous support.",
     "It prevents institutions from acting."
    ],
    "It tests assumptions against competing views.",
    "The passage says disagreement can make a decision more robust."
   ],
   [
    "What matters more than the number of objections?",
    [
     "Whether objections can be raised safely and addressed.",
     "Whether the meeting is short.",
     "Whether all participants agree."
    ],
    "Whether objections can be raised safely and addressed.",
    "The process quality is defined this way."
   ],
   [
    "What is the author's position on closure?",
    [
     "Discussion should conclude after scrutiny, not instead of it.",
     "Decisions should never be finalised.",
     "Closure matters more than evidence."
    ],
    "Discussion should conclude after scrutiny, not instead of it.",
    "The author balances scrutiny and action."
   ],
   [
    "What should a mature institution do?",
    [
     "Explain rejected alternatives and revise conclusions when needed.",
     "Discourage dissent to preserve speed.",
     "Avoid recording disagreements."
    ],
    "Explain rejected alternatives and revise conclusions when needed.",
    "The last sentence outlines these practices."
   ]
  ]
 },
 {
  "title": "Restoration and the politics of memory",
  "text": "Projects to restore historic buildings are often described as technical exercises: stabilise the structure, recover original materials and make the site safe for visitors. Yet restoration also decides which version of the past will be made visible. A building may have served different communities, changed function repeatedly or acquired meanings that conflict with its official description. Choosing one period as the authentic reference point can marginalise later histories. This does not mean that every layer must be preserved in equal measure, which may be physically impossible. It does mean that the criteria for selection should be explicit and open to discussion. Oral histories, archival evidence and the testimony of current residents can reveal uses that architectural records overlook. The most responsible restoration is therefore not necessarily the one that looks newest or most complete. It is the one that acknowledges uncertainty, explains its choices and allows visitors to understand that heritage is interpreted rather than simply recovered.",
  "qs": [
   [
    "Why is restoration not purely technical?",
    [
     "It selects which historical meanings become visible.",
     "It always changes the building's location.",
     "It removes the need for archival research."
    ],
    "It selects which historical meanings become visible.",
    "The passage frames restoration as interpretation."
   ],
   [
    "What risk is associated with choosing one period?",
    [
     "Later histories may be marginalised.",
     "All original materials will be lost.",
     "Visitors will reject the site."
    ],
    "Later histories may be marginalised.",
    "This is stated in the third sentence."
   ],
   [
    "What sources can broaden understanding?",
    [
     "Oral histories, archives and residents' testimony.",
     "Only architectural drawings.",
     "Visitor numbers alone."
    ],
    "Oral histories, archives and residents' testimony.",
    "The passage names these sources."
   ],
   [
    "What does the author reject?",
    [
     "The idea that heritage is simply recovered without interpretation.",
     "The value of physical safety.",
     "The use of original materials."
    ],
    "The idea that heritage is simply recovered without interpretation.",
    "The final sentence makes this distinction."
   ],
   [
    "What is the best restoration?",
    [
     "One that explains choices and acknowledges uncertainty.",
     "One that looks the newest.",
     "One that returns every building to a single year."
    ],
    "One that explains choices and acknowledges uncertainty.",
    "This is the passage's conclusion."
   ]
  ]
 },
 {
  "title": "The economics of resilience",
  "text": "Resilience is sometimes treated as a reserve of spare capacity that can be activated during a crisis. This description is incomplete. A resilient system also needs the ability to detect strain, learn from near misses and adapt before disruption becomes severe. Spare capacity matters, but it can be expensive and may be removed when budgets are judged solely by short-term utilisation. Conversely, investment in redundancy without clear procedures can create complexity rather than resilience. The relevant question is not simply how much spare capacity exists, but whether the system can redirect resources, share information and make decisions under uncertainty. These capabilities are difficult to capture in a single performance indicator. They require exercises, transparent reporting and a willingness to treat small failures as useful evidence. Resilience is therefore not a fixed asset that an organisation owns. It is a capability developed through repeated practice and institutional learning.",
  "qs": [
   [
    "Why is spare capacity alone insufficient?",
    [
     "Resilience also requires detection, learning and adaptation.",
     "It is always too expensive.",
     "It prevents information sharing."
    ],
    "Resilience also requires detection, learning and adaptation.",
    "The passage calls the description incomplete."
   ],
   [
    "What can happen if redundancy lacks procedures?",
    [
     "It can create complexity rather than resilience.",
     "It guarantees rapid recovery.",
     "It removes uncertainty."
    ],
    "It can create complexity rather than resilience.",
    "This contrast is explicit."
   ],
   [
    "What question should organisations ask?",
    [
     "Can the system redirect resources and decide under uncertainty?",
     "How can every reserve be eliminated?",
     "Can one indicator measure everything?"
    ],
    "Can the system redirect resources and decide under uncertainty?",
    "The passage reframes the relevant question."
   ],
   [
    "What helps build resilience?",
    [
     "Exercises, transparent reporting and learning from small failures.",
     "Avoiding reports about near misses.",
     "Maximising short-term utilisation only."
    ],
    "Exercises, transparent reporting and learning from small failures.",
    "These practices are listed."
   ],
   [
    "How is resilience characterised?",
    [
     "A capability developed through practice.",
     "A fixed asset.",
     "A financial reserve only."
    ],
    "A capability developed through practice.",
    "The final sentence gives this definition."
   ]
  ]
 },
 {
  "title": "Translation as an ethical choice",
  "text": "Translation is often judged by fidelity, but fidelity is not a single measurable property. A translator may preserve a sentence's literal structure while losing its humour, social register or implied criticism. Alternatively, a more idiomatic rendering may alter the rhythm or ambiguity of the original. The appropriate choice depends on purpose, audience and the consequences of interpretation. In legal or technical contexts, consistency and traceability may take precedence; in literary work, ambiguity can be part of the meaning rather than a defect to be removed. Ethical translation therefore requires more than linguistic skill. It requires the translator to recognise whose voice is being represented, which assumptions are being carried across and where an explanatory note is preferable to a silent adjustment. The aim is not to make every text sound as though it were written in the target language. It is to make the translator's decisions proportionate, transparent and defensible.",
  "qs": [
   [
    "Why is fidelity difficult to measure?",
    [
     "Literal structure can preserve words but lose tone or implication.",
     "All languages have identical grammar.",
     "Readers always prefer literal translations."
    ],
    "Literal structure can preserve words but lose tone or implication.",
    "The opening paragraph explains the problem."
   ],
   [
    "When might consistency take precedence?",
    [
     "In legal or technical contexts.",
     "In every poem.",
     "Only in informal conversation."
    ],
    "In legal or technical contexts.",
    "The passage gives legal and technical contexts."
   ],
   [
    "What may ambiguity represent in literature?",
    [
     "Part of the meaning.",
     "A translation error by definition.",
     "A lack of vocabulary."
    ],
    "Part of the meaning.",
    "The passage explicitly says so."
   ],
   [
    "What does ethical translation require?",
    [
     "Awareness of voice, assumptions and transparent decisions.",
     "Replacing all unfamiliar references.",
     "Avoiding explanatory notes."
    ],
    "Awareness of voice, assumptions and transparent decisions.",
    "These responsibilities are listed."
   ],
   [
    "What is the overall aim?",
    [
     "Defensible and proportionate translation choices.",
     "Making every text sound identical.",
     "Removing all ambiguity."
    ],
    "Defensible and proportionate translation choices.",
    "The final sentence summarises the aim."
   ]
  ]
 }],listening=[
 {
  "title": "A review under pressure",
  "lines": [
   [
    "Chair",
    "We need a recommendation by Friday, but the evidence is mixed."
   ],
   [
    "Analyst",
    "The headline figure is positive, although the sample excludes smaller providers."
   ],
   [
    "Chair",
    "Would that exclusion materially change the conclusion?"
   ],
   [
    "Analyst",
    "It could. Smaller providers report higher transition costs, which the aggregate masks."
   ],
   [
    "Chair",
    "Can we quantify the uncertainty before the meeting?"
   ],
   [
    "Analyst",
    "I can provide a sensitivity analysis and separate the two groups."
   ],
   [
    "Chair",
    "Then avoid presenting the overall average as definitive."
   ],
   [
    "Analyst",
    "Agreed. I will state the limitations alongside the recommendation."
   ]
  ],
  "qs": [
   [
    "What is the main limitation in the headline figure?",
    [
     "Smaller providers are excluded.",
     "The sample is too large.",
     "The figures are outdated."
    ],
    "Smaller providers are excluded.",
    "The analyst explicitly identifies the sample exclusion."
   ],
   [
    "What do smaller providers report?",
    [
     "Higher transition costs.",
     "Lower demand.",
     "No implementation problems."
    ],
    "Higher transition costs.",
    "The analyst says this directly."
   ],
   [
    "What additional analysis is proposed?",
    [
     "A sensitivity analysis by group.",
     "A new national survey.",
     "A financial audit."
    ],
    "A sensitivity analysis by group.",
    "The analyst offers to separate the groups."
   ],
   [
    "What should the chair avoid?",
    [
     "Presenting the average as definitive.",
     "Mentioning limitations.",
     "Giving a recommendation."
    ],
    "Presenting the average as definitive.",
    "The chair warns against overclaiming."
   ],
   [
    "What is agreed?",
    [
     "Limitations will accompany the recommendation.",
     "The report will be cancelled.",
     "The sample will be ignored."
    ],
    "Limitations will accompany the recommendation.",
    "The final response confirms this."
   ]
  ]
 },
 {
  "title": "Negotiating a difficult compromise",
  "lines": [
   [
    "Mediator",
    "Both sides agree on the objective but disagree on the timetable."
   ],
   [
    "Director",
    "A phased approach is acceptable if the first milestone is binding."
   ],
   [
    "Representative",
    "We can accept that, provided the review point is independent."
   ],
   [
    "Director",
    "That is reasonable, although the review must use published criteria."
   ],
   [
    "Mediator",
    "Could we record a right to pause if the safeguards fail?"
   ],
   [
    "Representative",
    "Yes, but the pause should trigger a corrective plan, not automatic termination."
   ],
   [
    "Director",
    "I can agree to a corrective plan with a fixed deadline."
   ],
   [
    "Mediator",
    "Then we have the basis of a compromise, subject to written approval."
   ]
  ],
  "qs": [
   [
    "What is the central disagreement?",
    [
     "The timetable.",
     "The overall objective.",
     "The need for a written record."
    ],
    "The timetable.",
    "The mediator states this at the start."
   ],
   [
    "What condition does the representative require?",
    [
     "An independent review point.",
     "Immediate termination.",
     "A shorter contract."
    ],
    "An independent review point.",
    "The representative explicitly asks for independence."
   ],
   [
    "What should trigger a pause?",
    [
     "Failure of safeguards.",
     "A missed meeting.",
     "A change in leadership."
    ],
    "Failure of safeguards.",
    "The mediator proposes this condition."
   ],
   [
    "What should happen after a pause?",
    [
     "A corrective plan.",
     "Automatic termination.",
     "A public vote."
    ],
    "A corrective plan.",
    "The representative rejects automatic termination."
   ],
   [
    "What remains necessary?",
    [
     "Written approval.",
     "A new objective.",
     "A permanent suspension."
    ],
    "Written approval.",
    "The mediator says approval is still required."
   ]
  ]
 },
 {
  "title": "Interpreting a research result",
  "lines": [
   [
    "Editor",
    "The abstract says the intervention caused a substantial improvement."
   ],
   [
    "Researcher",
    "That wording is too strong. The study found an association."
   ],
   [
    "Editor",
    "But the difference is statistically significant."
   ],
   [
    "Researcher",
    "Significance does not establish causation, especially with this design."
   ],
   [
    "Editor",
    "What wording would you recommend?"
   ],
   [
    "Researcher",
    "Say the intervention was associated with improved outcomes in this sample."
   ],
   [
    "Editor",
    "Should we mention the follow-up period?"
   ],
   [
    "Researcher",
    "Certainly. The effect beyond six months remains unknown."
   ]
  ],
  "qs": [
   [
    "What wording does the researcher challenge?",
    [
     "That the intervention caused improvement.",
     "That the sample was studied.",
     "That outcomes changed."
    ],
    "That the intervention caused improvement.",
    "The researcher says the study found association."
   ],
   [
    "Why is statistical significance insufficient?",
    [
     "It does not establish causation.",
     "It proves the result is false.",
     "It removes the need for a sample."
    ],
    "It does not establish causation.",
    "This is stated directly."
   ],
   [
    "What wording is recommended?",
    [
     "The intervention was associated with improved outcomes.",
     "The intervention guaranteed improvement.",
     "The intervention had no effect."
    ],
    "The intervention was associated with improved outcomes.",
    "The researcher proposes this precise wording."
   ],
   [
    "What limitation should be mentioned?",
    [
     "The effect beyond six months is unknown.",
     "The sample was not measured.",
     "The intervention was never used."
    ],
    "The effect beyond six months is unknown.",
    "The final line identifies the follow-up limitation."
   ],
   [
    "What is the editor's role in this exchange?",
    [
     "To refine the wording of a research claim.",
     "To design the intervention.",
     "To collect new data."
    ],
    "To refine the wording of a research claim.",
    "The editor discusses the abstract language."
   ]
  ]
 },
 {
  "title": "A cultural programme and its audience",
  "lines": [
   [
    "Curator",
    "Attendance rose, but repeat visits have barely changed."
   ],
   [
    "Researcher",
    "That suggests reach has improved more than sustained engagement."
   ],
   [
    "Curator",
    "Could the new evening schedule explain the increase?"
   ],
   [
    "Researcher",
    "Possibly, although we have not isolated the effect of timing."
   ],
   [
    "Curator",
    "What would help us understand who is returning?"
   ],
   [
    "Researcher",
    "A cohort analysis, combined with short interviews, would be more informative."
   ],
   [
    "Curator",
    "We should avoid assuming that attendance equals participation."
   ],
   [
    "Researcher",
    "Exactly. The quality of engagement needs a separate measure."
   ]
  ],
  "qs": [
   [
    "What improved?",
    [
     "Attendance.",
     "Repeat visits.",
     "Long-term engagement."
    ],
    "Attendance.",
    "The curator reports higher attendance."
   ],
   [
    "What has barely changed?",
    [
     "Repeat visits.",
     "Opening hours.",
     "Ticket prices."
    ],
    "Repeat visits.",
    "This is the first speaker's contrast."
   ],
   [
    "What analysis is suggested?",
    [
     "Cohort analysis and interviews.",
     "A social media campaign.",
     "A larger building."
    ],
    "Cohort analysis and interviews.",
    "The researcher recommends both."
   ],
   [
    "What assumption should be avoided?",
    [
     "That attendance equals participation.",
     "That timing can matter.",
     "That visitors can return."
    ],
    "That attendance equals participation.",
    "The curator warns against equating the two."
   ],
   [
    "What needs a separate measure?",
    [
     "Quality of engagement.",
     "Total attendance.",
     "The number of events."
    ],
    "Quality of engagement.",
    "The final line says so."
   ]
  ]
 },
 {
  "title": "Responding to an unexpected outage",
  "lines": [
   [
    "Operations lead",
    "The service is back, but we need to understand why the failover was delayed."
   ],
   [
    "Engineer",
    "The secondary system was available; the alert did not reach the on-call team."
   ],
   [
    "Operations lead",
    "Was the notification channel misconfigured?"
   ],
   [
    "Engineer",
    "Partly. The escalation list was also out of date."
   ],
   [
    "Operations lead",
    "Can we restore the service and close the incident?"
   ],
   [
    "Engineer",
    "Restoration is complete, but the incident should remain open until the alert path is tested."
   ],
   [
    "Operations lead",
    "Agreed. Add a simulation and assign an owner for the contact list."
   ],
   [
    "Engineer",
    "I will document both actions and report back tomorrow."
   ]
  ],
  "qs": [
   [
    "What caused the delayed failover?",
    [
     "The alert did not reach the on-call team.",
     "The secondary system was unavailable.",
     "The main server was destroyed."
    ],
    "The alert did not reach the on-call team.",
    "The engineer identifies the notification failure."
   ],
   [
    "What additional problem was found?",
    [
     "The escalation list was outdated.",
     "The service contract had expired.",
     "The backup data was missing."
    ],
    "The escalation list was outdated.",
    "This is stated in the fourth line."
   ],
   [
    "Why should the incident remain open?",
    [
     "The alert path still needs testing.",
     "The service is still offline.",
     "The team has no owner."
    ],
    "The alert path still needs testing.",
    "Restoration is complete but verification is not."
   ],
   [
    "What follow-up is agreed?",
    [
     "A simulation and an assigned list owner.",
     "A full system replacement.",
     "A public announcement."
    ],
    "A simulation and an assigned list owner.",
    "The operations lead names both actions."
   ],
   [
    "When will the engineer report back?",
    [
     "Tomorrow.",
     "Next week.",
     "At the next annual review."
    ],
    "Tomorrow.",
    "The final line specifies tomorrow."
   ]
  ]
 },
 {
  "title": "Assessing a proposed partnership",
  "lines": [
   [
    "Executive",
    "The partnership offers reach, but the governance terms are vague."
   ],
   [
    "Counsel",
    "The draft gives the partner broad rights to reuse the material."
   ],
   [
    "Executive",
    "Could we limit reuse to the agreed purpose?"
   ],
   [
    "Counsel",
    "Yes, and require written consent for any onward transfer."
   ],
   [
    "Executive",
    "What about the data collected during the project?"
   ],
   [
    "Counsel",
    "Ownership is not enough; we need rules for access, retention and deletion."
   ],
   [
    "Executive",
    "Please put those safeguards into the revised schedule."
   ],
   [
    "Counsel",
    "I will, and I will flag any clause that remains ambiguous."
   ]
  ],
  "qs": [
   [
    "What is the executive concerned about?",
    [
     "Vague governance terms.",
     "The partnership's geographic reach.",
     "The length of the meeting."
    ],
    "Vague governance terms.",
    "The executive identifies governance as the concern."
   ],
   [
    "What right does the draft grant?",
    [
     "Broad reuse of material.",
     "Automatic ownership of all data.",
     "Unlimited access to staff."
    ],
    "Broad reuse of material.",
    "Counsel explains the broad reuse rights."
   ],
   [
    "What restriction is proposed?",
    [
     "Reuse only for the agreed purpose.",
     "No use of any material.",
     "Transfer without consent."
    ],
    "Reuse only for the agreed purpose.",
    "The executive proposes this limit."
   ],
   [
    "What data safeguards are needed?",
    [
     "Access, retention and deletion rules.",
     "Only a new storage location.",
     "A public list of users."
    ],
    "Access, retention and deletion rules.",
    "Counsel lists these three areas."
   ],
   [
    "What will counsel do?",
    [
     "Revise the schedule and flag ambiguity.",
     "Approve the draft immediately.",
     "Cancel the partnership."
    ],
    "Revise the schedule and flag ambiguity.",
    "The final line describes the action."
   ]
  ]
 }],speaking=[
 {
  "title": "Challenge an overconfident claim",
  "turns": [
   [
    "A colleague says the pilot proves the policy will work everywhere.",
    "Коллега утверждает, что пилот доказывает эффективность политики повсюду.",
    [
     "The findings are encouraging, but their transferability has yet to be established.",
     "That is definitely true everywhere.",
     "There is no need for further evidence."
    ],
    0,
    "The response recognises the finding while limiting its scope."
   ],
   [
    "They ask why you are being cautious.",
    "Они спрашивают, почему ты проявляешь осторожность.",
    [
     "The sample was limited, and the context may differ elsewhere.",
     "Because I dislike the policy.",
     "The numbers are always wrong."
    ],
    0,
    "Give a reason grounded in evidence."
   ],
   [
    "They suggest publishing the conclusion immediately.",
    "Они предлагают немедленно опубликовать вывод.",
    [
     "I would distinguish the observed result from the broader claim.",
     "Let's publish the strongest possible claim.",
     "We should omit the limitations."
    ],
    0,
    "Separate observation from generalisation."
   ],
   [
    "They ask what further work is needed.",
    "Они спрашивают, какая дополнительная работа нужна.",
    [
     "A comparison across settings would help test whether the effect holds.",
     "Nothing else is necessary.",
     "We should repeat the same headline."
    ],
    0,
    "Suggest a test of transferability."
   ],
   [
    "They agree to revise the wording.",
    "Они согласны изменить формулировку.",
    [
     "Excellent. We can state what the evidence supports and identify what remains uncertain.",
     "Fine, but the caveats can be hidden.",
     "Then the result is useless."
    ],
    0,
    "Close constructively and precisely."
   ]
  ]
 },
 {
  "title": "Negotiate a principled compromise",
  "turns": [
   [
    "The other party rejects your proposed deadline.",
    "Другая сторона отвергает предложенный срок.",
    [
     "Could you indicate which part is unworkable? We may be able to phase it.",
     "You are being unreasonable.",
     "Then there is no agreement."
    ],
    0,
    "Ask for the specific obstacle and offer a phased option."
   ],
   [
    "They say resources are the main constraint.",
    "Они говорят, что главное ограничение — ресурсы.",
    [
     "In that case, we could prioritise the essential safeguards first.",
     "Resources are irrelevant.",
     "We should remove every safeguard."
    ],
    0,
    "Prioritise without abandoning core protections."
   ],
   [
    "They want the review to be internal.",
    "Они хотят, чтобы проверка была внутренней.",
    [
     "I would be more comfortable with an independent review to preserve confidence.",
     "Internal review is always corrupt.",
     "Let's avoid reviewing it."
    ],
    0,
    "Explain the value of independence without accusation."
   ],
   [
    "They ask whether you can be flexible.",
    "Они спрашивают, можешь ли ты проявить гибкость.",
    [
     "Yes, on timing; the independence of the review is a core requirement.",
     "No aspect can ever change.",
     "Everything is negotiable."
    ],
    0,
    "Distinguish flexible terms from a firm principle."
   ],
   [
    "They accept an independent review.",
    "Они принимают независимую проверку.",
    [
     "Then we have a workable basis, subject to agreeing the criteria.",
     "That settles every detail.",
     "We can skip the written terms."
    ],
    0,
    "Acknowledge progress and identify remaining conditions."
   ]
  ]
 },
 {
  "title": "Explain a nuanced interpretation",
  "turns": [
   [
    "A listener interprets a statement literally.",
    "Слушатель понимает высказывание буквально.",
    [
     "The wording is deliberately qualified; it signals probability rather than certainty.",
     "It means exactly the opposite.",
     "The wording has no meaning."
    ],
    0,
    "Clarify the pragmatic force."
   ],
   [
    "They ask why the qualification matters.",
    "Они спрашивают, почему оговорка важна.",
    [
     "It prevents the claim from extending beyond what the evidence can support.",
     "It makes the sentence longer.",
     "It avoids giving any answer."
    ],
    0,
    "Explain the role of qualification."
   ],
   [
    "They ask for a simpler paraphrase.",
    "Они просят более простое перефразирование.",
    [
     "The evidence points in that direction, but it is not conclusive.",
     "The evidence proves everything.",
     "Nobody knows anything."
    ],
    0,
    "Paraphrase without losing nuance."
   ],
   [
    "They ask whether uncertainty weakens the argument.",
    "Они спрашивают, ослабляет ли неопределённость аргумент.",
    [
     "Not necessarily. Acknowledging uncertainty can make the reasoning more credible.",
     "Yes, every argument must sound certain.",
     "Uncertainty should be removed."
    ],
    0,
    "Show why calibrated confidence is a strength."
   ],
   [
    "They understand the distinction.",
    "Они понимают различие.",
    [
     "Exactly. Precision is not the same as indecision.",
     "So we should avoid details.",
     "There is no distinction."
    ],
    0,
    "Reinforce the distinction concisely."
   ]
  ]
 },
 {
  "title": "Respond to an ethical dilemma",
  "turns": [
   [
    "A manager asks you to omit an inconvenient limitation.",
    "Руководитель просит опустить неудобное ограничение.",
    [
     "I cannot support omitting a material limitation; we can explain it proportionately.",
     "Of course, no one will notice.",
     "Let's delete the entire report."
    ],
    0,
    "Maintain integrity and offer a constructive alternative."
   ],
   [
    "They say the limitation may alarm readers.",
    "Они говорят, что ограничение может встревожить читателей.",
    [
     "We can clarify its practical significance rather than conceal it.",
     "Then readers should not see the report.",
     "We can exaggerate the benefits."
    ],
    0,
    "Address concern through explanation."
   ],
   [
    "They ask whether you will delay publication.",
    "Они спрашивают, задержишь ли ты публикацию.",
    [
     "I would delay only if the omission makes the account materially misleading.",
     "I will delay it indefinitely.",
     "Timing is irrelevant."
    ],
    0,
    "State a proportionate threshold."
   ],
   [
    "They suggest adding a short note.",
    "Они предлагают добавить краткое примечание.",
    [
     "That would work if the note is prominent enough to inform the reader.",
     "Put it in an unreadable footnote.",
     "A note cannot help."
    ],
    0,
    "Check that disclosure is meaningful."
   ],
   [
    "They accept the note.",
    "Они принимают примечание.",
    [
     "Thank you. That preserves both clarity and the integrity of the report.",
     "Good, now the limitation no longer exists.",
     "We should celebrate the omission."
    ],
    0,
    "Close with the shared principle."
   ]
  ]
 },
 {
  "title": "Lead a high-level discussion",
  "turns": [
   [
    "The discussion is drifting away from the decision.",
    "Обсуждение уходит от принятия решения.",
    [
     "May I bring us back to the decision we need to make today?",
     "This discussion is pointless.",
     "Let's stop talking."
    ],
    0,
    "Redirect politely and clearly."
   ],
   [
    "Two participants disagree about priorities.",
    "Два участника спорят о приоритетах.",
    [
     "It sounds as though we agree on the objective but differ on sequencing.",
     "One of you is wrong.",
     "There is no common ground."
    ],
    0,
    "Identify common ground and the actual difference."
   ],
   [
    "A participant raises a new risk.",
    "Участник указывает на новый риск.",
    [
     "That is material. Could we record it and assess whether it changes the recommendation?",
     "Let's ignore it.",
     "We must abandon the plan immediately."
    ],
    0,
    "Acknowledge and evaluate the risk."
   ],
   [
    "The group asks for a decision.",
    "Группа просит принять решение.",
    [
     "On balance, I recommend the phased option, with a review before expansion.",
     "I have no view.",
     "The first idea mentioned must win."
    ],
    0,
    "Give a qualified recommendation."
   ],
   [
    "The chair asks for next steps.",
    "Председатель спрашивает о следующих шагах.",
    [
     "Let's assign owners, deadlines and a clear review point.",
     "Everyone can do something later.",
     "We can leave it undocumented."
    ],
    0,
    "Turn discussion into accountable action."
   ]
  ]
 },
 {
  "title": "Mediate a disagreement",
  "turns": [
   [
    "Two colleagues accuse each other of delaying the project.",
    "Два коллеги обвиняют друг друга в задержке проекта.",
    [
     "Let's separate the timeline from the question of responsibility and establish the facts first.",
     "You are both at fault.",
     "One of you should leave."
    ],
    0,
    "De-escalate and focus on verifiable facts."
   ],
   [
    "One says the requirements changed.",
    "Один говорит, что требования изменились.",
    [
     "We should identify which requirements changed and when they were communicated.",
     "That cannot be true.",
     "The requirements do not matter."
    ],
    0,
    "Clarify the sequence."
   ],
   [
    "The other says the change was foreseeable.",
    "Другой говорит, что изменение можно было предвидеть.",
    [
     "That may be so; what evidence or warning was available at the time?",
     "You should have known everything.",
     "Let's choose a side."
    ],
    0,
    "Test the claim fairly."
   ],
   [
    "Both agree to review the records.",
    "Оба соглашаются изучить записи.",
    [
     "Good. We can then agree on corrective actions without prejudging intent.",
     "The argument is over forever.",
     "No action will be needed."
    ],
    0,
    "Move toward evidence-based resolution."
   ],
   [
    "They ask who will coordinate.",
    "Они спрашивают, кто будет координировать процесс.",
    [
     "I can coordinate the review, provided each of you verifies your own records.",
     "Neither of you should contribute.",
     "I will decide without the records."
    ],
    0,
    "Offer a neutral process with shared responsibility."
   ]
  ]
 }],writing=[
 {
  "title": "Policy brief with competing priorities",
  "min": 250,
  "max": 350,
  "prompt": "Write a 250–350-word policy brief assessing a proposal to centralise a public service. Weigh efficiency against access, identify distributional effects and recommend safeguards.",
  "criteria": [
   "A clear recommendation supported by balanced reasoning",
   "Explicit treatment of trade-offs and affected groups",
   "Precise formal register, cohesive structure and nuanced qualification",
   "250–350 words with a concise executive summary"
  ],
  "phrases": [
   "The principal trade-off concerns…",
   "This benefit should be weighed against…",
   "A less obvious consequence is…",
   "Subject to the safeguards outlined above…",
   "On balance, the proposal is defensible provided that…"
  ],
  "sample": "Executive summary: Centralising the service may reduce duplication, but it should proceed only if access is protected. A single platform could standardise procedures, improve oversight and make performance easier to compare. However, efficiency at the institutional level does not necessarily translate into convenience for every user. Residents with limited connectivity or complex cases may face additional barriers. The proposal should therefore retain assisted access, publish service standards and monitor outcomes by region and user group. A phased implementation would allow the authority to test demand and correct problems before extending the model. The evaluation should include waiting times, error rates and the cost of resolving exceptions, rather than relying solely on average processing speed. On balance, centralisation is defensible as an administrative reform, provided that access and accountability are treated as core requirements rather than optional additions.  Before any transfer, the authority should map the needs of people who rely on face-to-face support, assisted digital access or specialist advice. These groups should be involved in testing the service, not merely consulted after decisions have been made. A published exception process would allow unusual cases to be resolved without undermining consistent standards. The authority should also identify who is accountable when a case moves between teams. If the pilot shows that some regions experience longer waits or higher failure rates, implementation should pause there while the causes are investigated. Such safeguards may appear to slow the reform, but they reduce the risk of transferring administrative savings into hidden social costs. The relevant test is not whether the new structure is simpler on paper, but whether it delivers a more reliable service in practice."
 },
 {
  "title": "Critical review of an argument",
  "min": 250,
  "max": 350,
  "prompt": "Write a 250–350-word critical review of an argument that technological innovation inevitably improves public welfare. Identify assumptions, evaluate evidence and present a qualified conclusion.",
  "criteria": [
   "Accurate reconstruction of the argument before criticism",
   "Identification of hidden assumptions and evidence gaps",
   "Fair counterargument and a reasoned qualified conclusion",
   "250–350 words with controlled academic style"
  ],
  "phrases": [
   "The argument rests on the assumption that…",
   "This inference is not warranted unless…",
   "A more plausible interpretation would be…",
   "The counterargument deserves consideration…",
   "The claim is persuasive only to the extent that…"
  ],
  "sample": "The claim that technological innovation inevitably improves public welfare is attractive, but its certainty is difficult to defend. Innovation can expand access, reduce transaction costs and enable services that were previously impractical. Yet these benefits depend on institutional design and the distribution of resources. A new platform may lower costs for most users while excluding those who require assistance. Similarly, productivity gains do not guarantee that the resulting benefits will be shared. The argument also risks confusing the availability of a technology with its effective use. Evidence of adoption is not, by itself, evidence of improved welfare. A stronger claim would specify the conditions under which innovation produces public benefit, including accessibility, accountability and opportunities for redress. Technological change can be an important instrument of progress, but its outcomes are neither automatic nor evenly distributed.  A serious assessment would examine who owns the infrastructure, who can challenge automated decisions and who bears the cost when systems fail. It would also distinguish between short-term convenience and long-term dependence on a small number of providers. These questions do not imply that innovation should be resisted; rather, they identify the institutional conditions required for its benefits to endure. Public welfare is affected by access, reliability and the ability to seek redress, not simply by the novelty of a product. The original argument would be more persuasive if it treated these factors as part of innovation itself. Its central weakness is therefore not optimism, but the assumption that desirable outcomes follow inevitably from technical change."
 },
 {
  "title": "Formal submission on institutional accountability",
  "min": 250,
  "max": 350,
  "prompt": "Prepare a 250–350-word formal submission recommending how an institution should disclose errors while protecting legitimate confidentiality. Address public trust, proportionality and corrective action.",
  "criteria": [
   "A coherent and practical disclosure framework",
   "Balanced treatment of transparency and confidentiality",
   "Clear responsibilities, thresholds and remedies",
   "250–350 words in a formal and precise register"
  ],
  "phrases": [
   "Disclosure should be proportionate to…",
   "A distinction must be drawn between…",
   "The public interest would be served by…",
   "Confidentiality should not be used to…",
   "The institution should commit to…"
  ],
  "sample": "An institution should adopt a disclosure framework that distinguishes between routine operational errors, material failures and matters involving protected personal information. Public trust is not served by concealing significant failures; nor is it served by releasing details that create avoidable harm. The institution should publish the nature and consequences of a material error, explain its immediate response and identify the steps taken to prevent recurrence. Personal data and information that would compromise an active investigation should be withheld, with the reason for withholding recorded and reviewed. Disclosure thresholds should be published in advance and applied consistently. An independent oversight function should be able to examine decisions not to disclose. Finally, the institution should report whether corrective actions were completed and whether they achieved their intended effect. Transparency should therefore be treated as an ongoing obligation, not a one-off statement issued when criticism becomes unavoidable.  To make this framework credible, the institution should maintain a register of material incidents and publish periodic summaries that reveal patterns without exposing individuals. Each disclosure should state what is known, what remains uncertain and when further information will be provided. Where confidentiality is necessary, the restriction should be proportionate, time-limited where possible and subject to review. Staff should receive clear guidance so that disclosure does not depend on the personal confidence of an individual manager. The institution should also provide a route for affected people to correct inaccurate records and obtain an explanation of remedial action. These measures would connect transparency with practical accountability. They would also demonstrate that protecting legitimate confidentiality is compatible with acknowledging institutional responsibility."
 },
 {
  "title": "Comparative essay on cultural interpretation",
  "min": 250,
  "max": 350,
  "prompt": "Write a 250–350-word comparative essay on whether cultural works should be interpreted primarily through their historical context or through contemporary audiences. Develop a nuanced position.",
  "criteria": [
   "Balanced comparison of both interpretive approaches",
   "Relevant examples or clearly explained hypothetical cases",
   "Recognition of ambiguity and changing reception",
   "250–350 words with coherent transitions"
  ],
  "phrases": [
   "A context-led reading foregrounds…",
   "By contrast, a contemporary interpretation…",
   "Neither approach is sufficient in isolation…",
   "The tension becomes particularly clear when…",
   "A more defensible position would…"
  ],
  "sample": "A cultural work cannot be understood fully without considering the circumstances in which it was produced. Historical context can explain references, conventions and assumptions that would otherwise remain obscure. It may also reveal whose perspectives were excluded. Nevertheless, a work does not remain fixed in meaning once it enters public life. Contemporary audiences bring questions that earlier readers may not have considered, and new interpretations can expose implications that were previously overlooked. The difficulty arises when either approach claims exclusive authority. A purely historical reading may treat present-day concerns as irrelevant, while an exclusively contemporary reading risks attributing meanings that the original context cannot sustain. A more defensible approach moves between the two. Historical evidence constrains interpretation, but current reception remains part of the work's continuing cultural significance. Interpretation is therefore a dialogue between the conditions of production and the changing circumstances of readers.  The balance will differ according to the work. A historical novel, for example, may depend on assumptions that contemporary readers need help recognising, while a performance can acquire meanings through the circumstances in which it is staged. Curators, teachers and critics should therefore make their interpretive choices visible and distinguish evidence from speculation. This approach does not require every interpretation to be equally convincing. Historical records, language and form still place limits on what can reasonably be claimed. At the same time, contemporary responses can reveal why a work continues to matter and whose experience has been overlooked. A productive interpretation is thus neither a reconstruction sealed off from the present nor a projection of present concerns onto the past. It is an accountable exchange between them."
 },
 {
  "title": "Executive recommendation under uncertainty",
  "min": 250,
  "max": 350,
  "prompt": "Write a 250–350-word executive recommendation on whether to expand a pilot programme when early results are positive but the evidence base is limited. Include decision criteria and a review mechanism.",
  "criteria": [
   "A direct recommendation with explicit uncertainty",
   "Measurable criteria and a credible review mechanism",
   "Consideration of costs, risks and alternative options",
   "250–350 words in concise executive style"
  ],
  "phrases": [
   "The available evidence supports a cautious…",
   "Expansion should be conditional on…",
   "The principal uncertainty remains…",
   "A decision gate should be triggered if…",
   "This approach preserves the option to…"
  ],
  "sample": "The pilot should be extended on a limited basis rather than expanded immediately across the entire service. Early results are positive, but the evidence base is too narrow to establish whether the effect will persist in different settings. A second phase would test transferability while limiting financial and operational exposure. Expansion should be conditional on three criteria: sustained improvement in outcomes, no material deterioration in access for vulnerable users and a cost per case within the agreed range. The evaluation should compare participating sites with a suitable baseline and report results by user group. A review should take place after six months, with authority to pause expansion if safeguards are not met. This approach recognises the promise of the pilot without treating preliminary evidence as conclusive. It also preserves the option to revise the design before larger commitments are made.  The second phase should also include a predefined stopping rule. If costs exceed the agreed ceiling, if access deteriorates for a particular group or if the improvement cannot be reproduced, the programme should be redesigned before further investment. Independent reviewers should be able to inspect the method and explain any gaps in the evidence. In addition, the authority should publish both favourable and unfavourable findings so that the decision is not shaped by selective reporting. A successful pilot is a reason to investigate further, not proof that immediate large-scale adoption is justified. A controlled extension preserves the benefits of experimentation while ensuring that public resources are committed in proportion to the strength of the evidence."
 },
 {
  "title": "Reflective essay on professional judgement",
  "min": 250,
  "max": 350,
  "prompt": "Write a 250–350-word reflective essay explaining how professionals should balance expertise, procedural rules and personal judgement when facing an unusual case.",
  "criteria": [
   "A clear account of the competing sources of judgement",
   "A realistic example or carefully developed scenario",
   "Recognition of accountability and limits of discretion",
   "250–350 words with mature reflective style"
  ],
  "phrases": [
   "Rules provide a necessary baseline, yet…",
   "Professional discretion is justified where…",
   "The decision should remain defensible because…",
   "An unusual case does not automatically warrant…",
   "Ultimately, judgement must be exercised within…"
  ],
  "sample": "Professional judgement is most difficult when a case does not fit the assumptions behind an established procedure. Rules provide consistency and protect against arbitrary decisions, but applying them mechanically can produce outcomes that are disproportionate. Expertise helps a professional recognise relevant differences, although experience alone does not guarantee impartiality. Discretion should therefore be exercised within a transparent framework. The decision-maker ought to identify the purpose of the rule, explain why the case is unusual and record the alternatives considered. Where possible, a second review can test whether the proposed exception is fair and consistent with previous decisions. This does not mean that every difficult case requires a new rule. It means that departures from routine practice should be reasoned and accountable. Good judgement is neither blind obedience nor unrestricted personal choice; it is the disciplined application of principles to circumstances that cannot be anticipated in full.  A useful safeguard is to distinguish decisions that can be reversed easily from those with lasting consequences. The former may permit proportionate discretion by an experienced practitioner; the latter may require consultation, written reasons or independent approval. Professionals should also recognise when a case exceeds their competence and seek specialist advice rather than disguising uncertainty as confidence. Recording the reasoning makes it possible to learn from outcomes and identify inconsistent treatment. It protects the individual decision-maker as well as the people affected by the decision. Ultimately, sound judgement depends on intellectual humility: rules must be respected, but their purpose must remain visible. Expertise is most valuable when it is exercised transparently and remains open to challenge."
 }
];

let state=read(KEY,{progress:{},attempts:{}});state.progress=state.progress||{};state.attempts=state.attempts||{};
let mode='',active=0,questions=[],qi=0,score=0,finished=false,passed=false,summaryShown=false,current=null,recognition=null,writeActive=-1,writeDraft='',writeChecks=[];
const requiredKeys=[...grammar.map((_,i)=>'g'+i),...themes.map((_,i)=>'v'+i),...readings.map((_,i)=>'r'+i),...listening.map((_,i)=>'l'+i),...speaking.map((_,i)=>'s'+i),...writing.map((_,i)=>'w'+i)];const total=requiredKeys.length;
function unlocked(){const previous=window.FamilyEnglishC1?.progress?.();return !!previous&&previous.done===previous.total&&previous.examPassed===true}
function count(){return requiredKeys.filter(k=>state.progress[k]?.done).length}
function allVocab(){return themes.flatMap((t,ti)=>t[1].map((w,wi)=>({id:'v'+ti+'-'+wi,word:w[0],ru:w[1],example:w[2],exampleRu:w[3]||'',theme:t[0]})))}
if(window.FamilyEnglishWordRegistry)window.FamilyEnglishWordRegistry.registerLevel('c2',allVocab());
window.FamilyEnglishSRS?.importLegacy('c2',allVocab(),read(WORDS,{}));
function uniqueVocab(){return window.FamilyEnglishWordRegistry?.uniqueWords(allVocab())||allVocab();}
function vocabularyExamQuestions(count){const all=uniqueVocab();return shuffle(all).slice(0,count).map((word,index)=>{const wrong=shuffle([...new Set(all.filter(item=>item.word!==word.word).map(item=>item.ru))]).slice(0,2),options=shuffle([word.ru,...wrong]);return {id:'exam-v'+index,group:'Словарь',prompt:'Что означает слово “'+word.word+'”?',options,answer:word.ru,explain:word.word+' — '+word.ru+'. Пример: '+word.example+(word.exampleRu?' ('+word.exampleRu+')':'')};});}
function vocabQuestions(index){const all=allVocab(),items=themes[index][1];return shuffle(items).slice(0,5).map((w,n)=>{const wrong=shuffle([...new Set(all.filter(x=>x.ru!==w[1]).map(x=>x.ru))]).slice(0,2),opts=shuffle([w[1],...wrong]);return{id:'v'+index+'-'+n,prompt:'Что означает слово “'+w[0]+'”?',options:opts,answer:w[1],explain:w[0]+' — '+w[1]+'. Пример: '+w[2]};})}
function sourceQuestions(kind,index){if(kind==='grammar')return grammar[index].qs.map((q,n)=>({id:'g'+index+'-'+n,prompt:q[0],options:q[1],answer:q[2],explain:q[3]}));if(kind==='vocab')return vocabQuestions(index);if(kind==='reading')return readings[index].qs.map((q,n)=>({id:'r'+index+'-'+n,prompt:q[0],options:q[1],answer:q[2],explain:q[3],text:readings[index].text}));if(kind==='listening')return listening[index].qs.map((q,n)=>({id:'l'+index+'-'+n,prompt:q[0],options:q[1],answer:q[2],explain:q[3],lines:listening[index].lines}));if(kind==='speaking')return speaking[index].turns.map((q,n)=>({id:'s'+index+'-'+n,prompt:q[0],translation:q[1],options:q[2],answer:q[2][q[3]],explain:q[4]}));return[]}
function examBank(){const out=[];grammar.forEach((g,i)=>out.push({...sourceQuestions('grammar',i)[i%5],id:'exam-g'+i,group:'Грамматика'}));out.push(...vocabularyExamQuestions(10));readings.forEach((t,i)=>out.push({...sourceQuestions('reading',i)[i%5],id:'exam-r'+i,group:'Чтение'}));listening.forEach((t,i)=>out.push({...sourceQuestions('listening',i)[i%5],id:'exam-l'+i,group:'Аудирование'}));out.push({...sourceQuestions('grammar',0)[1],id:'exam-extra-fixed-1',group:'Грамматика'});out.push({...sourceQuestions('grammar',1)[2],id:'exam-extra-fixed-2',group:'Грамматика'});grammar.forEach((g,i)=>out.push({...sourceQuestions('grammar',i)[(i+2)%5],id:'exam-extra-'+i,group:'Грамматика'}));out.push({...sourceQuestions('grammar',2)[3],id:'exam-extra-fixed-3',group:'Грамматика'},{...sourceQuestions('grammar',3)[4],id:'exam-extra-fixed-4',group:'Грамматика'},{...sourceQuestions('grammar',4)[0],id:'exam-extra-fixed-5',group:'Грамматика'},{...sourceQuestions('grammar',5)[1],id:'exam-extra-fixed-6',group:'Грамматика'});return shuffle(out)}
function mistakes(){const v=read(MISTAKES,{items:[]});return Array.isArray(v.items)?v.items:[]}
function saveMistakes(items){write(MISTAKES,{items:items.slice(-200)});renderMistakes()}
function renderMistakes(){const n=mistakes().length,b=$('english-c2-review');if(b){b.textContent='Повторить ошибки ('+n+')';b.disabled=!n}const s=$('english-c2-review-status');if(s)s.textContent=n?'В очереди '+n+' заданий. Правильные ответы будут удаляться.':'Ошибок для повторения пока нет.'}
function remember(q){const a=mistakes().filter(x=>x.id!==q.id);a.push({...q,at:new Date().toISOString()});saveMistakes(a)}
function speak(text,rate=.88){if(!('speechSynthesis'in window))return;window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.lang='en-US';u.rate=rate;const vs=window.speechSynthesis.getVoices();u.voice=vs.find(v=>/^en-US/i.test(v.lang))||vs.find(v=>/^en/i.test(v.lang))||null;window.speechSynthesis.speak(u)}
function speakLines(lines){if(!('speechSynthesis'in window))return;window.speechSynthesis.cancel();let i=0;const next=()=>{if(i>=lines.length)return;const u=new SpeechSynthesisUtterance(lines[i][1]);u.lang='en-US';u.rate=.88;const vs=window.speechSynthesis.getVoices();u.voice=vs.find(v=>/^en/i.test(v.lang))||null;u.onend=()=>{i++;next()};window.speechSynthesis.speak(u)};next()}
function startQuiz(kind,index,review=false){if(kind==='exam'&&!unlocked()){render();return;}mode=review?'review':kind;active=index;questions=review?shuffle(mistakes()):kind==='exam'?examBank():sourceQuestions(kind,index);if(review&&!questions.length)return;qi=0;score=0;finished=false;passed=false;summaryShown=false;$('english-c2-stage').style.display='block';$('english-c2-stage').scrollIntoView({behavior:'smooth',block:'start'});$('english-c2-stage-title').textContent=review?'Повторение ошибок C2':kind==='exam'?'Итоговый экзамен C2':({grammar:'Грамматика',vocab:'Словарь',reading:'Чтение',listening:'Аудирование',speaking:'Говорение'}[kind]+' · '+(index+1));$('english-c2-stage-body').style.display='none';$('english-c2-stage-questions').style.display='block';renderQuestion()}
function renderQuestion(){if(qi>=questions.length){finishQuiz();return}recognition?.abort();recognition=null;current=questions[qi];finished=false;summaryShown=false;$('english-c2-stage-progress').textContent='Вопрос '+(qi+1)+' из '+questions.length+' · '+score+' верно';$('english-c2-stage-question').textContent=current.prompt;$('english-c2-stage-feedback').textContent='';const readBox=$('english-c2-stage-reading');readBox.style.display=current.text?'block':'none';readBox.textContent=current.text||'';const speakBtn=$('english-c2-stage-speak');speakBtn.style.display=mode==='speaking'?'inline-flex':'none';speakBtn.textContent='🔊 Прослушать реплику';speakBtn.onclick=()=>speak(current.prompt);const micBtn=$('english-c2-stage-mic');micBtn.style.display=mode==='speaking'?'inline-flex':'none';micBtn.disabled=false;$('english-c2-stage-options').replaceChildren();const audio=$('english-c2-stage-audio');audio.style.display=current.lines?'inline-flex':'none';if(current.lines)audio.onclick=()=>speakLines(current.lines);if(current.translation)$('english-c2-stage-translation').textContent=current.translation;else $('english-c2-stage-translation').textContent='';shuffle(current.options).forEach(opt=>{const b=document.createElement('button');b.type='button';b.className='secondary';b.textContent=opt;b.addEventListener('click',()=>answer(opt));$('english-c2-stage-options').append(b)});$('english-c2-stage-next').style.display='none';}
function answer(value){if(finished||!current)return;finished=true;const ok=value===current.answer;if(ok)score++;if(!ok)remember(current);else if(mode==='review')saveMistakes(mistakes().filter(x=>x.id!==current.id));$('english-c2-stage-options').querySelectorAll('button').forEach(b=>{b.disabled=true;if(b.textContent===current.answer)b.classList.add('success')});$('english-c2-stage-feedback').textContent=(ok?'Верно. ':'Правильный ответ: '+current.answer+'. ')+current.explain+(current.text?'\n\n'+current.text:'')+(current.lines?'\n\n'+current.lines.map(x=>x[0]+': '+x[1]).join('\n'):'');$('english-c2-stage-next').textContent=qi===questions.length-1?'Завершить':'Дальше';$('english-c2-stage-next').style.display='inline-flex';renderMistakes()}
function recordSpeaking(){const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){$('english-c2-stage-feedback').textContent='Распознавание речи недоступно в этом браузере. Можно произнести ответ самостоятельно.';return}try{recognition?.abort();recognition=new SR();recognition.lang='en-US';recognition.interimResults=false;recognition.maxAlternatives=1;$('english-c2-stage-mic').disabled=true;$('english-c2-stage-feedback').textContent='Слушаю… произнеси выбранный ответ.';recognition.onresult=e=>{$('english-c2-stage-feedback').textContent+=' Распознано: '+(e.results?.[0]?.[0]?.transcript||'');$('english-c2-stage-mic').disabled=false};recognition.onerror=e=>{$('english-c2-stage-feedback').textContent='Не удалось распознать речь ('+e.error+'). Можно попробовать ещё раз.';$('english-c2-stage-mic').disabled=false};recognition.onend=()=>{$('english-c2-stage-mic').disabled=false};recognition.start()}catch(e){$('english-c2-stage-mic').disabled=false;$('english-c2-stage-feedback').textContent='Микрофон недоступен. Можно произнести фразу без записи.'}}
function finishQuiz(){const pct=questions.length?Math.round(score/questions.length*100):0;passed=score>=Math.ceil(questions.length*.8);$('english-c2-stage-progress').textContent='Результат: '+score+' из '+questions.length+' ('+pct+'%)';$('english-c2-stage-question').textContent=mode==='review'?'Повторение завершено':mode==='exam'?'Экзамен C2': 'Занятие завершено';$('english-c2-stage-feedback').textContent=mode==='review'?'Верные ответы удалены из очереди, остальные можно повторить позже.':passed?'Зачёт! Блок отмечен как пройденный.':'Для зачёта нужно не менее 80%. Повтори тему и попробуй снова.';$('english-c2-stage-options').replaceChildren();$('english-c2-stage-next').textContent='К списку';$('english-c2-stage-next').style.display='inline-flex';finished=true;if(mode==='review'){}else if(mode==='exam'){const prior=read(EXAM,null),attempt={passed,score,total:questions.length,percent:pct,at:new Date().toISOString()},best=prior&&Number(prior.percent)>pct?prior:attempt,history=[...(Array.isArray(prior?.attempts)?prior.attempts:prior?.lastAttempt?[prior.lastAttempt]:[]),attempt].slice(-50);write(EXAM,{...best,passed:Boolean(best.passed||passed),lastAttempt:attempt,attempts:history,attemptCount:(Number(prior?.attemptCount)||history.length-1)+1});}else if(passed){const key=mode[0]+active;state.progress[key]={done:true,score,total:questions.length,at:new Date().toISOString()};persist()}else{const key=mode[0]+active;state.attempts[key]={score,total:questions.length,at:new Date().toISOString()};persist()}}
function persist(){write(KEY,state);window.dispatchEvent(new Event('family-english-progress'));render()}
function nextQuestion(){if(!finished)return;if(qi<questions.length-1){qi++;renderQuestion();return}if(!summaryShown){finishQuiz();summaryShown=true;return}if(mode==='review'||mode==='exam'||passed){$('english-c2-stage').style.display='none';render()}else startQuiz(mode,active)}
function renderList(id,items,kind){const box=$(id);if(!box)return;box.replaceChildren();items.forEach((item,i)=>{const key=kind[0]+i,done=!!state.progress[key]?.done,b=document.createElement('button');b.type='button';b.className=done?'success':'secondary';b.style.cssText='height:auto;min-height:44px;padding:9px;text-align:left;display:flex;justify-content:space-between;gap:8px;';const left=document.createElement('span'),right=document.createElement('small');left.textContent=(done?'✓ ':'')+(i+1)+'. '+item.title;right.textContent=done?'Пройдено':'Начать';b.append(left,right);b.addEventListener('click',()=>startQuiz(kind,i));box.append(b)})}
function renderSpeaking(){const box=$('english-c2-speaking-list');if(!box)return;box.replaceChildren();speaking.forEach((x,i)=>{const b=document.createElement('button');b.type='button';b.className=state.progress['s'+i]?.done?'success':'secondary';b.textContent=(state.progress['s'+i]?.done?'✓ ':'')+(i+1)+'. '+x.title+' · 5 реплик';b.addEventListener('click',()=>startQuiz('speaking',i));box.append(b)})}
function drafts(){return read(DRAFTS,{})}
function renderWriting(){const box=$('english-c2-writing-list');if(!box)return;box.replaceChildren();writing.forEach((x,i)=>{const b=document.createElement('button');b.type='button';b.className=state.progress['w'+i]?.done?'success':'secondary';b.textContent=(state.progress['w'+i]?.done?'✓ ':'')+(i+1)+'. '+x.title+' · '+x.min+'–'+x.max+' слов';b.addEventListener('click',()=>openWriting(i));box.append(b)})}
function openWriting(index){writeActive=index;const item=writing[index],all=drafts(),saved=all[index]||{text:'',checks:[]};writeDraft=saved.text||'';writeChecks=Array.isArray(saved.checks)?saved.checks:[];$('english-c2-writing-stage').style.display='block';$('english-c2-writing-title').textContent=item.title;$('english-c2-writing-prompt').textContent=item.prompt;$('english-c2-writing-range').textContent='Ориентир: '+item.min+'–'+item.max+' слов · Сейчас: '+wordCount(writeDraft);$('english-c2-writing-input').value=writeDraft;$('english-c2-writing-phrases').textContent='Полезные фразы: '+item.phrases.join(' · ');$('english-c2-writing-sample').style.display=wordCount(writeDraft)>=item.min?'block':'none';$('english-c2-writing-sample').textContent='Пример (откроется после собственного текста): '+item.sample;renderChecks();$('english-c2-writing-stage').scrollIntoView({behavior:'smooth',block:'start'})}
function wordCount(s){return(s.trim().match(/[\p{L}\p{N}'’-]+/gu)||[]).length}
function saveDraft(){if(writeActive<0)return;const all=drafts();all[writeActive]={text:writeDraft,checks:writeChecks};write(DRAFTS,all);const item=writing[writeActive];$('english-c2-writing-range').textContent='Ориентир: '+item.min+'–'+item.max+' слов · Сейчас: '+wordCount(writeDraft);$('english-c2-writing-sample').style.display=wordCount(writeDraft)>=item.min?'block':'none';$('english-c2-writing-sample').textContent='Пример: '+item.sample}
function renderChecks(){const box=$('english-c2-writing-checks');box.replaceChildren();writing[writeActive].criteria.forEach((label,i)=>{const row=document.createElement('label');row.style.cssText='display:flex;gap:8px;align-items:flex-start;font-size:12px;padding:5px 0;';const cb=document.createElement('input');cb.type='checkbox';cb.checked=writeChecks.includes(i);cb.addEventListener('change',()=>{writeChecks=cb.checked?[...writeChecks,i]:writeChecks.filter(x=>x!==i);saveDraft()});row.append(cb,document.createTextNode(label));box.append(row)})}
function completeWriting(){const item=writing[writeActive],words=wordCount(writeDraft);if(words<item.min||writeChecks.length!==item.criteria.length){$('english-c2-writing-status').textContent='Нужно написать минимум '+item.min+' слов и отметить все четыре пункта самопроверки.';return}state.progress['w'+writeActive]={done:true,words,at:new Date().toISOString()};persist();$('english-c2-writing-status').textContent='Черновик отмечен как выполненный. Это самопроверка, а не автоматическая оценка грамматики.'}
function closeWriting(){$('english-c2-writing-stage').style.display='none';writeActive=-1}
function reviewWords(){const all=allVocab(),data=read(WORDS,{}),due=window.FamilyEnglishSRS?.due(all)||all.filter(w=>!data[w.id]||Number(data[w.id].dueAt||0)<=Date.now());wordQueue=shuffle(due).slice(0,12);wordPos=0;renderWordCard()}
let wordQueue=[],wordPos=0;
function renderWordCard(){const box=$('english-c2-word-stage');if(!wordQueue.length||wordPos>=wordQueue.length){box.style.display='block';$('english-c2-word-card').textContent='Повторение завершено';$('english-c2-word-translation').textContent='На сегодня карточек больше нет.';$('english-c2-word-example').textContent='';return}const w=wordQueue[wordPos];box.style.display='block';$('english-c2-word-card').textContent=w.word;$('english-c2-word-translation').textContent='Вспомни значение, затем выбери «Знаю» или «Повторить».';$('english-c2-word-example').textContent='Тема: '+w.theme;$('english-c2-word-progress').textContent=(wordPos+1)+' из '+wordQueue.length}
function rateWord(know){const w=wordQueue[wordPos];if(!w)return;const data=read(WORDS,{}),old=data[w.id]||{step:0,attempts:0};const shared=window.FamilyEnglishSRS?.rate(w,know);if(shared){old.attempts=shared.attempts;old.step=shared.step;old.dueAt=shared.dueAt;}else{old.attempts++;old.step=know?Math.min(5,old.step+1):0;const days=know?[1,3,7,14,30][Math.max(0,old.step-1)]:0;old.dueAt=Date.now()+(know?days*86400000:10*60000);}data[w.id]=old;write(WORDS,data);$('english-c2-word-translation').textContent=w.ru;$('english-c2-word-example').textContent=w.example+(w.exampleRu?'\n'+w.exampleRu:'');wordPos++;setTimeout(renderWordCard,650)}
function render(){const ready=unlocked(),host=$('english-c2-content');if(!host)return;$('english-c2-lock').textContent=ready?'Экзамен C1 сдан. Можно начинать C2.':'C2 откроется после успешной сдачи экзамена C1.';host.style.display=ready?'block':'none';$('english-c2-progress').textContent='Пройдено: '+count()+' из '+total+' блоков';$('english-c2-percent').textContent=Math.round(count()/total*100)+'%';$('english-c2-bar').style.width=Math.round(count()/total*100)+'%';$('english-c2-exam-start').disabled=count()!==total;$('english-c2-exam-start').textContent=read(EXAM).passed?'Экзамен C2 сдан':count()===total?'Начать экзамен C2':'Пройди все 54 блока для допуска';$('english-c2-exam-result').textContent=read(EXAM).passed?'Экзамен C2 успешно сдан. Результат сохранён на устройстве.':'Для зачёта нужно не менее 80%.';renderList('english-c2-grammar-list',grammar,'grammar');renderList('english-c2-vocab-list',themes,'vocab');renderList('english-c2-reading-list',readings,'reading');renderList('english-c2-listening-list',listening,'listening');renderSpeaking();renderWriting();renderMistakes()}
$('english-c2-stage-next')?.addEventListener('click',nextQuestion);
$('english-c2-stage-close')?.addEventListener('click',()=>{$('english-c2-stage').style.display='none';recognition?.abort();if('speechSynthesis'in window)window.speechSynthesis.cancel()});
$('english-c2-stage-mic')?.addEventListener('click',recordSpeaking);
$('english-c2-exam-start')?.addEventListener('click',()=>startQuiz('exam',0));
$('english-c2-review')?.addEventListener('click',()=>startQuiz('review',0,true));
$('english-c2-writing-input')?.addEventListener('input',e=>{writeDraft=e.target.value;saveDraft()});
$('english-c2-writing-complete')?.addEventListener('click',completeWriting);
$('english-c2-word-review')?.addEventListener('click',reviewWords);
$('english-c2-word-know')?.addEventListener('click',()=>rateWord(true));
$('english-c2-word-repeat')?.addEventListener('click',()=>rateWord(false));
$('english-c2-writing-close')?.addEventListener('click',closeWriting);
document.addEventListener('DOMContentLoaded',render);window.addEventListener('family-english-progress',render);window.addEventListener('storage',render);window.addEventListener('beforeunload',()=>{recognition?.abort();window.speechSynthesis?.cancel()});render();
window.FamilyEnglishC2={ready:unlocked,progress:()=>({done:count(),total,examPassed:read(EXAM).passed===true&&Number(read(EXAM).percent)>=80}),refresh:render};
})();