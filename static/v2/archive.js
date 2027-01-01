(() => {
  window.FCV2Archive = {
    create({ getContext, getVehicleCatalog, dateLabel, empty }) {
      const $ = (id) => document.getElementById(id);
        const archiveDialog=$("settings-period-archive-dialog"),archiveMonth=$("settings-archive-month");
        const archiveMonthValue=()=>String(archiveMonth?.value||new Date().toLocaleDateString("sv-SE").slice(0,7));
        const renderArchiveRows=(list,items,mapper,emptyMessage)=>{if(!list)return;list.replaceChildren();if(!items.length){empty(list,emptyMessage);return;}items.forEach(item=>{const row=document.createElement("article");row.className="fc-finance-row";const copy=document.createElement("span"),title=document.createElement("strong"),meta=document.createElement("small"),amount=document.createElement("strong");title.textContent=mapper.title(item);meta.textContent=mapper.meta(item);amount.textContent=mapper.amount(item);copy.append(title,meta);row.append(copy,amount);list.append(row);});};
        async function loadClosedPeriodArchive(){if(!getContext()?.apiRequest)return;const month=archiveMonthValue(),start=month+"-01",last=new Date(Number(month.slice(0,4)),Number(month.slice(5,7)),0).toLocaleDateString("sv-SE");try{
          const [finance,closedPeriods]=await Promise.all([
            getContext().apiRequest("/api/v2/finance/transactions/archive?limit=200&offset=0"),
            getContext().apiRequest("/api/v2/finance/periods/archive?limit=100&offset=0")
          ]);
          const archiveItems=(finance.items||[])
            .filter(item=>String(item.occurred_at||"").slice(0,10)>=start&&String(item.occurred_at||"").slice(0,10)<=last)
            .map(item=>({...item,archive_type:"transaction"}));
          (closedPeriods.items||[]).filter(item=>String(item.closed_at||"").slice(0,7)===month).forEach(period=>{
            const snapshot=period.close_snapshot||{};
            const distributions=(snapshot.allocations||[]).filter(item=>item.action!=="keep")
              .map(item=>item.source_name+" → "+(item.destination_name||item.action)+" · "+
                Number(item.amount||0).toLocaleString("ru-RU",{minimumFractionDigits:2,maximumFractionDigits:2})+" ₽");
            archiveItems.push({
              archive_type:"period",occurred_at:period.closed_at||period.end_date,
              start_date:period.start_date,end_date:period.end_date,snapshot,
              archive_meta:"Окна: доходы "+String(snapshot.income_start_date||period.start_date)+"–"+String(snapshot.income_end_date||period.start_date)+
                " · расходы "+String(period.start_date)+"–"+String(period.end_date)+
                " · суммы: доходы "+Number(snapshot.income||0).toLocaleString("ru-RU",{minimumFractionDigits:2,maximumFractionDigits:2})+
                " ₽, расходы "+Number(snapshot.expense||0).toLocaleString("ru-RU",{minimumFractionDigits:2,maximumFractionDigits:2})+
                " ₽ · "+(distributions.length?distributions.join("; "):"остатки оставлены в фондах")
            });
          });
          archiveItems.sort((a,b)=>String(b.occurred_at||"").localeCompare(String(a.occurred_at||"")));
          renderArchiveRows($("settings-archive-finance-list"),archiveItems,{
            title:item=>item.archive_type==="period"?"Закрытие периода "+item.start_date+" — "+item.end_date:
              (item.entry_type==="income"?"Доход · ":"Расход · ")+(item.category||"Операция"),
            meta:item=>item.archive_type==="period"?dateLabel(String(item.occurred_at||"").slice(0,10))+" · "+item.archive_meta:
              new Date(item.occurred_at).toLocaleDateString("ru-RU")+(item.comment?" · "+item.comment:""),
            amount:item=>item.archive_type==="period"?"Баланс: "+Number(item.snapshot.balance||0).toLocaleString("ru-RU",{minimumFractionDigits:2,maximumFractionDigits:2})+" ₽":
              Number(item.amount||0).toLocaleString("ru-RU",{minimumFractionDigits:2,maximumFractionDigits:2})+" ₽"
          },"За выбранный месяц закрытых финансовых периодов и операций нет.");
        }catch(error){empty($("settings-archive-finance-list"),"Не удалось загрузить финансовый архив: "+error.message);}
        try{const vehicles=getVehicleCatalog().length?getVehicleCatalog():((await getContext().apiRequest("/api/v2/vehicles")).items||[]),all=[];for(const car of vehicles){const params=new URLSearchParams({limit:"100",offset:"0",date_from:start,date_to:last});const result=await getContext().apiRequest("/api/v2/vehicles/"+car.id+"/logs?"+params.toString());(result.items||[]).forEach(item=>all.push({...item,archiveCarName:car.name||car.make_model||"Автомобиль"}));}all.sort((a,b)=>String(b.event_date||"").localeCompare(String(a.event_date||"")));renderArchiveRows($("settings-archive-auto-list"),all,{title:item=>item.archiveCarName+" · "+(item.title||"Операция"),meta:item=>dateLabel(item.event_date)+" · "+Number(item.mileage||0).toLocaleString("ru-RU")+" км · "+(item.notes||"Автомобильная операция"),amount:item=>Number(item.amount||0).toLocaleString("ru-RU",{minimumFractionDigits:2,maximumFractionDigits:2})+" ₽"},"За выбранный месяц автомобильных расходов нет.");}catch(error){empty($("settings-archive-auto-list"),"Не удалось загрузить архив авто: "+error.message);}}
        window.addEventListener("fc-v2-open-period-archive",()=>{if(!archiveDialog)return;if(archiveMonth&&!archiveMonth.value)archiveMonth.value=new Date().toLocaleDateString("sv-SE").slice(0,7);archiveDialog.showModal();loadClosedPeriodArchive();});
        archiveMonth?.addEventListener("change",loadClosedPeriodArchive);
      
    }
  };
})();
