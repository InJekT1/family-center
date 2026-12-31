(() => {
  const dateKey = value => {
    if (!value) return "";
    const raw = String(value);
    if (/^\\d{4}-\\d{2}-\\d{2}$/.test(raw)) return raw;
    const date = new Date(value);
    return Number.isFinite(date.getTime()) ? [date.getFullYear(),String(date.getMonth()+1).padStart(2,"0"),String(date.getDate()).padStart(2,"0")].join("-") : "";
  };
  let selectedFilter="today";
  document.querySelectorAll("[data-priority-filter]").forEach(button=>button.addEventListener("click",()=>{selectedFilter=button.dataset.priorityFilter;document.querySelectorAll("[data-priority-filter]").forEach(item=>item.setAttribute("aria-pressed",String(item===button)));if(window.FCV2PrioritiesSnapshot)render(window.FCV2PrioritiesSnapshot,window.FCV2PrioritiesContext||{});}));
  const render = (snapshot, context = {}) => {
    window.FCV2PrioritiesSnapshot=snapshot;window.FCV2PrioritiesContext=context;
    const list=document.getElementById("today-priority-list");if(!list)return;
    const todayKey=dateKey(new Date()),todayDate=new Date(todayKey+"T00:00:00"),weekEnd=new Date(todayDate);weekEnd.setDate(weekEnd.getDate()+7);
    const tasks=(snapshot.tasks?.items||[]).filter(task=>task.due_at&&!task.is_archived&&!task.is_completed);
    const agenda=snapshot.priority_agenda||snapshot.calendar_agenda||{};
    const rows=[];
    tasks.forEach(task=>rows.push({kind:"task",id:task.id,title:task.title,when:task.due_at,completed:false,detail:"Дело",source:task}));
    (agenda.events||[]).filter(event=>event.starts_at).forEach(event=>rows.push({kind:"event",id:event.id,title:event.title,when:event.starts_at,completed:Boolean(event.is_completed),detail:"Событие",source:event}));
    (snapshot.priority_birthdays||snapshot.birthdays?.items||[]).filter(item=>item.next_date||Number.isFinite(Number(item.days_until))).forEach(item=>rows.push({kind:"birthday",id:item.id,title:item.person_name,when:item.next_date||(()=>{const d=new Date(todayDate);d.setDate(d.getDate()+Number(item.days_until||0));return [d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-");})(),completed:false,detail:"День рождения",source:item}));
    const dayFloor=d=>new Date(d.getFullYear(),d.getMonth(),d.getDate()).getTime();
    const todayFloor=dayFloor(todayDate),weekFloor=dayFloor(weekEnd);
    const within=(v,end)=>{const k=dateKey(v);if(!k)return false;const d=new Date(k+"T00:00:00");const stamp=dayFloor(d);return stamp>=todayFloor&&stamp<end;};
    const todayRows=rows.filter(r=>within(r.when,todayFloor+86400000)).sort((a,b)=>new Date(a.when)-new Date(b.when)||String(a.title).localeCompare(String(b.title),"ru"));
    const weekRows=rows.filter(r=>within(r.when,weekFloor)).sort((a,b)=>new Date(a.when)-new Date(b.when)||String(a.title).localeCompare(String(b.title),"ru"));
    const todayCount=document.getElementById("today-priority-today-count"),weekCount=document.getElementById("today-priority-week-count");
    if(todayCount)todayCount.textContent=String(todayRows.length);if(weekCount)weekCount.textContent=String(weekRows.length);
    list.replaceChildren();
    const visibleRows=selectedFilter==="today"?todayRows:weekRows;
    if(!visibleRows.length){const empty=document.createElement("div");empty.className="fc-priority-empty";empty.textContent=selectedFilter==="today"?"На сегодня важных дел нет":"На ближайшие 7 дней дел и событий нет";list.append(empty);return;}
    let currentGroup="";
    visibleRows.forEach(item=>{
      const date=new Date(item.when),key=dateKey(item.when),group=key===todayKey?"Сегодня":date.toLocaleDateString("ru-RU",{weekday:"long",day:"numeric",month:"short"});
      if(group!==currentGroup){const header=document.createElement("div");header.className="fc-priority-day-heading";header.textContent=group;list.append(header);currentGroup=group;}
      const row=document.createElement("div");row.className="fc-priority-row fc-priority-row-"+item.kind;
      if(item.kind==="task"){const checkbox=document.createElement("input");checkbox.type="checkbox";checkbox.className="fc-priority-check";checkbox.checked=item.completed;checkbox.setAttribute("aria-label","Отметить дело выполненным");checkbox.addEventListener("change",async()=>{checkbox.disabled=true;try{await context.apiRequest("/api/v2/tasks/"+item.id,{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({is_completed:checkbox.checked})});await context.refresh();}catch(error){checkbox.checked=!checkbox.checked;checkbox.disabled=false;const note=document.getElementById("dashboard-note");if(note)note.textContent=error.message;}});row.append(checkbox);}else{const icon=document.createElement("span");icon.className="fc-priority-kind";icon.textContent=item.kind==="birthday"?"♡":"•";row.append(icon);}
      const copy=document.createElement("div");copy.className="fc-priority-copy";const title=document.createElement("strong");title.className="fc-priority-title";title.textContent=item.title||"Без названия";if(item.completed)title.classList.add("is-completed");
      const meta=document.createElement("small");meta.className="fc-priority-meta";const time=item.kind==="birthday"?"":date.toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit"});meta.textContent=item.detail+(time?" · "+time:"");copy.append(title,meta);row.append(copy);list.append(row);
    });
  };
  window.FCV2Priorities={render};
})();