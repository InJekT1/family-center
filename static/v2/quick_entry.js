(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initQuickEntry = ({ apiRequest, getSnapshot, getTodayDate, refresh, getWorkspaceOwnerId }) => {
  const quickTodoInput=document.getElementById("today-quick-text");
  const quickTodoListMode=document.getElementById("today-todo-list-mode");
  const quickTodoCreateTimeToggle=document.getElementById("today-todo-create-time-toggle");
  const quickTodoCreateTime=document.getElementById("today-todo-create-time");
  const quickTodoOptions=document.getElementById("today-todo-quick-options");
  let quickTodoCreateTimeEnabled=false;
  quickTodoCreateTimeToggle?.addEventListener("click",()=>{
    quickTodoCreateTimeEnabled=!quickTodoCreateTimeEnabled;
    quickTodoCreateTimeToggle.setAttribute("aria-pressed",String(quickTodoCreateTimeEnabled));
    if(quickTodoOptions)quickTodoOptions.hidden=!(quickTodoCreateTimeEnabled||quickTodoListEnabled);
    if(quickTodoCreateTime)quickTodoCreateTime.hidden=!quickTodoCreateTimeEnabled;
    if(quickTodoCreateTimeEnabled)quickTodoCreateTime?.focus();
    renderQuickTodoPreview();
  });
  const quickTodoVoiceButton=document.getElementById("today-todo-voice");
  const quickTodoVoiceStop=document.getElementById("today-todo-voice-stop");
  const quickTodoVoicePanel=document.getElementById("today-todo-voice-panel");
  const quickTodoVoiceStatus=document.getElementById("today-todo-voice-status");
  let quickTodoRecognition=null,quickTodoListEnabled=false,quickTodoVoiceText="";
  quickTodoListMode?.addEventListener("click",()=>{
    quickTodoListEnabled=!quickTodoListEnabled;
    quickTodoListMode.setAttribute("aria-pressed",String(quickTodoListEnabled));
    quickTodoInput?.classList.toggle("is-list-mode",quickTodoListEnabled);
    if(quickTodoInput){quickTodoInput.rows=quickTodoListEnabled?4:1;quickTodoInput.placeholder=quickTodoListEnabled?"Каждое дело с новой строки…":"Новое дело…";fitQuickTodoInput();}
    if(quickTodoOptions)quickTodoOptions.hidden=!(quickTodoListEnabled||quickTodoCreateTimeEnabled);
    renderQuickTodoPreview();
  });
  const stopTodoRecognition=()=>{
    if(!quickTodoRecognition)return;
    const recognition=quickTodoRecognition;quickTodoRecognition=null;
    try{recognition.stop();}catch(_){}
    if(quickTodoVoicePanel)quickTodoVoicePanel.hidden=true;
    if(quickTodoVoiceButton)quickTodoVoiceButton.hidden=false;
    if(quickTodoVoiceStop)quickTodoVoiceStop.hidden=true;
  };
  quickTodoVoiceButton?.addEventListener("click",()=>{
    const SpeechAPI=window.SpeechRecognition||window.webkitSpeechRecognition;
    if(!SpeechAPI){if(quickTodoVoiceStatus)quickTodoVoiceStatus.textContent="Голосовой ввод не поддерживается. Введите дела текстом.";return;}
    const recognition=new SpeechAPI();quickTodoRecognition=recognition;quickTodoVoiceText="";
    recognition.lang="ru-RU";recognition.interimResults=true;recognition.continuous=true;recognition.maxAlternatives=1;
    recognition.onresult=event=>{
      let interim="";
      for(let index=event.resultIndex;index<event.results.length;index++){
        const result=event.results[index],transcript=result[0]?.transcript||"";
        if(result.isFinal)quickTodoVoiceText+=" "+transcript;else interim+=" "+transcript;
      }
      const text=(quickTodoVoiceText+" "+interim).trim();
      if(quickTodoInput&&text){quickTodoInput.value=text;quickTodoInput.dispatchEvent(new Event("input",{bubbles:true}));}
      if(quickTodoVoiceStatus)quickTodoVoiceStatus.textContent=text||"Слушаю вас…";
    };
    recognition.onerror=event=>{
      if(quickTodoVoiceStatus)quickTodoVoiceStatus.textContent=event.error==="not-allowed"?"Микрофон запрещён. Проверьте доступы устройства в настройках.":"Ошибка распознавания: "+event.error;
    };
    recognition.onend=()=>{
      if(quickTodoRecognition===recognition)quickTodoRecognition=null;
      if(quickTodoVoicePanel)quickTodoVoicePanel.hidden=true;
      if(quickTodoVoiceButton)quickTodoVoiceButton.hidden=false;
      if(quickTodoVoiceStop)quickTodoVoiceStop.hidden=true;
      if(quickTodoInput&&quickTodoVoiceText.trim())quickTodoInput.value=quickTodoVoiceText.trim();
    };
    if(quickTodoVoicePanel)quickTodoVoicePanel.hidden=false;
    if(quickTodoVoiceButton)quickTodoVoiceButton.hidden=true;
    if(quickTodoVoiceStop)quickTodoVoiceStop.hidden=false;
    if(quickTodoVoiceStatus)quickTodoVoiceStatus.textContent="Слушаю вас…";
    try{recognition.start();}catch(error){quickTodoRecognition=null;if(quickTodoVoicePanel)quickTodoVoicePanel.hidden=true;if(quickTodoVoiceButton)quickTodoVoiceButton.hidden=false;if(quickTodoVoiceStatus)quickTodoVoiceStatus.textContent="Не удалось запустить микрофон: "+error.message;}
  });
  quickTodoVoiceStop?.addEventListener("click",stopTodoRecognition);
  const parseQuickTodos=value=>(window.FCV2Todos?.parseTodoUtterance(String(value||""),{listMode:quickTodoListEnabled})||[])
    .map(item=>({title:item.title,due_at:item.time?getTodayDate()+"T"+item.time+":00":null})).filter(item=>item.title);
  const quickTodoPreview=document.getElementById("today-todo-preview"),quickTodoCancel=document.getElementById("today-quick-cancel"),quickTodoSubmit=document.getElementById("today-quick-task");
  const renderQuickTodoPreview=()=>{
    const raw=quickTodoInput?.value.trim()||"",items=parseQuickTodos(raw);if(!quickTodoPreview)return;
    quickTodoPreview.replaceChildren();
    if(!raw){quickTodoPreview.hidden=true;if(quickTodoCancel)quickTodoCancel.hidden=true;return;}
    if(!quickTodoListEnabled&&items.length<=1){quickTodoPreview.hidden=true;if(quickTodoCancel)quickTodoCancel.hidden=true;return;}
    quickTodoPreview.hidden=false;if(quickTodoCancel)quickTodoCancel.hidden=false;
    const heading=document.createElement("strong");heading.textContent="Предварительный просмотр · "+items.length+" "+(items.length===1?"дело":items.length<5?"дела":"дел");quickTodoPreview.append(heading);
    const list=document.createElement("ol");
    items.forEach((item,index)=>{
      const li=document.createElement("li");const title=document.createElement("span");title.textContent=item.title;li.append(title);
      if(quickTodoListEnabled&&quickTodoCreateTimeEnabled&&items.length>1){
        const time=document.createElement("input");time.type="time";time.className="fc-todo-preview-time";time.setAttribute("aria-label","Время для дела "+(index+1));time.value=item.due_at?item.due_at.slice(11,16):"";
        li.append(time);
      }else{
        const timeLabel=document.createElement("small");timeLabel.textContent=item.due_at?" · "+item.due_at.slice(11,16):" · без времени";li.append(timeLabel);
      }
      list.append(li);
    });quickTodoPreview.append(list);
    // The add button remains a compact plus icon in all modes.
  };
  const fitQuickTodoInput=()=>{if(!quickTodoInput)return;quickTodoInput.style.height="auto";quickTodoInput.style.height=Math.max(40,quickTodoInput.scrollHeight)+"px";};
  quickTodoInput?.addEventListener("input",()=>{
    if(/\n/.test(quickTodoInput.value)&&!quickTodoListEnabled){
      quickTodoListEnabled=true;quickTodoListMode?.setAttribute("aria-pressed","true");
      quickTodoInput.classList.add("is-list-mode");quickTodoInput.rows=4;
      quickTodoInput.placeholder="Каждое дело с новой строки…";
      if(quickTodoOptions)quickTodoOptions.hidden=false;
      if(quickTodoCreateTime)quickTodoCreateTime.hidden=true;
    }
    fitQuickTodoInput();renderQuickTodoPreview();
  });
  fitQuickTodoInput();
  quickTodoCancel?.addEventListener("click",()=>{if(quickTodoInput)quickTodoInput.value="";renderQuickTodoPreview();quickTodoInput?.focus();});
  document.getElementById("today-quick-task")?.addEventListener("click",async()=>{
    const input=quickTodoInput,raw=input?.value.trim();if(!raw){input?.focus();return;}
    const todos=parseQuickTodos(raw);
    if(!todos.length){if(quickTodoVoiceStatus)quickTodoVoiceStatus.textContent="Не удалось распознать дела. Разделите их запятыми или строками.";return;}
    if(quickTodoListEnabled&&quickTodoCreateTimeEnabled&&todos.length>1){
      quickTodoPreview?.querySelectorAll(".fc-todo-preview-time").forEach((time,index)=>{if(todos[index])todos[index].due_at=time.value?getTodayDate()+"T"+time.value+":00":null;});
    }else if(quickTodoCreateTimeEnabled&&quickTodoCreateTime?.value&&todos.length===1&&!todos[0].due_at){
      todos[0].due_at=getTodayDate()+"T"+quickTodoCreateTime.value+":00";
    }
    const button=document.getElementById("today-quick-task");button.disabled=true;let added=0,failedItems=[];
    try{
      const results=await Promise.allSettled(todos.map(item=>apiRequest("/api/v2/tasks",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...item,repeat_interval:"once",is_shared:Boolean(getSnapshot()?.family?.id)})})));added=results.filter(result=>result.status==="fulfilled").length;failedItems=todos.filter((item,index)=>results[index].status==="rejected");if(failedItems.length)throw new Error("Не удалось добавить "+failedItems.length+" дел.");
      input.value="";input.rows=1;input.classList.remove("is-list-mode");quickTodoListEnabled=false;quickTodoListMode?.setAttribute("aria-pressed","false");input.placeholder="Новое дело…";input.style.height="40px";quickTodoCreateTimeEnabled=false;quickTodoCreateTimeToggle?.setAttribute("aria-pressed","false");if(quickTodoOptions)quickTodoOptions.hidden=true;if(quickTodoCreateTime)quickTodoCreateTime.value="";renderQuickTodoPreview();fitQuickTodoInput();await refresh();
      const note=document.getElementById("dashboard-note");if(note&&todos.length>1)note.textContent="Добавлено дел: "+added+".";
    }catch(error){if(added)await refresh().catch(()=>{});if(failedItems.length)input.value=failedItems.map(item=>item.due_at?item.title+" в "+item.due_at.slice(11,16):item.title).join(quickTodoListEnabled?"\n":", ");const note=document.getElementById("dashboard-note");if(note)note.textContent="Добавлено "+added+" из "+todos.length+". "+error.message;}
    finally{button.disabled=false;}
  });
  document.getElementById("today-quick-shopping")?.addEventListener("click",async()=>{
    const input=quickTodoInput,raw=input?.value.trim();if(!raw){input?.focus();return;}
    const products=(quickTodoListEnabled||/[,;\n]/.test(raw)?raw.split(/[,;\n]+/):[raw]).map(value=>value.trim()).filter(Boolean);
    const button=document.getElementById("today-quick-shopping");button.disabled=true;let added=0,failedProducts=[];
    try{
      const results=await Promise.allSettled(products.map(title=>apiRequest("/api/v2/shopping/items",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({title,quantity:"",store_name:"",notes:"",is_shared:Boolean(getSnapshot()?.family?.id)})})));added=results.filter(result=>result.status==="fulfilled").length;failedProducts=products.filter((title,index)=>results[index].status==="rejected");if(failedProducts.length)throw new Error("Не удалось добавить "+failedProducts.length+" товаров.");
      input.value="";await refresh();
      const note=document.getElementById("dashboard-note");if(note&&products.length>1)note.textContent="Добавлено покупок: "+added+".";
    }catch(error){if(added)await refresh().catch(()=>{});if(failedProducts.length)input.value=failedProducts.join(quickTodoListEnabled?"\n":", ");const note=document.getElementById("dashboard-note");if(note)note.textContent="Добавлено "+added+" из "+products.length+". "+error.message;}
    finally{button.disabled=false;}
  });

  };
})();
