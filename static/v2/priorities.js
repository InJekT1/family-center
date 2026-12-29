(() => {
  let activePeriod = "today";
  const dateKey = value => {
    if (!value) return "";
    const date = new Date(value);
    return Number.isFinite(date.getTime()) ? [date.getFullYear(), String(date.getMonth()+1).padStart(2,"0"), String(date.getDate()).padStart(2,"0")].join("-") : "";
  };
  const dayStart = value => new Date(value.getFullYear(), value.getMonth(), value.getDate()).getTime();
  const render = (snapshot, context = {}) => {
    const list = document.getElementById("today-priority-list");
    if (!list) return;
    const todayKey = snapshot.date || dateKey(new Date());
    const todayDate = new Date(todayKey + "T00:00:00");
    const weekEnd = new Date(todayDate); weekEnd.setDate(weekEnd.getDate()+7);
    const taskItems = (snapshot.tasks?.items || []).filter(task => task.due_at && !task.is_archived && !task.is_completed);
    const agenda = snapshot.priority_agenda || snapshot.calendar_agenda || {};
    const events = (agenda.events || []).filter(event => event.starts_at && !event.is_completed);
    const birthdays = (snapshot.birthdays?.items || []).filter(item => item.next_date || Number.isFinite(Number(item.days_until)));
    const rows = [];
    taskItems.forEach(task => rows.push({kind:"task",id:task.id,title:task.title,when:task.due_at,completed:Boolean(task.is_completed),detail:"Задача",source:task}));
    events.forEach(event => rows.push({kind:"event",id:event.id,title:event.title,when:event.starts_at,completed:Boolean(event.is_completed),detail:"Событие",source:event}));
    birthdays.forEach(item => rows.push({kind:"birthday",id:item.id,title:item.person_name,when:item.next_date || (()=>{const d=new Date(todayDate);d.setDate(d.getDate()+Number(item.days_until||0));return d.toISOString();})(),completed:false,detail:"День рождения",source:item}));
    const within = (value, days) => {
      const key = dateKey(value);
      if (!key) return false;
      const d = new Date(key + "T00:00:00").getTime();
      return d >= dayStart(todayDate) && d < dayStart(days===0 ? new Date(todayDate.getFullYear(),todayDate.getMonth(),todayDate.getDate()+1) : weekEnd);
    };
    const todayRows = rows.filter(row => within(row.when,0));
    const weekRows = rows.filter(row => within(row.when,7)).sort((a,b)=>new Date(a.when)-new Date(b.when)||a.title.localeCompare(b.title,"ru"));
    const todayCount = document.getElementById("today-priority-today-count");
    const weekCount = document.getElementById("today-priority-week-count");
    if(todayCount) todayCount.textContent=String(todayRows.length);
    if(weekCount) weekCount.textContent=String(weekRows.length);
    const switcher = document.querySelector(".fc-priority-switch");
    switcher?.querySelectorAll("[data-priority-period]").forEach(button=>{
      const selected=button.dataset.priorityPeriod===activePeriod;
      button.setAttribute("aria-pressed",String(selected));
      if(!button.dataset.initialized){button.addEventListener("click",()=>{activePeriod=button.dataset.priorityPeriod;render(snapshot,context);});button.dataset.initialized="true";}
    });
    const visible = activePeriod==="today" ? todayRows : weekRows;
    list.replaceChildren();
    if(!visible.length){
      const empty=document.createElement("div");empty.className="fc-priority-empty";
      empty.textContent=activePeriod==="today"?"На сегодня дел и событий нет":"На ближайшие 7 дней дел и событий нет";
      list.append(empty);return;
    }
    visible.slice(0,12).forEach(item=>{
      const row=document.createElement("div");row.className="fc-priority-row fc-priority-row-"+item.kind;
      if(item.kind==="task"){
        const checkbox=document.createElement("input");checkbox.type="checkbox";checkbox.className="fc-priority-check";checkbox.checked=item.completed;checkbox.setAttribute("aria-label","Отметить задачу выполненной");
        checkbox.addEventListener("change",async()=>{
          checkbox.disabled=true;
          try{await context.apiRequest("/api/v2/tasks/"+item.id,{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({is_completed:checkbox.checked})});await context.refresh();}
          catch(error){checkbox.checked=!checkbox.checked;checkbox.disabled=false;const note=document.getElementById("dashboard-note");if(note)note.textContent=error.message;}
        });
        row.append(checkbox);
      }else{
        const icon=document.createElement("span");icon.className="fc-priority-kind";icon.textContent=item.kind==="birthday"?"♡":"•";row.append(icon);
      }
      const copy=document.createElement("div");copy.className="fc-priority-copy";
      const title=document.createElement("strong");title.className="fc-priority-title";title.textContent=item.title||"Без названия";
      if(item.completed)title.classList.add("is-completed");
      const meta=document.createElement("small");meta.className="fc-priority-meta";
      const date=new Date(item.when);const time=item.kind==="birthday"?"":date.toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit"});
      const dateLabel=date.toLocaleDateString("ru-RU",{day:"numeric",month:"short"});
      meta.textContent=item.detail+" · "+dateLabel+(time?" · "+time:"");
      copy.append(title,meta);row.append(copy);list.append(row);
    });
    if(visible.length>12){const more=document.createElement("small");more.className="fc-priority-more";more.textContent="Ещё "+(visible.length-12)+" записей";list.append(more);}
  };
  window.FCV2Priorities={render};
})();