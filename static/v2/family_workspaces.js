(() => {
  "use strict";
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initFamilyWorkspaces = function initFamilyWorkspaces({ getSnapshot, updateSummaries }) {
  const grid=document.querySelector(".fc-grid"); if(!grid)return;
  const sourceIds=["calendar-card","birthdays-card","vehicle-card","storage-card","medication-card"];
  const cards=Object.fromEntries(sourceIds.map(id=>[id,document.getElementById(id)]));
  if(!sourceIds.some(id=>cards[id]))return;
  const section=grid.querySelector('[data-section="family"]')?.parentElement;
  const hub=document.createElement("section");hub.className="fc-family-hub-grid";hub.dataset.section="family";hub.setAttribute("aria-label","Семья и быт");
  const specs=[
    {key:"calendar",title:"Календарь и дни рождения",icon:"▦",summary:"Ближайшие события и даты",ids:["calendar-card","birthdays-card"]},
    {key:"vehicle",title:"Автомобиль",icon:"⌁",summary:"Пробег, масло и фонды",ids:["vehicle-card"]},
    {key:"home",title:"Дом и вещи",icon:"⌂",summary:"Каталог, гарантии и обслуживание",ids:["storage-card"]},
    {key:"medication",title:"Курсы лекарств",icon:"＋",summary:"Активные курсы на сегодня",ids:["medication-card"]},
  ].map(spec=>({...spec,ids:spec.ids.filter(id=>cards[id])})).filter(spec=>spec.ids.length);
  const workspaces={};
  specs.forEach(spec=>{
    const tile=document.createElement("button");tile.type="button";tile.className="fc-family-hub-tile";tile.dataset.familyHubTile=spec.key;
    tile.innerHTML='<span class="fc-family-tile-icon"></span><strong></strong><small></small><span class="fc-family-tile-open">Открыть ↗</span>';
    tile.querySelector(".fc-family-tile-icon").textContent=spec.icon;tile.querySelector("strong").textContent=spec.title;tile.querySelector("small").textContent=spec.summary;
    const ws=document.createElement("section");ws.className="fc-family-workspace";ws.hidden=true;ws.dataset.familyWorkspace=spec.key;
    const head=document.createElement("header");head.className="fc-family-workspace-head";
    const back=document.createElement("button");back.type="button";back.textContent="← Семья и быт";back.addEventListener("click",()=>{ws.hidden=true;ws.style.setProperty("display","none","important");hub.hidden=false;hub.style.removeProperty("display");document.documentElement.removeAttribute("data-fc-family-workspace");});
    const heading=document.createElement("strong");heading.textContent=spec.title;head.append(back,heading);ws.append(head);
    spec.ids.forEach(id=>{const card=cards[id];if(card){card.dataset.section="family";ws.append(card);}});
    workspaces[spec.key]=ws;tile.addEventListener("click",()=>{const snapshot = getSnapshot(); if(snapshot) updateSummaries(snapshot);hub.hidden=true;Object.values(workspaces).forEach(w=>{w.hidden=true;w.style.setProperty("display","none","important");});spec.ids.forEach(id=>{const panel=cards[id];if(panel){panel.hidden=false;panel.style.removeProperty("display");}});if(spec.key==="calendar"){const firstTab=ws.querySelector('[data-family-calendar-tab="calendar"]');if(firstTab)firstTab.click();}ws.hidden=false;ws.removeAttribute("hidden");ws.style.setProperty("display","block","important");document.documentElement.dataset.fcFamilyWorkspace=spec.key;window.scrollTo({top:0,behavior:"instant"});});
    hub.append(tile);document.body.append(ws);
  });
  // Cards were moved into their workspace above. Do not remove them again:
  // doing so detaches every workspace (including #tasks-list) from the document.
  grid.append(hub);
  // Calendar and birthdays share a single window, with explicit internal tabs.
  const cal=workspaces.calendar,birth=cards["birthdays-card"],calendar=cards["calendar-card"];
  if(cal&&birth&&calendar){
    const tabs=document.createElement("nav");tabs.className="fc-family-inner-tabs";
    [["calendar","События"],["birthdays","Дни рождения"]].forEach(([key,label])=>{const b=document.createElement("button");b.type="button";b.setAttribute("aria-pressed",String(key==="calendar"));b.textContent=label;b.dataset.familyCalendarTab=key;b.addEventListener("click",()=>{calendar.hidden=key!=="calendar";birth.hidden=key!=="birthdays";tabs.querySelectorAll("button").forEach(x=>x.setAttribute("aria-pressed",String(x===b)));});tabs.append(b);});
    cal.querySelector(".fc-family-workspace-head").after(tabs);calendar.hidden=false;birth.hidden=true;
    const tools=document.getElementById("calendar-task-tools");if(tools){const d=document.createElement("details");d.className="fc-family-filters";const summary=document.createElement("summary");summary.textContent="Фильтры";d.append(summary,tools);calendar.querySelector(".fc-calendar-head")?.after(d);}
    const date=document.getElementById("calendar-task-reschedule-date");if(date){date.hidden=true;const count=document.getElementById("calendar-task-selected-count");const update=()=>{date.hidden=!(count&&Number((count.textContent.match(/\d+/)||[])[0])>0);};new MutationObserver(update).observe(count||date,{childList:true,subtree:true,characterData:true});}
  }
  const homeSearch=document.getElementById("home-search");if(homeSearch)homeSearch.placeholder="Найти вещь или комнату...";
  const homeCard=cards["storage-card"];if(homeCard){const filters=[...homeCard.querySelectorAll(".fc-calendar-task-tools")];filters.forEach(node=>{if(node.closest("details"))return;const d=document.createElement("details");d.className="fc-family-filters";const summary=document.createElement("summary");summary.textContent="Фильтры";d.append(summary,node);homeCard.insertBefore(d,homeCard.querySelector("#home-list"));});}
  const vehicle=cards["vehicle-card"];if(vehicle){const form=document.getElementById("vehicle-form");if(form){const d=document.createElement("details");d.className="fc-family-filters fc-vehicle-settings";const summary=document.createElement("summary");summary.textContent="⚙ Параметры авто";d.append(summary,form);vehicle.querySelector("#vehicle-form-slot")?.append(d);}};
};
})();
