(() => {
  const $ = (id) => document.getElementById(id);
  const note = (value) => { if ($("dashboard-note")) $("dashboard-note").textContent = value; };
  const empty = (node, value) => { node.replaceChildren(); const p=document.createElement("p"); p.className="fc-list-empty"; p.textContent=value; node.append(p); };
  const dateLabel = (value) => value ? String(value).slice(0,10).split("-").reverse().join(".") : "—";
  let ctx=null, dashboardSnapshot=null;
  let workspaceIsGuest=false, canViewFamilyStatus=false;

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

  async function loadAll() {
    if(!ctx?.apiRequest)return;
    try {
      const workspace = await ctx.apiRequest("/api/v2/workspaces/members");
      const members = workspace.items || [];
      communication.setMembers(members);
      workspaceIsGuest = Boolean(workspace.is_guest);
      canViewFamilyStatus = Boolean(workspace.can_view_family_status);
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
      // Background access refresh: keep the dashboard status reserved for user actions.
    }
    const jobs=[
      ["/api/v2/vehicles",data=>vehicleModule.load(data)],
      ["/api/v2/chat/rooms",data=>communication.setRooms(data)],
      ["/api/v2/health/medication-courses",data=>medication.setCourses(data)]
    ];
    if (canViewFamilyStatus) jobs.push(["/api/v2/family/status", renderStatuses]);
    await Promise.all(jobs.map(async([url,render])=>{try{render(await ctx.apiRequest(url));}catch(error){/* Background list refresh; do not report this as a failed save. */}}));
    try{const prefs=await ctx.apiRequest("/api/v2/profile/notification-preferences");const form=$("notification-categories-form");
      Object.entries(prefs.categories||{}).forEach(([key,value])=>{if(form?.elements[key])form.elements[key].checked=Boolean(value);});
    }catch(error){if($("notification-categories-note"))$("notification-categories-note").textContent=error.message;}
  }

  $("family-status-form")?.addEventListener("submit",async e=>{
    e.preventDefault();const form=e.currentTarget,b=form.querySelector("button[type=submit]");b.disabled=true;
    const data=Object.fromEntries(new FormData(form));data.duration_hours=Number(data.duration_hours);
    try{await ctx.apiRequest("/api/v2/family/status",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});form.elements.note.value="";await loadAll();note("Семейный статус обновлён.");}
    catch(error){note(error.message);}finally{b.disabled=false;}
  });
  const vehicleModule = window.FCV2Vehicle.create({getContext:()=>ctx,getSnapshot:()=>dashboardSnapshot,note,empty,dateLabel,loadAll});
  const archive = window.FCV2Archive.create({getContext:()=>ctx,getVehicleCatalog:()=>vehicleModule.getCatalog(),dateLabel,empty});
  const notificationPreferences = window.FCV2NotificationPreferences.create({getContext:()=>ctx});
  const microphoneAccess = window.FCV2MicrophoneAccess.create();
  const communication = window.FCV2Communication.create({getContext:()=>ctx,note,empty,loadAll});
  const medication = window.FCV2Medication.create({getContext:()=>ctx,note,empty,loadAll});
  window.FCV2Extended={render(snapshot,options){
    ctx=options||ctx;dashboardSnapshot=snapshot;communication.setMembers(snapshot.family?.members||[]);microphoneAccess.init();
    loadAll();
  }};
})();
