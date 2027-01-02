(() => {
  const dateKey = value => {
    if (!value) return "";
    const raw = String(value);
    if (/^\d{4}-\d{2}-\d{2}$/.test(raw)) return raw;
    const date = new Date(value);
    return Number.isFinite(date.getTime()) ? [date.getFullYear(),String(date.getMonth()+1).padStart(2,"0"),String(date.getDate()).padStart(2,"0")].join("-") : "";
  };
  let selectedFilter="today";
  document.querySelectorAll("[data-priority-filter]").forEach(button=>button.addEventListener("click",()=>{selectedFilter=button.dataset.priorityFilter;document.querySelectorAll("[data-priority-filter]").forEach(item=>item.setAttribute("aria-pressed",String(item===button)));if(window.FCV2PrioritiesSnapshot)render(window.FCV2PrioritiesSnapshot,window.FCV2PrioritiesContext||{});}));
  const render = (snapshot, context = {}) => {
    window.FCV2PrioritiesSnapshot=snapshot;window.FCV2PrioritiesContext=context;
    const list=document.getElementById("today-priority-list");if(!list)return;
    const todayKey=dateKey(new Date()),todayDate=new Date(todayKey+"T00:00:00"),weekEnd=new Date(todayDate);weekEnd.setDate(weekEnd.getDate()+7);
    const agenda=snapshot.priority_agenda||snapshot.calendar_agenda||{};
    const rows=[];
    (agenda.events||[]).filter(event=>event.starts_at).forEach(event=>rows.push({kind:"event",id:event.id,title:event.title,when:event.starts_at,completed:Boolean(event.is_completed),detail:"Событие",source:event}));
    (snapshot.priority_birthdays||snapshot.birthdays?.items||[]).filter(item=>item.next_date||Number.isFinite(Number(item.days_until))).forEach(item=>rows.push({kind:"birthday",id:item.id,title:item.person_name,when:item.next_date||(()=>{const d=new Date(todayDate);d.setDate(d.getDate()+Number(item.days_until||0));return [d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-");})(),completed:false,detail:"День рождения",source:item}));
    (snapshot.finance?.mandatory?.items||[]).forEach(item=>{
      const dueDay=Number(item.due_day);if(!Number.isInteger(dueDay)||dueDay<1||dueDay>31)return;
      const next=new Date(todayDate);const currentMonthDays=new Date(next.getFullYear(),next.getMonth()+1,0).getDate();
      if(Math.min(dueDay,currentMonthDays)<next.getDate())next.setMonth(next.getMonth()+1,1);
      const monthDays=new Date(next.getFullYear(),next.getMonth()+1,0).getDate();next.setDate(Math.min(dueDay,monthDays));
      const when=[next.getFullYear(),String(next.getMonth()+1).padStart(2,"0"),String(next.getDate()).padStart(2,"0")].join("-");
      rows.push({kind:"finance",id:item.id,title:item.title,when,completed:false,detail:"Обязательный платёж",source:item});
    });
    const dayFloor=d=>new Date(d.getFullYear(),d.getMonth(),d.getDate()).getTime();
    const todayFloor=dayFloor(todayDate),weekFloor=dayFloor(weekEnd);
    const within=(v,end)=>{const k=dateKey(v);if(!k)return false;const d=new Date(k+"T00:00:00");const stamp=dayFloor(d);return stamp>=todayFloor&&stamp<end;};
    const todayRows=rows.filter(r=>within(r.when,todayFloor+86400000)).sort((a,b)=>new Date(a.when)-new Date(b.when)||String(a.title).localeCompare(String(b.title),"ru"));
    const weekRows=rows.filter(r=>within(r.when,weekFloor)).sort((a,b)=>new Date(a.when)-new Date(b.when)||String(a.title).localeCompare(String(b.title),"ru"));
    const visibleRows=selectedFilter==="today"?todayRows:weekRows;
    const tasks=(snapshot.tasks?.items||[]).filter(task=>!task.is_archived&&!task.is_completed);
    const taskCount=document.getElementById("today-priority-task-count");
    const shoppingCount=document.getElementById("today-priority-shopping-count");
    const pendingShopping=(snapshot.shopping?.items||[]).filter(item=>!item.is_purchased);
    if(taskCount)taskCount.textContent=String(window.FCV2TodayTaskCount??tasks.length);
    if(shoppingCount)shoppingCount.textContent=String(pendingShopping.length);
    const scrollToTasks=()=>{const card=document.getElementById("today-todos-details");if(!card)return;card.hidden=false;if(card.matches("details"))card.open=true;card.style.removeProperty("display");card.scrollIntoView({behavior:"smooth",block:"start"});};
    const scrollToShopping=()=>{const card=document.getElementById("today-shopping-details");if(!card)return;card.hidden=false;if(card.matches("details"))card.open=true;card.scrollIntoView({behavior:"smooth",block:"start"});};
    const tasksChip=document.getElementById("today-summary-tasks"),shoppingChip=document.getElementById("today-summary-shopping");
    if(tasksChip&&!tasksChip.dataset.initialized){tasksChip.dataset.initialized="true";tasksChip.addEventListener("click",event=>{event.preventDefault();event.stopPropagation();scrollToTasks();});}
    if(shoppingChip&&!shoppingChip.dataset.initialized){shoppingChip.dataset.initialized="true";shoppingChip.addEventListener("click",event=>{event.preventDefault();event.stopPropagation();scrollToShopping();});}
    const todayCount=document.getElementById("today-priority-today-count"),weekCount=document.getElementById("today-priority-week-count");
    if(todayCount)todayCount.textContent=String(todayRows.length);if(weekCount)weekCount.textContent=String(weekRows.length);
    list.replaceChildren();
    if(!visibleRows.length){const empty=document.createElement("div");empty.className="fc-priority-empty";empty.textContent=selectedFilter==="today"?"На сегодня важных событий нет":"На ближайшие 7 дней событий нет";list.append(empty);return;}
    let currentGroup="";
    visibleRows.forEach(item=>{
      const date=new Date(item.when),key=dateKey(item.when),group=key===todayKey?"Сегодня":date.toLocaleDateString("ru-RU",{weekday:"long",day:"numeric",month:"short"});
      if(group!==currentGroup){const header=document.createElement("div");header.className="fc-priority-day-heading";header.textContent=group;list.append(header);currentGroup=group;}
      const row=document.createElement("div");row.className="fc-priority-row fc-priority-row-"+item.kind;
      const icon=document.createElement("span");icon.className="fc-priority-kind";icon.textContent=item.kind==="birthday"?"♡":item.kind==="finance"?"₽":"•";row.append(icon);
      const copy=document.createElement("div");copy.className="fc-priority-copy";const title=document.createElement("strong");title.className="fc-priority-title";title.textContent=item.title||"Без названия";if(item.completed)title.classList.add("is-completed");
      const meta=document.createElement("small");meta.className="fc-priority-meta";const time=item.kind==="birthday"?"":date.toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit"});meta.textContent=item.detail+(time?" · "+time:"")+(item.kind==="finance"&&Number(item.source?.expected_amount)>0?" · "+Number(item.source.expected_amount).toLocaleString("ru-RU")+" ₽":"");copy.append(title,meta);row.append(copy);list.append(row);
    });
  };
  window.FCV2Priorities={render};
})();