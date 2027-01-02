(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initTodayWalletActions = ({ apiRequest, getSnapshot, getTodayDate, refresh }) => {
  const showTodayDialog = id => {
    const dialog=document.getElementById(id);
    if(dialog && typeof dialog.showModal==="function") dialog.showModal();
  };
  const setTodayFormError = (id,message="") => {
    const node=document.getElementById(id);if(node){node.textContent=message;node.hidden=!message;}
  };
  const todayFundAccount = name => {
    const funds=[...(getSnapshot()?.shopping_funds?.items||[]),...(getSnapshot()?.vehicle_funds?.items||[])];
    return funds.find(item=>item.name===name);
  };
  let todayVehicles=[];
  const openTodayWalletAction = async action => {
    if(action==="budget"){
      const form=document.getElementById("today-budget-form");
      form?.reset();
      if(form?.elements.income_date)form.elements.income_date.value=getTodayDate();
      if(form?.elements.income_category)form.elements.income_category.value="Зарплата";
      const select=document.getElementById("today-transfer-fund");
      if(select){
        select.replaceChildren();
        const funds=[...(getSnapshot()?.shopping_funds?.items||[]),...(getSnapshot()?.vehicle_funds?.items||[])];
        ["Продукты","Дом и быт"].forEach(name=>{const fund=funds.find(item=>item.name===name);if(fund)select.add(new Option(name,String(fund.id)));});["Бензин","ТО и ремонт"].forEach(name=>{const fund=funds.find(item=>item.name===name);if(fund)select.add(new Option(name,"vehicle:"+name));});
      }
      setTodayBudgetMode("income");setTodayFormError("today-budget-error");showTodayDialog("today-budget-dialog");
    }else if(action==="fuel"){
      setTodayFormError("today-fuel-error");
      const form=document.getElementById("today-fuel-form");form?.reset();
      try{
        const cachedVehicles=getSnapshot()?.vehicles?.items||getSnapshot()?.vehicle?.items||[];
        if(Array.isArray(cachedVehicles)&&cachedVehicles.length){
          todayVehicles=cachedVehicles;
        }else{
          const result=await apiRequest("/api/v2/vehicles");
          todayVehicles=result.items||[];
        }
        const vehicle=todayVehicles[0];
        if(!vehicle)throw new Error("Автомобиль ещё не создан. Откройте «Семья и быт → Автомобиль» и сохраните автомобиль.");
        document.getElementById("today-fuel-price").value=vehicle.fuel_price||"";
        document.getElementById("today-fuel-mileage").value=vehicle.current_mileage??0;
        form.dataset.vehicleId=String(vehicle.id);
        showTodayDialog("today-fuel-dialog");
      }catch(error){setTodayFormError("today-fuel-error",error.message);const note=document.getElementById("dashboard-note");if(note)note.textContent=error.message;}
    }else if(action==="products"||action==="home"){
      const fund=todayFundAccount(action==="products"?"Продукты":"Дом и быт");
      if(!fund){const note=document.getElementById("dashboard-note");if(note)note.textContent="Не удалось загрузить нужный фонд. Обновите данные и попробуйте ещё раз.";return;}
      const id=action==="products"?"today-products":"today-home";
      document.getElementById(id+"-form")?.reset();setTodayFormError(id+"-error");showTodayDialog(id+"-dialog");
    }
  };
  const setTodayBudgetMode = mode => {
    const form=document.getElementById("today-budget-form");if(!form)return;
    form.querySelectorAll("[data-budget-mode]").forEach(button=>button.setAttribute("aria-pressed",String(button.dataset.budgetMode===mode)));
    form.querySelectorAll("[data-budget-panel]").forEach(panel=>{const inactive=panel.dataset.budgetPanel!==mode;panel.hidden=inactive;panel.querySelectorAll("input,select,textarea").forEach(control=>{control.disabled=inactive;});});
  };
  document.querySelectorAll("[data-dialog-close]").forEach(button=>button.addEventListener("click",()=>button.closest("dialog")?.close()));
  document.querySelectorAll("[data-budget-mode]").forEach(button=>button.addEventListener("click",()=>setTodayBudgetMode(button.dataset.budgetMode)));
  document.querySelectorAll("[data-income-category]").forEach(button=>button.addEventListener("click",()=>{const input=document.getElementById("today-income-category");if(input)input.value=button.dataset.incomeCategory;}));
  document.getElementById("today-budget-form")?.addEventListener("submit",async event=>{
    event.preventDefault();const form=event.currentTarget,values=new FormData(form);
    const mode=form.querySelector("[data-budget-mode][aria-pressed=true]")?.dataset.budgetMode||"income";
    const button=form.querySelector('button[type="submit"]');button.disabled=true;setTodayFormError("today-budget-error");
    try{
      if(mode==="transfer"){
        const fundValue=String(values.get("fund_account_id")||""),amount=Number(values.get("transfer_amount"));
        if(!fundValue||!(amount>0))throw new Error("Выберите фонд и укажите сумму.");
        if(fundValue.startsWith("vehicle:")){await apiRequest("/api/v2/vehicles/funds/topup",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({fund_name:fundValue.slice(8),amount})});}
        else{const accountId=Number(fundValue);if(!accountId)throw new Error("Не удалось определить фонд.");await apiRequest("/api/v2/finance/accounts/shopping-funds/"+accountId+"/topup",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action:"add",amount,comment:"Быстрый перевод с главного экрана"})});}
      }else{
        const income=mode==="income",amount=Number(values.get(income?"income_amount":"expense_amount"));
        const category=String(values.get(income?"income_category":"expense_category")||"").trim();
        if(!(amount>0)||!category)throw new Error("Укажите сумму и категорию.");
        const payload={entry_type:income?"income":"expense",category,amount,comment:String(values.get(income?"income_comment":"expense_comment")||""),occurred_on:income?(values.get("income_date")||getTodayDate()):null,is_shared:Boolean(getSnapshot()?.family?.id || getSnapshot()?.workspace?.owner_id)};
        await apiRequest("/api/v2/finance/transactions",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      }
      document.getElementById("today-budget-dialog").close();await refresh();
    }catch(error){setTodayFormError("today-budget-error",error.message);}
    finally{button.disabled=false;}
  });
  const fuelLiters=document.getElementById("today-fuel-liters"),fuelPrice=document.getElementById("today-fuel-price"),fuelAmount=document.getElementById("today-fuel-amount");
  let fuelLastEdited="liters";
  fuelLiters?.addEventListener("input",()=>{const l=Number(fuelLiters.value),a=Number(fuelAmount.value),p=Number(fuelPrice.value);if(fuelLastEdited==="amount"&&l>0&&a>0)fuelPrice.value=(a/l).toFixed(2);else if(l>0&&p>0)fuelAmount.value=(l*p).toFixed(2);fuelLastEdited="liters";});
  fuelPrice?.addEventListener("input",()=>{const l=Number(fuelLiters.value),p=Number(fuelPrice.value);if(l>0&&p>0)fuelAmount.value=(l*p).toFixed(2);fuelLastEdited="price";});
  fuelAmount?.addEventListener("input",()=>{const l=Number(fuelLiters.value),a=Number(fuelAmount.value);if(l>0&&a>0)fuelPrice.value=(a/l).toFixed(2);fuelLastEdited="amount";});
  document.getElementById("today-fuel-form")?.addEventListener("submit",async event=>{
    event.preventDefault();const form=event.currentTarget,values=new FormData(form),button=form.querySelector('button[type="submit"]');
    const vehicleId=Number(form.dataset.vehicleId),amount=Number(values.get("amount")),mileage=Number(values.get("mileage")),liters=Number(values.get("liters"));
    setTodayFormError("today-fuel-error");button.disabled=true;
    try{
      if(!vehicleId||!(amount>0)||!Number.isFinite(mileage))throw new Error("Проверьте сумму и текущий пробег.");
      await apiRequest("/api/v2/vehicles/"+vehicleId+"/logs",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({log_type:"fuel",title:"Заправка",mileage,amount,liters:liters>0?liters:null,event_date:getTodayDate(),notes:fuelPrice.value?"Цена за литр: "+Number(fuelPrice.value).toFixed(2)+" ₽":"",add_to_budget:true,fund_source:"fuel"})});
      document.getElementById("today-fuel-dialog").close();await refresh();
    }catch(error){setTodayFormError("today-fuel-error",error.message);}
    finally{button.disabled=false;}
  });
  const submitFundSpend=async(kind,values)=>{
    const fund=todayFundAccount(kind==="products"?"Продукты":"Дом и быт");
    if(!fund)throw new Error("Фонд недоступен.");
    const amount=Number(values.get("amount")),comment=String(values.get("comment")||"").trim();
    if(!(amount>0)||!comment&&kind==="home")throw new Error("Укажите сумму"+(kind==="home"?" и что купили.":"."));
    await apiRequest("/api/v2/finance/accounts/"+fund.id+"/spend",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action:"subtract",amount,comment:kind==="products"?([String(values.get("store_name")||"").trim(),comment].filter(Boolean).join(" · ")||"Чек"):comment})});
  };
  for(const kind of ["products","home"]){
    document.getElementById("today-"+kind+"-form")?.addEventListener("submit",async event=>{
      event.preventDefault();const form=event.currentTarget,button=form.querySelector('button[type="submit"]');button.disabled=true;setTodayFormError("today-"+kind+"-error");
      try{await submitFundSpend(kind,new FormData(form));document.getElementById("today-"+kind+"-dialog").close();await refresh();}
      catch(error){setTodayFormError("today-"+kind+"-error",error.message);}finally{button.disabled=false;}
    });
  }

    document.querySelectorAll("[data-wallet-action]").forEach(button=>{
    if(button.dataset.walletActionReady==="true")return;
    button.dataset.walletActionReady="true";
    button.addEventListener("click",()=>openTodayWalletAction(button.dataset.walletAction).catch(error=>{
      const note=document.getElementById("dashboard-note");if(note)note.textContent=error.message||"Не удалось открыть операцию.";
    }));
  });
  window.FCV2.openTodayWalletAction = openTodayWalletAction;
  };
})();
