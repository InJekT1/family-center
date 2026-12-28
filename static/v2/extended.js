(() => {
  const $ = (id) => document.getElementById(id);
  const note = (value) => { if ($("dashboard-note")) $("dashboard-note").textContent = value; };
  const empty = (node, value) => { node.replaceChildren(); const p=document.createElement("p"); p.className="fc-list-empty"; p.textContent=value; node.append(p); };
  const dateLabel = (value) => value ? String(value).slice(0,10).split("-").reverse().join(".") : "—";
  let ctx=null, dashboardSnapshot=null, rooms=[], courses=[], members=[], roomId=null, courseId=null;
  let workspaceIsGuest=false, canViewFamilyStatus=false;
  let vehicleLogs=[], activeVehicleId=null, vehicleLogTotal=0, vehicleLogOffset=0, vehicleLogLimit=20, medicationMemberFilter="", medicationStateFilter="all", medicationCoursesExpanded=false, chatMessageSearch="", chatPollTimer=null, chatPollPending=false;

  function renderVehicle(data) {
    const summary=$("vehicle-summary"), logs=$("vehicle-log-list"), form=$("vehicle-form");
    if(!summary||!logs||!form)return;
    const vehicles=data.vehicles||[];
    const v=data.vehicle;
    summary.replaceChildren();
    if(vehicles.length>1){
      const picker=document.createElement("select");picker.setAttribute("aria-label","Выбрать автомобиль");
      vehicles.forEach(item=>{const option=document.createElement("option");option.value=String(item.id);option.textContent=item.name+(item.make_model?" · "+item.make_model:"");picker.append(option);});
      picker.value=String(v?.id??activeVehicleId??"");
      picker.addEventListener("change",()=>{activeVehicleId=Number(picker.value);loadAll();});
      summary.append(picker);
    }
    const add=document.createElement("button");add.type="button";add.className="fc-small-button";add.textContent="＋ Добавить автомобиль";
    add.addEventListener("click",async()=>{
      const name=window.prompt("Название автомобиля");
      if(!name||!name.trim())return;
      try{
        const created=await ctx.apiRequest("/api/v2/vehicles",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:name.trim(),make_model:"",plate:"",current_mileage:0,oil_interval:10000,last_oil_mileage:0})});
        activeVehicleId=created.id;await loadAll();note("Автомобиль добавлен.");
      }catch(error){note(error.message);}
    });
    summary.append(add);
    if(v){
      const removeVehicle=document.createElement("button");removeVehicle.type="button";removeVehicle.className="fc-text-button";removeVehicle.textContent="Удалить автомобиль";
      removeVehicle.addEventListener("click",async()=>{
        if(!window.confirm("Удалить автомобиль и весь его журнал? Это действие нельзя отменить."))return;
        try{await ctx.apiRequest("/api/v2/vehicles/"+v.id,{method:"DELETE"});activeVehicleId=null;await loadAll();note("Автомобиль удалён.");}
        catch(error){note(error.message);}
      });
      summary.append(removeVehicle);
    }
    if(!v){const emptyState=document.createElement("p");emptyState.className="fc-list-empty";emptyState.textContent="Добавьте автомобиль, чтобы вести пробег, расходы и обслуживание.";summary.append(emptyState);empty(logs,"История заправок и обслуживания появится здесь.");return;}
    const title=document.createElement("strong");title.textContent=[v.name,v.make_model].filter(Boolean).join(" · ");
    const mileage=document.createElement("p");mileage.textContent="Пробег: "+Number(v.current_mileage).toLocaleString("ru-RU")+" км";
    const left=Number(v.oil_remaining_km ?? (Number(v.last_oil_mileage)+Number(v.oil_interval)-Number(v.current_mileage)));
    const overdue=Boolean(v.oil_overdue) || left<0;
    const dueSoon=Boolean(v.oil_due_soon) || (!overdue && left<=1000);
    const oil=document.createElement("p");oil.className=overdue||dueSoon?"fc-extended-warning":"fc-form-hint";
    oil.textContent=overdue?"Замена масла просрочена на "+Math.max(0,Number(v.current_mileage)-Number(v.oil_due_at ?? (Number(v.last_oil_mileage)+Number(v.oil_interval)))).toLocaleString("ru-RU")+" км":dueSoon?"Скоро замена масла · осталось "+left.toLocaleString("ru-RU")+" км":"До замены масла: "+left.toLocaleString("ru-RU")+" км";
    summary.append(title,mileage,oil);
    if(!form.contains(document.activeElement)){
      ["name","make_model","plate","current_mileage","oil_interval","last_oil_mileage"].forEach(k=>{form.elements[k].value=v[k]??"";});
      if(form.elements.is_shared)form.elements.is_shared.checked=Boolean(v.is_shared);
    }
    vehicleLogs=data.logs||[];vehicleLogTotal=Number(data.logTotal??vehicleLogs.length);
    const serviceRows=vehicleLogs.filter(item=>item.log_type==="service").sort((a,b)=>
      String(b.event_date||"").localeCompare(String(a.event_date||""))||Number(b.mileage||0)-Number(a.mileage||0));
    const lastService=serviceRows[0];
    const yearAgo=new Date();yearAgo.setDate(yearAgo.getDate()-365);
    const serviceSpend=vehicleLogs.filter(item=>["service","repair"].includes(item.log_type)&&
      String(item.event_date||"")>=yearAgo.toLocaleDateString("sv-SE")).reduce((sum,item)=>sum+Number(item.amount||0),0);
    const serviceInsight=document.createElement("p");serviceInsight.className="fc-form-hint";
    serviceInsight.textContent=(lastService
      ? "Последнее ТО: "+dateLabel(lastService.event_date)+" · "+Number(lastService.mileage).toLocaleString("ru-RU")+" км"
      : "История ТО пока не заполнена")+
      " · ТО и ремонт за 12 месяцев: "+serviceSpend.toLocaleString("ru-RU")+" ₽";
    summary.append(serviceInsight);

    const maintenancePanel=document.createElement("section");
    maintenancePanel.className="fc-vehicle-maintenance";
    const maintenanceTitle=document.createElement("strong");
    maintenanceTitle.textContent="Регламент обслуживания";
    const maintenanceHint=document.createElement("p");
    maintenanceHint.className="fc-form-hint";
    maintenanceHint.textContent="Контроль по пробегу и календарю: масло, фильтры, тормоза, шины, аккумулятор и другие работы.";
    const maintenanceList=document.createElement("div");
    maintenanceList.className="fc-vehicle-maintenance-list";
    const addRule=document.createElement("button");
    addRule.type="button";addRule.className="fc-small-button";addRule.textContent="＋ Добавить регламент";
    addRule.addEventListener("click",async()=>{
      const itemName=window.prompt("Что обслуживаем? Например: тормозная жидкость, свечи, шины");
      if(!itemName||!itemName.trim())return;
      const kmRaw=window.prompt("Интервал по пробегу в км (оставьте пустым, если не нужен)", "15000");
      if(kmRaw===null)return;
      const monthsRaw=window.prompt("Интервал по времени в месяцах (оставьте пустым, если не нужен)", "12");
      if(monthsRaw===null)return;
      const interval_km=kmRaw.trim()?Number(kmRaw):null;
      const interval_months=monthsRaw.trim()?Number(monthsRaw):null;
      if((interval_km!==null&&(!Number.isInteger(interval_km)||interval_km<1000))||
         (interval_months!==null&&(!Number.isInteger(interval_months)||interval_months<1))||
         (interval_km===null&&interval_months===null)){note("Укажите корректный интервал по пробегу и/или времени.");return;}
      try{
        await ctx.apiRequest("/api/v2/vehicles/"+v.id+"/maintenance",{method:"POST",headers:{"Content-Type":"application/json"},
          body:JSON.stringify({item_name:itemName.trim(),interval_km,interval_months})});
        await loadAll();note("Регламент добавлен.");
      }catch(error){note(error.message);}
    });
    maintenancePanel.append(maintenanceTitle,maintenanceHint,addRule,maintenanceList);
    summary.append(maintenancePanel);
    ctx.apiRequest("/api/v2/vehicles/"+v.id+"/maintenance").then(result=>{
      if(!maintenancePanel.isConnected||Number(activeVehicleId??v.id)!==Number(v.id))return;
      const items=result.items||[];
      maintenanceList.replaceChildren();
      items.forEach(rule=>{
        const row=document.createElement("article");row.className="fc-finance-row";
        const copy=document.createElement("span"),name=document.createElement("strong"),meta=document.createElement("small");
        name.textContent=rule.item_name;
        const due=[];
        if(rule.remaining_km!==null)due.push(rule.remaining_km<0?"просрочено на "+Math.abs(rule.remaining_km).toLocaleString("ru-RU")+" км":"через "+Number(rule.remaining_km).toLocaleString("ru-RU")+" км");
        if(rule.remaining_days!==null)due.push(rule.remaining_days<0?"просрочено на "+Math.abs(rule.remaining_days)+" дн.":"через "+rule.remaining_days+" дн.");
        meta.textContent=(rule.is_active?(rule.overdue?"Просрочено":rule.due_soon?"Скоро":"В норме"):"Отключено")+" · "+due.join(" / ")+(rule.notes?" · "+rule.notes:"");
        copy.append(name,meta);row.append(copy);
        const complete=document.createElement("button");complete.type="button";complete.className="fc-small-button";complete.textContent="Отметить ТО";
        complete.disabled=!rule.is_active;
        complete.addEventListener("click",async()=>{
          const raw=window.prompt("Фактический пробег на дату обслуживания",String(v.current_mileage));
          if(raw===null)return;const mileage=Number(raw);
          if(!Number.isInteger(mileage)||mileage<Number(v.current_mileage)){note("Пробег должен быть не меньше текущего показания.");return;}
          try{await ctx.apiRequest("/api/v2/vehicles/"+v.id+"/maintenance/"+rule.id+"/complete",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({serviced_on:new Date().toLocaleDateString("sv-SE"),mileage})});await loadAll();note("Обслуживание отмечено, следующий срок пересчитан.");}
          catch(error){note(error.message);}
        });
        row.append(complete);
        const edit=document.createElement("button");edit.type="button";edit.className="fc-text-button";edit.textContent="Изменить";
        edit.addEventListener("click",async()=>{
          const item_name=window.prompt("Название обслуживания",rule.item_name);if(item_name===null)return;
          const kmRaw=window.prompt("Интервал по пробегу, км (пусто — без интервала)",rule.interval_km??"");if(kmRaw===null)return;
          const monthsRaw=window.prompt("Интервал по времени, месяцев (пусто — без интервала)",rule.interval_months??"");if(monthsRaw===null)return;
          const interval_km=kmRaw.trim()?Number(kmRaw):null,interval_months=monthsRaw.trim()?Number(monthsRaw):null;
          if((interval_km!==null&&(!Number.isInteger(interval_km)||interval_km<1000))||(interval_months!==null&&(!Number.isInteger(interval_months)||interval_months<1))||(interval_km===null&&interval_months===null)){note("Укажите корректный интервал.");return;}
          try{await ctx.apiRequest("/api/v2/vehicles/"+v.id+"/maintenance/"+rule.id,{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({item_name:item_name.trim(),interval_km,interval_months,last_service_mileage:rule.last_service_mileage,last_service_date:rule.last_service_date})});await loadAll();note("Регламент обновлён.");}
          catch(error){note(error.message);}
        });
        row.append(edit);
        const remove=document.createElement("button");remove.type="button";remove.className="fc-text-button";remove.textContent="Удалить";
        remove.addEventListener("click",async()=>{if(!window.confirm("Удалить регламент «"+rule.item_name+"»?"))return;try{await ctx.apiRequest("/api/v2/vehicles/"+v.id+"/maintenance/"+rule.id,{method:"DELETE"});await loadAll();note("Регламент удалён.");}catch(error){note(error.message);}});
        row.append(remove);maintenanceList.append(row);
      });
      if(!items.length)empty(maintenanceList,"Регламентов пока нет. Добавьте обслуживание по пробегу и/или времени.");
    }).catch(error=>{empty(maintenanceList,"Не удалось загрузить регламент: "+error.message);});
    const logFilter=$("vehicle-log-filter");
    if(logFilter&&!logFilter.dataset.initialized){logFilter.addEventListener("change",()=>{vehicleLogOffset=0;loadVehicleLogPage();});logFilter.dataset.initialized="true";}
    const pageSize=$("vehicle-log-page-size");
    if(pageSize&&!pageSize.dataset.initialized){pageSize.value=String(vehicleLogLimit);pageSize.addEventListener("change",()=>{const next=Number(pageSize.value);if(![20,50,100].includes(next))return;vehicleLogLimit=next;vehicleLogOffset=0;loadVehicleLogPage();});pageSize.dataset.initialized="true";}
    ["vehicle-log-from","vehicle-log-to"].forEach(id=>{const control=$(id);if(control&&!control.dataset.initialized){control.addEventListener("change",()=>{vehicleLogOffset=0;loadVehicleLogPage();});control.dataset.initialized="true";}});
    ["vehicle-log-prev","vehicle-log-next"].forEach(id=>{const control=$(id);if(control&&!control.dataset.initialized){control.addEventListener("click",()=>{vehicleLogOffset=Math.max(0,vehicleLogOffset+(id==="vehicle-log-next"?vehicleLogLimit:-vehicleLogLimit));loadVehicleLogPage();});control.dataset.initialized="true";}});
    renderVehicleLogs();
    const costSummary=$("vehicle-cost-summary");
    if(costSummary)costSummary.textContent="Загружаю сводку расходов…";
    if(activeVehicleId&&ctx?.apiRequest){
      const monthKey=new Date().toLocaleDateString("sv-SE").slice(0,7);
      ctx.apiRequest("/api/v2/vehicles/"+activeVehicleId+"/logs/summary?date_from="+monthKey+"-01&date_to="+new Date().toLocaleDateString("sv-SE"))
        .then(result=>{if(costSummary&&Number(activeVehicleId)===Number(v.id)){const types={fuel:"Топливо",service:"ТО",repair:"Ремонт",insurance:"Страхование",other:"Прочее"};const byType=Object.entries(result.by_type||{}).map(([type,value])=>(types[type]||type)+": "+Number(value.count||0)+" · "+Number(value.amount||0).toLocaleString("ru-RU")+" ₽").join(" / ");costSummary.textContent="Записей в этом месяце: "+Number(result.total_count||0)+" · расходы по журналу: "+Number(result.total_amount||0).toLocaleString("ru-RU")+" ₽ · учтено в бюджете: "+Number(result.budgeted_amount||0).toLocaleString("ru-RU")+" ₽"+(byType?" · "+byType:"")+(result.cost_per_100km==null?" · стоимость на 100 км: недостаточно данных":" · ориентир на 100 км: "+Number(result.cost_per_100km).toLocaleString("ru-RU")+" ₽ ("+Number(result.mileage_delta_km).toLocaleString("ru-RU")+" км по журналу)");}})
        .catch(error=>{if(costSummary)costSummary.textContent="Не удалось загрузить сводку расходов: "+error.message;});
    }
  }

  function renderVehicleLogs() {
    const logs=$("vehicle-log-list");if(!logs)return;logs.replaceChildren();
    const visible=vehicleLogs;
    const count=$("vehicle-log-count");if(count)count.textContent="Показано "+(vehicleLogTotal?vehicleLogOffset+1:0)+"–"+(vehicleLogOffset+visible.length)+" из "+vehicleLogTotal;
    const prev=$("vehicle-log-prev"),next=$("vehicle-log-next");
    if(prev)prev.disabled=vehicleLogOffset<=0;
    if(next)next.disabled=vehicleLogOffset+visible.length>=vehicleLogTotal;
    const labels={fuel:"Заправка",service:"ТО",repair:"Ремонт",insurance:"Страховка",other:"Другое"};
    visible.forEach(item=>{
      const row=document.createElement("div");row.className="fc-finance-row";
      const copy=document.createElement("span"),name=document.createElement("strong"),meta=document.createElement("small");
      name.textContent=item.title;meta.textContent=(labels[item.log_type]||"Запись")+" · "+dateLabel(item.event_date)+" · "+Number(item.mileage).toLocaleString("ru-RU")+" км"+(item.is_budgeted?" · учтено в бюджете":"")+(item.notes?" · "+item.notes:"");
      copy.append(name,meta);const amount=document.createElement("strong");amount.textContent=Number(item.amount||0).toLocaleString("ru-RU")+" ₽";
      const remove=document.createElement("button");remove.type="button";remove.className="fc-text-button";remove.textContent="Удалить";remove.setAttribute("aria-label","Удалить запись: "+item.title);
      remove.addEventListener("click",async()=>{
        if(!window.confirm("Удалить эту запись из журнала?"))return;
        try{await ctx.apiRequest("/api/v2/vehicles/"+activeVehicleId+"/logs/"+item.id,{method:"DELETE"});await loadAll();note("Запись удалена.");}
        catch(error){note(error.message);}
      });
      row.append(copy,amount,remove);logs.append(row);
    });
    if(!visible.length)empty(logs,"Для выбранных фильтров записей нет.");
  }

  async function loadVehicleLogPage() {
    if(!ctx?.apiRequest||!activeVehicleId)return;
    const params=new URLSearchParams({limit:String(vehicleLogLimit),offset:String(vehicleLogOffset)});
    const kind=$("vehicle-log-filter")?.value||"all";
    const from=$("vehicle-log-from")?.value||"",to=$("vehicle-log-to")?.value||"";
    if(from&&to&&from>to){note("Дата «С» не может быть позже даты «По».");return;}
    if(kind!=="all")params.set("log_type",kind);
    if(from)params.set("date_from",from);
    if(to)params.set("date_to",to);
    try{
      const data=await ctx.apiRequest("/api/v2/vehicles/"+activeVehicleId+"/logs?"+params.toString());
      vehicleLogs=data.items||[];vehicleLogTotal=Number(data.total||0);vehicleLogOffset=Number(data.offset||0);
      renderVehicleLogs();
    }catch(error){note(error.message);}
  }

  function renderStatuses(data) {
    const list=$("family-status-list");if(!list)return;list.replaceChildren();
    const labels={available:"На связи",busy:"Занят(а)",away:"Не дома",driving:"За рулём",home:"Дома",sleeping:"Спит"};
    (data.items||[]).forEach(item=>{
      const row=document.createElement("div");row.className="fc-finance-row";const copy=document.createElement("span");
      const title=document.createElement("strong");title.textContent=item.display_name+" · "+(labels[item.status]||item.status);
      const meta=document.createElement("small");const remaining=Math.max(0,new Date(item.expires_at+"Z").getTime()-Date.now());const hours=Math.floor(remaining/3600000);const minutes=Math.floor((remaining%3600000)/60000);const expiry=remaining>0?(hours?"ещё "+hours+" ч":"ещё "+minutes+" мин"):"срок истёк";meta.textContent=[item.note,"до "+new Date(item.expires_at+"Z").toLocaleString("ru-RU",{dateStyle:"short",timeStyle:"short"}),expiry].filter(Boolean).join(" · ");
      copy.append(title,meta);row.append(copy);list.append(row);
    });
    if(!data.items?.length)empty(list,"Участники ещё не публиковали статусы.");
  }

  function makeMessageNode(msg) {
    const row=document.createElement("article");row.className="fc-chat-message";row.dataset.messageId=String(msg.id);
    const body=document.createElement("p");body.textContent=msg.body;
    const meta=document.createElement("small");const sender=members.find(x=>x.id===msg.sender_id);meta.textContent=(sender?.display_name||"Участник")+" · "+new Date(msg.created_at+"Z").toLocaleString("ru-RU",{dateStyle:"short",timeStyle:"short"});
    row.append(body,meta);return row;
  }
  function applyChatMessageSearch() {
    const list=$("chat-message-list");if(!list)return;
    const term=chatMessageSearch.trim().toLocaleLowerCase("ru-RU");let visible=0,total=0;
    list.querySelectorAll("[data-message-id]").forEach(row=>{total+=1;const match=!term||row.textContent.toLocaleLowerCase("ru-RU").includes(term);row.hidden=!match;if(match)visible+=1;});
    const count=$("chat-message-search-count");if(count)count.textContent=term?"Найдено "+visible+" из "+total+" загруженных сообщений":"Сообщений загружено: "+total;
  }
  $("chat-message-search")?.addEventListener("input",event=>{chatMessageSearch=event.currentTarget.value;applyChatMessageSearch();});
  $("chat-message-search")?.addEventListener("keydown",event=>{if(event.key!=="Escape"||!event.currentTarget.value)return;event.currentTarget.value="";chatMessageSearch="";applyChatMessageSearch();});

  async function openRoom(id) {
    if(!ctx)return;roomId=id;const room=rooms.find(x=>x.id===id);
    $("chat-active-title").textContent=room?.title||"Сообщения";$("chat-panel").hidden=false;renderRooms();
    try{const data=await ctx.apiRequest("/api/v2/chat/rooms/"+id+"/messages?limit=50");if(roomId!==id)return;
      const list=$("chat-message-list");list.replaceChildren();
      (data.items||[]).forEach(msg=>list.append(makeMessageNode(msg)));
      applyChatMessageSearch();
      const older=$("chat-load-older");if(older)older.hidden=(data.items||[]).length<50;
      if(!data.items?.length)empty(list,"Сообщений пока нет. Напишите первым.");list.scrollTop=list.scrollHeight;
    }catch(error){note(error.message);}
  }
  async function pollChatMessages() {
    if(chatPollPending||!ctx?.apiRequest||!roomId||document.visibilityState!=="visible")return;
    const panel=$("chat-panel"),list=$("chat-message-list");
    if(!panel||panel.hidden||!list||panel.getClientRects().length===0)return;
    const requestedRoom=roomId;
    chatPollPending=true;
    try{
      const data=await ctx.apiRequest("/api/v2/chat/rooms/"+requestedRoom+"/messages?limit=50");
      if(roomId!==requestedRoom||document.visibilityState!=="visible")return;
      const items=data.items||[];
      const known=new Set(Array.from(list.querySelectorAll("[data-message-id]"),node=>node.dataset.messageId));
      const fresh=items.filter(item=>!known.has(String(item.id)));
      if(!fresh.length)return;
      const nearBottom=list.scrollHeight-list.scrollTop-list.clientHeight<80;
      list.querySelector(".fc-list-empty")?.remove();
      fresh.forEach(item=>list.append(makeMessageNode(item)));
      applyChatMessageSearch();
      if(nearBottom)list.scrollTop=list.scrollHeight;
    }catch(_){
      // A transient poll failure must not interrupt typing or replace chat history.
    }finally{
      chatPollPending=false;
    }
  }
  function scheduleChatPoll(delay=6000) {
    clearTimeout(chatPollTimer);
    chatPollTimer=setTimeout(async()=>{
      await pollChatMessages();
      scheduleChatPoll(document.visibilityState==="visible"?6000:12000);
    },delay);
  }
  document.addEventListener("visibilitychange",()=>{
    if(document.visibilityState==="visible")scheduleChatPoll(250);
    else clearTimeout(chatPollTimer);
  });
  window.addEventListener("online",()=>scheduleChatPoll(250));
  scheduleChatPoll(6000);

  async function loadOlderMessages() {
    const list=$("chat-message-list"),button=$("chat-load-older");if(!ctx||!roomId||!list||!button||button.disabled)return;
    const first=list.querySelector("[data-message-id]");if(!first)return;
    button.disabled=true;const oldHeight=list.scrollHeight;
    try{const data=await ctx.apiRequest("/api/v2/chat/rooms/"+roomId+"/messages?before_id="+encodeURIComponent(first.dataset.messageId)+"&limit=50");
      if(!data.items?.length){button.hidden=true;return;}
      data.items.forEach(msg=>list.insertBefore(makeMessageNode(msg),list.firstChild));
      if(data.items.length<50)button.hidden=true;
      applyChatMessageSearch();
      list.scrollTop=list.scrollHeight-oldHeight;
    }catch(error){note(error.message);}finally{button.disabled=false;}
  }

  function renderRooms() {
    const list=$("chat-room-list");if(!list)return;list.replaceChildren();
    rooms.forEach(room=>{const b=document.createElement("button");b.type="button";b.className="fc-chat-room"+(room.id===roomId?" is-active":"");b.textContent=room.title;b.setAttribute("aria-pressed",String(room.id===roomId));b.addEventListener("click",()=>openRoom(room.id));list.append(b);});
    if(!rooms.length)empty(list,"Создайте чат для участников пространства.");
  }

  function renderCourses(data) {
    courses=data.items||[];const list=$("medication-course-list");if(!list)return;
    const memberInput=$("medication-member-filter"),stateSelect=$("medication-state-filter");
    if(memberInput&&!memberInput.dataset.initialized){memberInput.addEventListener("input",()=>{medicationMemberFilter=memberInput.value.trim().toLocaleLowerCase("ru-RU");medicationCoursesExpanded=false;renderCourses({items:courses});});memberInput.dataset.initialized="true";}
    if(memberInput&&!memberInput.dataset.escapeReady){memberInput.addEventListener("keydown",event=>{if(event.key!=="Escape"||!memberInput.value)return;memberInput.value="";medicationMemberFilter="";medicationCoursesExpanded=false;renderCourses({items:courses});});memberInput.dataset.escapeReady="true";}
    if(stateSelect&&!stateSelect.dataset.initialized){stateSelect.addEventListener("change",()=>{medicationStateFilter=stateSelect.value;medicationCoursesExpanded=false;renderCourses({items:courses});});stateSelect.dataset.initialized="true";}
    const medicationReset=$("medication-filter-reset");if(medicationReset&&!medicationReset.dataset.initialized){medicationReset.addEventListener("click",()=>{medicationMemberFilter="";medicationStateFilter="all";medicationCoursesExpanded=false;if(memberInput)memberInput.value="";if(stateSelect)stateSelect.value="all";renderCourses({items:courses});});medicationReset.dataset.initialized="true";}
    if(memberInput)memberInput.value=medicationMemberFilter;if(stateSelect)stateSelect.value=medicationStateFilter;
    const today=new Date().toLocaleDateString("sv-SE");
    const visibleCourses=courses.filter(course=>{
      const matchesMember=!medicationMemberFilter||[course.member_name,course.medicine_name].join(" ").toLocaleLowerCase("ru-RU").includes(medicationMemberFilter);
      const active=Boolean(course.is_active)&&(!course.end_date||course.end_date>=today);
      return matchesMember&&(medicationStateFilter==="all"||(medicationStateFilter==="active"?active:!active));
    });
    const count=$("medication-course-count");
    const toggle=$("medication-courses-toggle");
    const displayedCourses=medicationCoursesExpanded?visibleCourses:visibleCourses.slice(0,6);
    if(count)count.textContent="Курсов: "+visibleCourses.length+" · показано "+displayedCourses.length;
    if(toggle){toggle.hidden=visibleCourses.length<=6;toggle.textContent=medicationCoursesExpanded?"Свернуть курсы":"Показать все ("+visibleCourses.length+")";toggle.setAttribute("aria-expanded",String(medicationCoursesExpanded));}
    list.replaceChildren();
    displayedCourses.forEach(course=>{
      const row=document.createElement("article");row.className="fc-medication-course";const copy=document.createElement("div");
      const title=document.createElement("strong");title.textContent=course.medicine_name;
      const meta=document.createElement("small");meta.textContent=course.member_name+" · "+dateLabel(course.start_date)+(course.end_date?" — "+dateLabel(course.end_date):" · без даты окончания")+(course.schedule?.length?" · "+course.schedule.join(", "):"");
      copy.append(title,meta);if(course.instructions){const p=document.createElement("p");p.textContent=course.instructions;copy.append(p);}
      const b=document.createElement("button");b.type="button";b.className="fc-small-button";b.textContent="История";b.addEventListener("click",()=>openCourse(course.id));row.append(copy,b);
      if(course.can_edit){const edit=document.createElement("button");edit.type="button";edit.className="fc-text-button";edit.textContent="Изменить";edit.addEventListener("click",()=>{const form=$("medication-course-form");if(!form)return;form.elements.member_name.value=course.member_name;form.elements.medicine_name.value=course.medicine_name;form.elements.instructions.value=course.instructions||"";form.elements.start_date.value=course.start_date;form.elements.end_date.value=course.end_date||"";form.elements.schedule.value=(course.schedule||[]).join(", ");form.elements.is_shared.checked=Boolean(course.is_shared);form.dataset.editId=String(course.id);form.querySelector("button[type=submit]").textContent="Сохранить изменения";form.closest("details").open=true;form.scrollIntoView({behavior:"smooth",block:"center"});});row.append(edit);}
      list.append(row);
    });
    if(!visibleCourses.length)empty(list,courses.length?"По выбранным условиям курсов нет.":"Добавьте курс, чтобы отмечать приёмы и видеть историю.");
  }

  async function openCourse(id) {
    if(!ctx)return;courseId=id;const course=courses.find(x=>x.id===id);$("medication-dose-panel").hidden=false;
    $("medication-active-title").textContent=(course?.medicine_name||"Курс")+" · "+(course?.member_name||"");
    try{const [data,adherence]=await Promise.all([
      ctx.apiRequest("/api/v2/health/medication-courses/"+id+"/doses"),
      ctx.apiRequest("/api/v2/health/medication-courses/"+id+"/adherence")
    ]);if(courseId!==id)return;
      const list=$("medication-dose-list");list.replaceChildren();
      (data.items||[]).forEach(dose=>{const row=document.createElement("div");row.className="fc-finance-row";const copy=document.createElement("span"),title=document.createElement("strong"),meta=document.createElement("small");
        title.textContent=dose.state==="taken"?"Принято":"Пропущено";meta.textContent=new Date(dose.scheduled_at).toLocaleString("ru-RU")+(dose.note?" · "+dose.note:"");copy.append(title,meta);row.append(copy);
        if(dose.can_delete){const remove=document.createElement("button");remove.type="button";remove.className="fc-text-button";remove.textContent="Отменить";remove.setAttribute("aria-label","Удалить отметку о приёме");remove.addEventListener("click",async()=>{if(!window.confirm("Удалить эту отметку о приёме?"))return;remove.disabled=true;try{await ctx.apiRequest("/api/v2/health/medication-courses/"+id+"/doses/"+dose.id,{method:"DELETE"});await openCourse(id);}catch(error){note(error.message);remove.disabled=false;}});row.append(remove);}
        list.append(row);});
      const doses=data.items||[];const taken=doses.filter(x=>x.state==="taken").length;const skipped=doses.filter(x=>x.state==="skipped").length;
      const summary=$("medication-dose-summary");if(summary)summary.textContent="Отметок: "+doses.length+" · принято: "+taken+" · пропущено: "+skipped+
        " · просрочено без отметки: "+Number(adherence.unrecorded_overdue_count||0)+
        " · выполнение: "+(adherence.adherence_percent===null?"пока нет данных":adherence.adherence_percent+"%");
      if(!data.items?.length)empty(list,"Отметок пока нет.");
    }catch(error){note(error.message);}
  }

  $("medication-courses-toggle")?.addEventListener("click",()=>{medicationCoursesExpanded=!medicationCoursesExpanded;renderCourses({items:courses});});

  async function loadAll() {
    if(!ctx?.apiRequest)return;
    try {
      const workspace = await ctx.apiRequest("/api/v2/workspaces/members");
      members = workspace.items || [];
      workspaceIsGuest = Boolean(workspace.is_guest);
      canViewFamilyStatus = Boolean(workspace.can_view_family_status);
      const memberSelect = $("chat-room-members");
      if (memberSelect) {
        const selected = new Set(Array.from(memberSelect.selectedOptions, option => option.value));
        memberSelect.replaceChildren();
        members.forEach(member => {
          const option = document.createElement("option");
          option.value = String(member.id);
          option.textContent = member.display_name || "Участник";
          option.selected = selected.has(option.value);
          memberSelect.append(option);
        });
      }
      const statusCard = $("family-status-list")?.closest(".fc-card");
      if (statusCard) {
        statusCard.dataset.workspaceAccessHidden = canViewFamilyStatus ? "false" : "true";
        statusCard.hidden = !canViewFamilyStatus;
      }
    } catch (error) {
      workspaceIsGuest = true;
      canViewFamilyStatus = false;
      const statusCard = $("family-status-list")?.closest(".fc-card");
      if (statusCard) {
        statusCard.dataset.workspaceAccessHidden = "true";
        statusCard.hidden = true;
      }
      note(error.message);
    }
    const jobs=[
      ["/api/v2/vehicles",async data=>{
        const vehicles=data.items||[];
        if(!vehicles.some(item=>Number(item.id)===Number(activeVehicleId)))activeVehicleId=vehicles[0]?.id??null;
        const selected=vehicles.find(item=>Number(item.id)===Number(activeVehicleId))||null;
        vehicleLogOffset=0;
        const params=new URLSearchParams({limit:String(vehicleLogLimit),offset:"0"});
        const logs=selected?await ctx.apiRequest("/api/v2/vehicles/"+selected.id+"/logs?"+params.toString()):{items:[],total:0};
        vehicleLogs=logs.items||[];vehicleLogTotal=Number(logs.total||0);
        renderVehicle({vehicle:selected,logs:vehicleLogs,logTotal:vehicleLogTotal,vehicles});
      }],
      ["/api/v2/chat/rooms",data=>{rooms=data.items||[];if(!rooms.some(x=>x.id===roomId))roomId=rooms[0]?.id||null;renderRooms();if(roomId)openRoom(roomId);else $("chat-panel").hidden=true;}],
      ["/api/v2/health/medication-courses",renderCourses]
    ];
    if (canViewFamilyStatus) jobs.push(["/api/v2/family/status", renderStatuses]);
    await Promise.all(jobs.map(async([url,render])=>{try{render(await ctx.apiRequest(url));}catch(error){note(error.message);}}));
    try{const prefs=await ctx.apiRequest("/api/v2/profile/notification-preferences");const form=$("notification-categories-form");
      Object.entries(prefs.categories||{}).forEach(([key,value])=>{if(form?.elements[key])form.elements[key].checked=Boolean(value);});
    }catch(error){if($("notification-categories-note"))$("notification-categories-note").textContent=error.message;}
  }

  $("vehicle-form")?.addEventListener("submit",async e=>{
    e.preventDefault();const form=e.currentTarget,b=form.querySelector("button[type=submit]");b.disabled=true;
    const data=Object.fromEntries(new FormData(form));["current_mileage","oil_interval","last_oil_mileage"].forEach(k=>data[k]=Number(data[k]));
    data.is_shared=Boolean(form.elements.is_shared?.checked);
    try{if(activeVehicleId){await ctx.apiRequest("/api/v2/vehicles/"+activeVehicleId,{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});}else{const created=await ctx.apiRequest("/api/v2/vehicle",{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});activeVehicleId=created.id;}await loadAll();note("Данные автомобиля сохранены.");}
    catch(error){note(error.message);}finally{b.disabled=false;}
  });
  $("vehicle-log-form")?.addEventListener("submit",async e=>{
    e.preventDefault();const form=e.currentTarget,b=form.querySelector("button[type=submit]");b.disabled=true;
    const data=Object.fromEntries(new FormData(form));data.mileage=Number(data.mileage);data.amount=Number(data.amount||0);data.add_to_budget=form.elements.add_to_budget.checked;
    try{const endpoint=activeVehicleId?"/api/v2/vehicles/"+activeVehicleId+"/logs":"/api/v2/vehicle/logs";await ctx.apiRequest(endpoint,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});form.reset();await loadAll();note("Запись автомобиля добавлена.");}
    catch(error){note(error.message);}finally{b.disabled=false;}
  });
  $("family-status-form")?.addEventListener("submit",async e=>{
    e.preventDefault();const form=e.currentTarget,b=form.querySelector("button[type=submit]");b.disabled=true;
    const data=Object.fromEntries(new FormData(form));data.duration_hours=Number(data.duration_hours);
    try{await ctx.apiRequest("/api/v2/family/status",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});form.elements.note.value="";await loadAll();note("Семейный статус обновлён.");}
    catch(error){note(error.message);}finally{b.disabled=false;}
  });
  $("chat-room-form")?.addEventListener("submit",async e=>{
    e.preventDefault();const form=e.currentTarget,b=form.querySelector("button[type=submit]");b.disabled=true;
    const data=Object.fromEntries(new FormData(form));data.member_ids=Array.from($("chat-room-members").selectedOptions).map(x=>Number(x.value));
    data.is_shared = data.room_type === "family";
    if(data.room_type==="direct"&&data.member_ids.length!==1){note("Для личного чата выберите ровно одного собеседника.");b.disabled=false;return;}
    if(data.room_type==="group"&&!data.member_ids.length){note("Выберите хотя бы одного участника группового чата.");b.disabled=false;return;}
    try{const room=await ctx.apiRequest("/api/v2/chat/rooms",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});form.reset();await loadAll();await openRoom(room.id);}
    catch(error){note(error.message);}finally{b.disabled=false;}
  });
  $("chat-load-older")?.addEventListener("click",loadOlderMessages);
  $("chat-message-form")?.addEventListener("submit",async e=>{
    e.preventDefault();if(!roomId)return;const form=e.currentTarget,b=form.querySelector("button[type=submit]");b.disabled=true;
    try{await ctx.apiRequest("/api/v2/chat/rooms/"+roomId+"/messages",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({body:form.elements.body.value})});form.reset();await openRoom(roomId);}
    catch(error){note(error.message);}finally{b.disabled=false;}
  });
  $("medication-course-form")?.addEventListener("submit",async e=>{
    e.preventDefault();const form=e.currentTarget,b=form.querySelector("button[type=submit]");b.disabled=true;
    const data=Object.fromEntries(new FormData(form));data.schedule=data.schedule.split(",").map(x=>x.trim()).filter(Boolean);data.end_date=data.end_date||null;data.is_shared=form.elements.is_shared.checked;
    const editId=form.dataset.editId;const method=editId?"PATCH":"POST";const url=editId?"/api/v2/health/medication-courses/"+editId:"/api/v2/health/medication-courses";
    try{await ctx.apiRequest(url,{method,headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});form.reset();delete form.dataset.editId;form.querySelector("button[type=submit]").textContent="Сохранить курс";await loadAll();note(editId?"Курс обновлён.":"Курс добавлен.");}
    catch(error){note(error.message);}finally{b.disabled=false;}
  });
  $("medication-dose-form")?.addEventListener("submit",async e=>{
    e.preventDefault();if(!courseId)return;const form=e.currentTarget,b=form.querySelector("button[type=submit]");b.disabled=true;
    const data=Object.fromEntries(new FormData(form));
    try{await ctx.apiRequest("/api/v2/health/medication-courses/"+courseId+"/doses",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});form.reset();await openCourse(courseId);note("Отметка о приёме сохранена.");}
    catch(error){note(error.message);}finally{b.disabled=false;}
  });
  $("notification-categories-all")?.addEventListener("click",()=>{
    const form=$("notification-categories-form");
    ["tasks","calendar","birthdays","shopping","health","chat","finance"].forEach(key=>{form.elements[key].checked=true;});
  });
  $("notification-categories-none")?.addEventListener("click",()=>{
    const form=$("notification-categories-form");
    ["tasks","calendar","birthdays","shopping","health","chat","finance"].forEach(key=>{form.elements[key].checked=false;});
  });
  $("notification-categories-form")?.addEventListener("submit",async e=>{
    e.preventDefault();const form=e.currentTarget,b=form.querySelector("button[type=submit]"),status=$("notification-categories-note");b.disabled=true;
    const categories={};["tasks","calendar","birthdays","shopping","health","chat","finance"].forEach(k=>categories[k]=form.elements[k].checked);
    try{await ctx.apiRequest("/api/v2/profile/notification-preferences",{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({categories})});status.textContent="Категории уведомлений сохранены.";}
    catch(error){status.textContent=error.message;}finally{b.disabled=false;}
  });

  window.FCV2Extended={render(snapshot,options){
    ctx=options||ctx;dashboardSnapshot=snapshot;members=snapshot.family?.members||[];
    const select=$("chat-room-members");
    if(select&&!select.dataset.loaded){members.forEach(member=>{const option=document.createElement("option");option.value=String(member.id);option.textContent=member.display_name||"Участник";select.append(option);});select.dataset.loaded="true";}
    loadAll();
  }};
})();
