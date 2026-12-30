(() => {
  const $ = (id) => document.getElementById(id);
  const note = (value) => { if ($("dashboard-note")) $("dashboard-note").textContent = value; };
  const empty = (node, value) => { node.replaceChildren(); const p=document.createElement("p"); p.className="fc-list-empty"; p.textContent=value; node.append(p); };
  const dateLabel = (value) => value ? String(value).slice(0,10).split("-").reverse().join(".") : "—";
  function bindTwoStepDelete(button, action) {
    const originalLabel=button.textContent;
    let armed=false,timer=null;
    button.addEventListener("click",async()=>{
      if(!armed){
        armed=true;button.textContent="Точно?";
        clearTimeout(timer);
        timer=setTimeout(()=>{armed=false;if(button.isConnected)button.textContent=originalLabel;},4000);
        return;
      }
      clearTimeout(timer);armed=false;button.disabled=true;
      try{await action();}
      catch(error){note(error.message);}
      finally{if(button.isConnected){button.disabled=false;button.textContent=originalLabel;}}
    });
  }
  function makeField(labelText, name, type, value, attrs={}) {
    const label=document.createElement("label");label.className="fc-form-field";
    const caption=document.createElement("span");caption.textContent=labelText;
    const input=type==="textarea"?document.createElement("textarea"):document.createElement("input");
    if(type!=="textarea")input.type=type;
    input.name=name;input.value=value??"";
    Object.entries(attrs).forEach(([key,val])=>input.setAttribute(key,String(val)));
    label.append(caption,input);return label;
  }
  let ctx=null, dashboardSnapshot=null, rooms=[], courses=[], members=[], roomId=null, courseId=null;
  let workspaceIsGuest=false, canViewFamilyStatus=false;
  let vehicleLogs=[], activeVehicleId=null, vehiclePreviousId=null, vehicleCreating=false, vehicleActiveTab="journal", vehicleLogTotal=0, vehicleLogOffset=0, vehicleLogLimit=20, vehicleCatalog=[], tripSelectedCar=null, tripCustomSelected=false, medicationMemberFilter="", medicationStateFilter="all", medicationCoursesExpanded=false, chatMessageSearch="", chatPollTimer=null, chatPollPending=false;

  function vehicleChoiceModal(message, acceptLabel, declineLabel) {
    return new Promise(resolve => {
      const overlay=document.createElement("div");overlay.className="fc-vehicle-choice-overlay";
      const dialog=document.createElement("section");dialog.className="fc-vehicle-choice-dialog";dialog.setAttribute("role","dialog");dialog.setAttribute("aria-modal","true");dialog.setAttribute("aria-label","Перенос остатка бензина");
      const heading=document.createElement("strong");heading.textContent="Остаток фонда «Бензин»";
      const copy=document.createElement("p");copy.textContent=message;
      const actions=document.createElement("div");actions.className="fc-vehicle-choice-actions";
      const accept=document.createElement("button");accept.type="button";accept.className="fc-primary-button";accept.textContent=acceptLabel;
      const decline=document.createElement("button");decline.type="button";decline.className="fc-small-button";decline.textContent=declineLabel;
      const finish=value=>{overlay.remove();resolve(value);};
      accept.addEventListener("click",()=>finish(true));decline.addEventListener("click",()=>finish(false));
      overlay.addEventListener("click",event=>{if(event.target===overlay)finish(false);});
      dialog.append(heading,copy,actions);actions.append(accept,decline);overlay.append(dialog);document.body.append(overlay);accept.focus();
    });
  }
  async function smartVehicleFundTopup(amount) {
    const funds=await ctx.apiRequest("/api/v2/vehicles/funds");
    const fuel=(funds.items||[]).find(item=>item.name==="Бензин");
    const balance=Math.round(Number(fuel?.balance||0)*100)/100;
    if(balance>0){
      const formatted=balance.toLocaleString("ru-RU",{minimumFractionDigits:2,maximumFractionDigits:2})+" ₽";
      const move=await vehicleChoiceModal("В фонде «Бензин» остался остаток "+formatted+" с прошлого периода. Перенести его в копилку «ТО и ремонт» перед пополнением?", "Перенести в ТО и пополнить", "Оставить в «Бензине»");
      if(move)await ctx.apiRequest("/api/v2/vehicles/funds/rollover-fuel",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});
    }
    return ctx.apiRequest("/api/v2/vehicles/funds/topup",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({fund_name:"Бензин",amount})});
  }
  const plannedTripsRead=()=>{try{return JSON.parse(localStorage.getItem("fc-v2-planned-vehicle-trips")||"[]").filter(item=>item&&item.id);}catch(_){return [];}};
  let plannedVehicleTrips=plannedTripsRead();
  const plannedTripsWrite=()=>{try{localStorage.setItem("fc-v2-planned-vehicle-trips",JSON.stringify(plannedVehicleTrips));}catch(_){note("Не удалось сохранить план поездок на этом устройстве.");}};
  function renderVehicle(data) {
    const summary=$("vehicle-summary"),logs=$("vehicle-log-list"),form=$("vehicle-form");
    const slot=$("vehicle-form-slot"),workspace=$("vehicle-workspace"),card=$("vehicle-card"),editDialog=$("vehicle-edit-details"),editHost=$("vehicle-edit-form-host"),editTitle=$("vehicle-edit-title");
    if(editDialog&&editHost&&form.parentElement!==editHost){editHost.append(form);slot.hidden=true;}
    if(!summary||!logs||!form||!slot||!workspace||!card)return;
    const vehicles=data.vehicles||[],v=data.vehicle;vehicleCatalog=vehicles;
    summary.replaceChildren();summary.hidden=false;summary.removeAttribute("hidden");
    const money=value=>Number(value||0).toLocaleString("ru-RU",{minimumFractionDigits:2,maximumFractionDigits:2})+" ₽";
    const number=value=>Number(value||0).toLocaleString("ru-RU",{maximumFractionDigits:1});
    // Keep the tab selection while refreshing balances or journal rows.
    const tabs=Array.from(workspace.querySelectorAll("[data-vehicle-tab]"));
    const panels={journal:$("vehicle-panel-journal"),monthly:$("vehicle-panel-monthly"),trip:$("vehicle-panel-trip")};
    const activateTab=name=>{
      vehicleActiveTab=name;
      tabs.forEach(button=>{const active=button.dataset.vehicleTab===name;button.classList.toggle("is-active",active);button.setAttribute("aria-selected",String(active));});
      Object.entries(panels).forEach(([key,panel])=>{if(panel)panel.hidden=key!==name;});
    };
    tabs.forEach(button=>{if(!button.dataset.bound){button.addEventListener("click",()=>activateTab(button.dataset.vehicleTab));button.dataset.bound="true";}});
    activateTab(vehicleActiveTab);
    // Fuel and maintenance funds are real finance accounts in the active workspace.
    const fundWrap=$("vehicle-funds"),general=$("vehicle-general-balance");
    const renderFunds=funds=>{
      if(!fundWrap)return;
      const items=funds.items||[];fundWrap.replaceChildren();
      if(general)general.textContent="Общий бюджет: "+money(funds.general_budget_balance);
      const fuel=items.find(item=>item.name==="Бензин"),maintenance=items.find(item=>item.name==="ТО и ремонт");
      [fuel,maintenance].filter(Boolean).forEach(item=>{
        const row=document.createElement("div");row.className="fc-vehicle-fund";row.dataset.fundName=item.name;
        row.setAttribute("role","button");row.tabIndex=0;
        row.setAttribute("aria-label","Управление фондом «"+item.name+"»: "+money(item.balance));
        const name=document.createElement("span");name.textContent=item.name==="Бензин"?"⛽ Бензин":"🔧 ТО и ремонт";
        const balance=document.createElement("strong");balance.textContent=money(item.balance);
        const openFundManage=()=>{
          if(!fundManageDialog||!fundManageForm)return;
          const fundSelect=fundManageForm.elements.fund_name;
          if(fundSelect)fundSelect.value=item.name;
          if(!fundManageDialog.open)fundManageDialog.showModal();
        };
        row.addEventListener("click",openFundManage);
        row.addEventListener("keydown",event=>{
          if(event.key==="Enter"||event.key===" "){event.preventDefault();openFundManage();}
        });
        row.append(name,balance);fundWrap.append(row);
      });
    };
    if(data.vehicleFunds){renderFunds(data.vehicleFunds);}else ctx.apiRequest("/api/v2/vehicles/funds").then(funds=>{
      const fallback=dashboardSnapshot?.vehicle_funds;const hasItems=Array.isArray(funds?.items)&&funds.items.length>0;
      renderFunds(hasItems?funds:(fallback?.items?.length?fallback:funds));
    }).catch(error=>{const fallback=dashboardSnapshot?.vehicle_funds;if(fallback?.items?.length)renderFunds(fallback);else if(fundWrap)empty(fundWrap,"Фонды недоступны: "+error.message);if(general&&!fallback?.items?.length)general.textContent="Общий бюджет: —";});

    if(form.elements.current_mileage&&!form.elements.current_mileage.dataset.oilSync){
      form.elements.current_mileage.addEventListener("input",()=>{
        if(vehicleCreating||!activeVehicleId)form.elements.last_oil_mileage.value=form.elements.current_mileage.value||"0";
      });
      form.elements.current_mileage.dataset.oilSync="true";
    }
    const setFormValues=item=>{
      ["name","make_model","plate","current_mileage","oil_interval","last_oil_mileage","tank_volume","avg_consumption","fuel_price","work_days_per_month","commute_one_way_km","weekend_km_per_month","oil_warn_km","parts_note","osago_expires_on"].forEach(key=>{
        if(form.elements[key])form.elements[key].value=item?.[key]??({name:"",make_model:"",plate:"",current_mileage:0,oil_interval:10000,last_oil_mileage:0,tank_volume:55,avg_consumption:9.5,fuel_price:60,work_days_per_month:15,commute_one_way_km:0,weekend_km_per_month:0,oil_warn_km:1000,parts_note:"",osago_expires_on:""}[key]);
      });
      if(form.elements.is_shared)form.elements.is_shared.checked=Boolean(item?.is_shared);
    };
    const prepareCreate=()=>{
      vehicleFormError("");
      vehiclePreviousId=activeVehicleId;activeVehicleId=null;vehicleCreating=true;setFormValues(null);
      form.querySelector('button[type="submit"]').textContent="Сохранить автомобиль";form.elements.plate.hidden=false;
      ["fuel_price","oil_interval","tank_volume","avg_consumption","last_oil_mileage","work_days_per_month","commute_one_way_km","weekend_km_per_month","oil_warn_km","parts_note","osago_expires_on","is_shared"].forEach(key=>{const el=form.elements[key];if(el)el.closest("label")?.removeAttribute("hidden");});
      if(editTitle)editTitle.textContent="Добавить автомобиль";const deleteAction=editHost?.querySelector(".fc-vehicle-delete");if(deleteAction)deleteAction.hidden=true;
      if(typeof edit?.showModal==="function")edit.showModal();else edit?.setAttribute("open","");form.elements.name.focus();
    };
    const settings=slot.querySelector("details.fc-vehicle-settings")||form.closest("details.fc-vehicle-settings");
    if(!v){
      vehicleCreating=false;
      if(settings)settings.hidden=false;
      slot.hidden=true;workspace.hidden=false;
      setFormValues(null);form.querySelector('button[type="submit"]').textContent="Сохранить автомобиль";
      form.elements.plate.hidden=true;
      ["fuel_price","last_oil_mileage","work_days_per_month","commute_one_way_km","weekend_km_per_month","oil_warn_km","parts_note","osago_expires_on","is_shared"].forEach(key=>{
        const el=form.elements[key];if(el)el.closest("label")?.setAttribute("hidden","");
      });
      if(editTitle)editTitle.textContent="Добавить автомобиль";
      const intro=document.createElement("div");intro.className="fc-vehicle-empty-intro";
      const heading=document.createElement("strong");heading.textContent="Добавьте первый автомобиль";
      const hint=document.createElement("p");hint.textContent="Укажите основные параметры автомобиля. Авто-фонды и калькуляторы доступны уже сейчас.";
      const addFirst=document.createElement("button");addFirst.type="button";addFirst.className="fc-primary-button";addFirst.textContent="Добавить автомобиль";addFirst.addEventListener("click",prepareCreate);
      intro.append(heading,hint,addFirst);summary.append(intro);
      const journalTab=workspace.querySelector('[data-vehicle-tab="journal"]');if(journalTab)journalTab.hidden=true;
      const journalPanel=$("vehicle-panel-journal");if(journalPanel)journalPanel.hidden=true;
      activateTab("monthly");
      empty(logs,"Журнал появится после создания автомобиля.");
      $("vehicle-cost-summary")?.setAttribute("hidden","");
      return;
    }
    vehicleCreating=false;
    const journalTab=workspace.querySelector('[data-vehicle-tab="journal"]');if(journalTab)journalTab.hidden=false;
    if(settings)settings.hidden=true;
    const overview=document.createElement("div");overview.className="fc-vehicle-overview";
    const identity=document.createElement("div");identity.className="fc-vehicle-identity";
    const identityLine=document.createElement("div");identityLine.className="fc-vehicle-identity-line";
    // «Обновить пробег» теперь выполняется в настройках авто; прежний inline /mileage shortcut из шапки намеренно удалён.
    const title=document.createElement("strong");title.className="fc-vehicle-title";title.textContent=v.name||v.make_model||"Автомобиль";
    const left=Number(v.oil_remaining_km??(Number(v.last_oil_mileage)+Number(v.oil_interval)-Number(v.current_mileage)));
    const overdue=Boolean(v.oil_overdue)||left<0,dueSoon=Boolean(v.oil_due_soon)||(!overdue&&left<=Number(v.oil_warn_km??1000));
    const oil=document.createElement("span");oil.className="fc-vehicle-oil"+(overdue?" is-overdue":dueSoon?" is-warning":"");
    oil.textContent=overdue?"Замена масла просрочена на "+Math.abs(left).toLocaleString("ru-RU")+" км":dueSoon?"Скоро замена масла · осталось "+Math.max(0,left).toLocaleString("ru-RU")+" км":"До замены масла · осталось "+Math.max(0,left).toLocaleString("ru-RU")+" км";
    const osago=document.createElement(v.osago_expires_on?"span":"button");
    osago.className="fc-vehicle-osago";
    if(!v.osago_expires_on){osago.type="button";osago.textContent="＋ ОСАГО";osago.classList.add("is-empty","fc-vehicle-osago-action");}
    if(v.osago_expires_on){
      const expiry=new Date(v.osago_expires_on+"T00:00:00");const todayDate=new Date();todayDate.setHours(0,0,0,0);const days=Math.ceil((expiry-todayDate)/86400000);
      osago.textContent=days<0?"ОСАГО: -"+Math.abs(days)+" дн.":"ОСАГО до "+expiry.toLocaleDateString("ru-RU",{day:"2-digit",month:"2-digit"});
      osago.classList.toggle("is-overdue",days<0);osago.classList.toggle("is-warning",days>=0&&days<=30);
    }
    const oilProgress=document.createElement("div");oilProgress.className="fc-vehicle-oil-progress";
    const oilTrack=document.createElement("div");oilTrack.className="fc-vehicle-oil-track";
    const oilFill=document.createElement("span");oilFill.style.width=Math.max(0,Math.min(100,(Number(v.oil_interval||1)-Math.max(0,left))/Number(v.oil_interval||1)*100))+"%";oilTrack.append(oilFill);
    oilProgress.append(oil,oilTrack);

    const actions=document.createElement("div");actions.className="fc-vehicle-overview-actions";
    const edit=editDialog;
    const openVehicleSettings=(focusOsago=false)=>{
      vehicleFormError("");
      vehicleCreating=false;activeVehicleId=Number(v.id);setFormValues(v);
      const deleteAction=editHost?.querySelector(".fc-vehicle-delete");if(deleteAction)deleteAction.hidden=false;
      form.querySelector('button[type="submit"]').textContent="Сохранить изменения";
      if(editTitle)editTitle.textContent="Редактировать автомобиль";
      if(typeof edit?.showModal==="function")edit.showModal();else edit?.setAttribute("open","");
      const target=focusOsago?form.elements.osago_expires_on:form.elements.name;
      target?.focus();
    };
    if(!v.osago_expires_on)osago.addEventListener("click",()=>openVehicleSettings(true));
    const headGear=$("vehicle-head-settings");if(headGear){headGear.hidden=true;headGear.onclick=null;}
    const settingsButton=document.createElement("button");settingsButton.type="button";settingsButton.className="fc-icon-button fc-vehicle-summary-settings";settingsButton.textContent="⚙";settingsButton.setAttribute("aria-label","Настройки автомобиля");settingsButton.title="Настройки автомобиля · Обновить пробег";
    settingsButton.addEventListener("click",()=>{if(!v){prepareCreate();return;}openVehicleSettings(false);});
    setFormValues(v);
    form.elements.plate.hidden=false;
    ["fuel_price","last_oil_mileage","work_days_per_month","commute_one_way_km","weekend_km_per_month","is_shared"].forEach(key=>{
      const el=form.elements[key];if(el)el.closest("label")?.removeAttribute("hidden");
    });
    form.querySelector('button[type="submit"]').textContent="Сохранить изменения";
    // Keep multi-car switching compact: the selected car name remains the left-hand title.
    if(vehicles.length>1){
      const picker=document.createElement("select");picker.className="fc-vehicle-title-picker";picker.setAttribute("aria-label","Выбрать автомобиль");
      vehicles.forEach(item=>{const option=document.createElement("option");option.value=String(item.id);option.textContent=item.name||item.make_model||("Автомобиль "+item.id);picker.append(option);});
      picker.value=String(v.id);picker.addEventListener("change",()=>{activeVehicleId=Number(picker.value);loadAll();});
      identityLine.append(picker);
    }else{identityLine.append(title);}
    const add=document.createElement("button");add.type="button";add.className="fc-text-button fc-vehicle-add-link";add.textContent="＋ Авто";add.title="Добавить автомобиль";add.addEventListener("click",prepareCreate);
    actions.append(add,settingsButton);
    identityLine.append(osago,actions);
    identity.append(identityLine,oilProgress);overview.append(identity);
    summary.append(overview);
    workspace.hidden=false;workspace.removeAttribute("hidden");
    $("vehicle-cost-summary")?.removeAttribute("hidden");


    const monthDialog=$("vehicle-month-dialog"),tripDialog=$("vehicle-trip-dialog");
    const openDialog=(dialog)=>{if(dialog&&!dialog.open)dialog.showModal();};
    $("vehicle-month-open")?.addEventListener("click",()=>openDialog(monthDialog));
    $("vehicle-trip-open")?.addEventListener("click",()=>openDialog(tripDialog));
    document.querySelectorAll("[data-dialog-close]").forEach(button=>{if(!button.dataset.closeBound){button.addEventListener("click",()=>button.closest("dialog")?.close());button.dataset.closeBound="true";}});
    const tripPresetButtons=document.querySelectorAll("#vehicle-trip-dialog [data-trip-distance]");
    tripPresetButtons.forEach(button=>button.addEventListener("click",()=>{const input=$("vehicle-trip-distance");if(input){input.value=button.dataset.tripDistance;input.dispatchEvent(new Event("input",{bubbles:true}));}}));
    // Monthly fuel calculator.
    const monthlyIds=["vehicle-month-days","vehicle-month-commute","vehicle-month-weekend","vehicle-month-consumption","vehicle-month-price"];
    const monthlyValues=[v.work_days_per_month??15,v.commute_one_way_km??0,v.weekend_km_per_month??0,v.avg_consumption??9.5,v.fuel_price??60];
    monthlyIds.forEach((id,index)=>{const el=$(id);if(el)el.value=String(monthlyValues[index]);});
    const calculateMonth=()=>{
      const days=Number($("vehicle-month-days")?.value||0),commute=Number($("vehicle-month-commute")?.value||0),weekend=Number($("vehicle-month-weekend")?.value||0);
      const consumption=Number($("vehicle-month-consumption")?.value||0),price=Number($("vehicle-month-price")?.value||0);
      const distance=days*commute*2+weekend,litres=distance*consumption/100,base=litres*price,total=base*1.1;
      if($("vehicle-month-distance"))$("vehicle-month-distance").textContent=number(distance)+" км";
      if($("vehicle-month-litres"))$("vehicle-month-litres").textContent=number(litres)+" л";
      if($("vehicle-month-base"))$("vehicle-month-base").textContent=money(base);
      if($("vehicle-month-total"))$("vehicle-month-total").textContent=money(total);
      const summary=$("vehicle-month-summary");if(summary)summary.textContent=number(distance)+" км/мес · "+number(litres)+" л · "+money(total)+" с запасом +10%";
      return {days,commute,weekend,consumption,price,distance,litres,base,total};
    };
    const monthCarSelect=$("vehicle-month-car-select");if(monthCarSelect){const prior=monthCarSelect.value;monthCarSelect.replaceChildren();vehicles.forEach(car=>monthCarSelect.append(new Option(car.name||car.make_model||("Автомобиль "+car.id),String(car.id))));monthCarSelect.value=vehicles.some(car=>String(car.id)===prior)?prior:String(activeVehicleId||"");if(!monthCarSelect.dataset.bound){monthCarSelect.addEventListener("change",()=>{const car=vehicleCatalog.find(item=>String(item.id)===monthCarSelect.value);if(!car)return;const vals=[car.work_days_per_month??15,car.commute_one_way_km??0,car.weekend_km_per_month??0,car.avg_consumption??9.5,car.fuel_price??60];monthlyIds.forEach((id,index)=>{if($(id))$(id).value=String(vals[index]);});calculateMonth();});monthCarSelect.dataset.bound="true";}}
    monthlyIds.forEach(id=>{const el=$(id);if(el&&!el.dataset.bound){el.addEventListener("input",calculateMonth);el.dataset.bound="true";}});
    calculateMonth();
    const saveMonth=$("vehicle-month-save-topup");
    if(saveMonth){
      saveMonth.hidden=!activeVehicleId;
      saveMonth.disabled=!activeVehicleId;
    }
    if(saveMonth&&!saveMonth.dataset.bound){
      saveMonth.addEventListener("click",async()=>{
        if(!activeVehicleId){note("Сначала добавьте автомобиль, чтобы сохранить параметры и пополнить фонд.");return;}
        const calc=calculateMonth();
        if(!Number.isFinite(calc.total)||calc.total<=0){note("Заполните параметры месячного пробега и расхода.");return;}
        const button=saveMonth;button.disabled=true;
        try{
          const targetVehicleId=Number($("vehicle-month-car-select")?.value||activeVehicleId);const chosenVehicle=vehicleCatalog.find(item=>Number(item.id)===targetVehicleId)||v;const values=Object.fromEntries(new FormData(form));
          const defaults={oil_interval:10000,tank_volume:55,avg_consumption:9.5,fuel_price:60,oil_warn_km:1000};
          Object.entries(defaults).forEach(([key,value])=>{const raw=String(values[key]??"").trim();values[key]=raw&&Number(raw)!==0?Number(raw):value;});
          ["current_mileage","last_oil_mileage","work_days_per_month","commute_one_way_km","weekend_km_per_month"].forEach(key=>values[key]=Number(String(values[key]??"").trim()||0));
          values.name=chosenVehicle.name;values.make_model=chosenVehicle.make_model||"";values.current_mileage=Number(chosenVehicle.current_mileage||0);values.last_oil_mileage=Number(chosenVehicle.last_oil_mileage||0);values.oil_interval=Number(chosenVehicle.oil_interval||10000);values.tank_volume=Number(chosenVehicle.tank_volume||55);values.oil_warn_km=Number(chosenVehicle.oil_warn_km||1000);values.plate=chosenVehicle.plate||"";values.osago_expires_on=chosenVehicle.osago_expires_on||null;values.parts_note=chosenVehicle.parts_note||"";values.is_shared=Boolean(chosenVehicle.is_shared);values.work_days_per_month=calc.days;values.commute_one_way_km=calc.commute;values.weekend_km_per_month=calc.weekend;values.avg_consumption=calc.consumption;values.fuel_price=calc.price;
          await ctx.apiRequest("/api/v2/vehicles/"+targetVehicleId,{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify(values)});
          await smartVehicleFundTopup(Number(calc.total.toFixed(2)));
          await loadAll();await ctx.refresh?.();note("Параметры сохранены, фонд «Бензин» пополнен на "+money(calc.total)+".");
        }catch(error){note(error.message);}
        finally{button.disabled=false;}
      });
      saveMonth.dataset.bound="true";
    }

    // Long-distance trip calculator with a protected 15% tank reserve.
    const tripDefaults={"vehicle-trip-distance":710,"vehicle-trip-tank":v.tank_volume??55,"vehicle-trip-level":100,"vehicle-trip-consumption":v.avg_consumption??9.5,"vehicle-trip-price":v.fuel_price??60};
    Object.entries(tripDefaults).forEach(([id,value])=>{const el=$(id);if(el&&(!el.dataset.userEdited||id!=="vehicle-trip-distance"))el.value=String(value);});
    const calculateTrip=()=>{
      const distance=Math.max(0,Number($("vehicle-trip-distance")?.value||0)),tank=Math.max(0,Number($("vehicle-trip-tank")?.value||0));
      const level=Math.min(100,Math.max(0,Number($("vehicle-trip-level")?.value||0))),consumption=Math.max(0,Number($("vehicle-trip-consumption")?.value||0));
      const price=Math.max(0,Number($("vehicle-trip-price")?.value||0)),reserveLitres=tank*.15;
      const currentLitres=tank*level/100,usableCurrent=Math.max(0,currentLitres-reserveLitres);
      const initialRange=consumption>0?usableCurrent/consumption*100:0;
      const fullRange=consumption>0?tank*.85/consumption*100:0;
      const target=$("vehicle-trip-stops");
      if(!Number.isFinite(distance)||!Number.isFinite(tank)||!Number.isFinite(consumption)||!Number.isFinite(price)||distance<=0||tank<=0||consumption<=0||price<=0){
        ["vehicle-trip-litres","vehicle-trip-cost","vehicle-trip-range"].forEach(id=>{if($(id))$(id).textContent="—";});
        if(target)target.textContent="Укажите расстояние, объём бака, расход и цену топлива.";
        return null;
      }
      const physicalLitres=distance*consumption/100,requiredLitres=physicalLitres*1.1,totalCost=requiredLitres*price;
      if($("vehicle-trip-litres"))$("vehicle-trip-litres").textContent=number(requiredLitres)+" л";
      if($("vehicle-trip-cost"))$("vehicle-trip-cost").textContent=money(totalCost);
      if($("vehicle-trip-range"))$("vehicle-trip-range").textContent=number(initialRange)+" км";
      const stops=[];
      if(distance>initialRange&&fullRange>0){
        let at=initialRange,index=1;
        while(at<distance&&index<=100){
          const remaining=Math.max(0,distance-at),fuelToAdd=Math.min(tank*.85,remaining*consumption/100*1.1);
          stops.push({km:Math.round(at),litres:fuelToAdd});at+=fullRange;index+=1;
        }
      }
      if(target){
        target.replaceChildren();
        const intro=document.createElement("strong");intro.textContent=stops.length?stops.length+" дозаправок · план остановок":"Остановки на АЗС не требуются";
        target.append(intro);
        if(stops.length){
          const list=document.createElement("ol");
          stops.forEach((stop,index)=>{const li=document.createElement("li");li.textContent=(index+1)+"-я заправка "+(stop.km===0?"перед выездом":"примерно на "+number(stop.km)+" км пути")+" · долить "+number(stop.litres)+" л";list.append(li);});
          target.append(list);
        }else{
          const hint=document.createElement("p");hint.textContent="Доступный запас хода на текущем топливе покрывает маршрут с резервом 15% бака.";target.append(hint);
        }
      }
      return {distance,tank,level,consumption,price,requiredLitres,totalCost,initialRange,stops};
    };
    ["vehicle-trip-distance","vehicle-trip-tank","vehicle-trip-level","vehicle-trip-consumption","vehicle-trip-price"].forEach(id=>{
      const el=$(id);if(el&&!el.dataset.bound){el.addEventListener("input",()=>{el.dataset.userEdited="true";calculateTrip();});el.dataset.bound="true";}
    });
    workspace.querySelectorAll("[data-trip-distance]").forEach(button=>{if(!button.dataset.bound){button.addEventListener("click",()=>{$("vehicle-trip-distance").value=button.dataset.tripDistance;$("vehicle-trip-distance").dataset.userEdited="true";calculateTrip();});button.dataset.bound="true";}});
    calculateTrip();

    // Persistent trip planner: saved locally, sorted chronologically, with remove action.
    const tripsList=$("vehicle-trip-planned-list");
    const renderPlannedTrips=()=>{if(!tripsList)return;tripsList.replaceChildren();plannedVehicleTrips.sort((a,b)=>String(a.date).localeCompare(String(b.date)));plannedVehicleTrips.forEach(item=>{const row=document.createElement("article");row.className="fc-vehicle-planned-trip";const copy=document.createElement("div"),title=document.createElement("strong"),meta=document.createElement("small");title.textContent=item.route||"Поездка";meta.textContent=dateLabel(item.date)+" · "+number(item.distance)+" км · "+number(item.litres)+" л · "+money(item.cost)+" · "+(item.carName||"Другое авто");copy.append(title,meta);const remove=document.createElement("button");remove.type="button";remove.className="fc-text-button";remove.textContent="Удалить";bindTwoStepDelete(remove,()=>{plannedVehicleTrips=plannedVehicleTrips.filter(x=>x.id!==item.id);plannedTripsWrite();renderPlannedTrips();});row.append(copy,remove);tripsList.append(row);});if(!plannedVehicleTrips.length)empty(tripsList,"Запланированных поездок пока нет.");};
    renderPlannedTrips();
    if($("vehicle-trip-open")&&!$("vehicle-trip-open").dataset.plannerBound){$("vehicle-trip-open").addEventListener("click",()=>{tripSelectedCar=null;tripCustomSelected=false;$("vehicle-trip-step1").hidden=false;$("vehicle-trip-step2").hidden=true;$("vehicle-trip-custom-car").hidden=true;$("vehicle-trip-new-car-name-wrap").hidden=true;$("vehicle-trip-save-new-car").checked=false;$("vehicle-trip-date").value=new Date().toLocaleDateString("sv-SE");$("vehicle-trip-route-name").value="";if(tripDialog&&!tripDialog.open)tripDialog.showModal();});$("vehicle-trip-open").dataset.plannerBound="true";}
    const tripOptions=$("vehicle-trip-car-options");if(tripOptions){tripOptions.replaceChildren();vehicles.forEach(car=>{const button=document.createElement("button");button.type="button";button.className="fc-small-button";button.textContent=(car.name||car.make_model||"Автомобиль")+" · бак "+number(car.tank_volume||55)+" л · "+number(car.avg_consumption||9.5)+" л/100 км · "+money(car.fuel_price||60)+"/л";button.addEventListener("click",()=>{tripSelectedCar=car;tripCustomSelected=false;$("vehicle-trip-tank").value=String(car.tank_volume||55);$("vehicle-trip-consumption").value=String(car.avg_consumption||9.5);$("vehicle-trip-price").value=String(car.fuel_price||60);$("vehicle-trip-step1").hidden=true;$("vehicle-trip-step2").hidden=false;calculateTrip();});tripOptions.append(button);});if(!vehicles.length)empty(tripOptions,"Сохранённых автомобилей пока нет. Выберите «Другое авто».");}
    if($("vehicle-trip-other-car")&&!$("vehicle-trip-other-car").dataset.bound){$("vehicle-trip-other-car").addEventListener("click",()=>{$("vehicle-trip-custom-car").hidden=false;});$("vehicle-trip-save-new-car").addEventListener("change",()=>{$("vehicle-trip-new-car-name-wrap").hidden=!$("vehicle-trip-save-new-car").checked;});$("vehicle-trip-custom-continue").addEventListener("click",()=>{tripSelectedCar=null;tripCustomSelected=true;$("vehicle-trip-tank").value=$("vehicle-trip-custom-tank").value;$("vehicle-trip-consumption").value=$("vehicle-trip-custom-consumption").value;$("vehicle-trip-price").value=$("vehicle-trip-custom-price").value;$("vehicle-trip-step1").hidden=true;$("vehicle-trip-step2").hidden=false;calculateTrip();});$("vehicle-trip-other-car").dataset.bound="true";}
    document.querySelectorAll("#vehicle-trip-dialog [data-trip-distance]").forEach(button=>{if(!button.dataset.routeBound){button.addEventListener("click",()=>{$("vehicle-trip-distance").value=button.dataset.tripDistance;$("vehicle-trip-route-name").value=button.dataset.tripRoute||button.textContent.split("·")[0].trim();calculateTrip();});button.dataset.routeBound="true";}});
    if($("vehicle-trip-save")&&!$("vehicle-trip-save").dataset.bound){$("vehicle-trip-save").addEventListener("click",async()=>{const calc=calculateTrip(),date=$("vehicle-trip-date").value,route=$("vehicle-trip-route-name").value.trim(),distance=Number($("vehicle-trip-distance").value);if(!calc||!date||!route||distance<=0){note("Укажите маршрут, расстояние и дату поездки.");return;}let carName=tripSelectedCar?.name||tripSelectedCar?.make_model||"Другое авто";if(tripCustomSelected&&$("vehicle-trip-save-new-car").checked){const name=$("vehicle-trip-new-car-name").value.trim();if(!name){note("Введите название нового автомобиля.");return;}const newCar={name,make_model:"",current_mileage:0,last_oil_mileage:0,oil_interval:10000,tank_volume:Number($("vehicle-trip-tank").value),avg_consumption:Number($("vehicle-trip-consumption").value),fuel_price:Number($("vehicle-trip-price").value),oil_warn_km:1000,work_days_per_month:15,commute_one_way_km:0,weekend_km_per_month:0,plate:"",osago_expires_on:null,parts_note:"",is_shared:false};try{const created=await ctx.apiRequest("/api/v2/vehicles",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(newCar)});carName=created.name||name;await refreshVehicleData(true);}catch(error){note("Не удалось сохранить автомобиль: "+error.message);return;}}plannedVehicleTrips.push({id:"trip-"+Date.now()+"-"+Math.random().toString(36).slice(2,8),date,route,distance,litres:calc.requiredLitres,cost:calc.totalCost,carName});plannedTripsWrite();renderPlannedTrips();tripDialog?.close();note("Поездка сохранена в план.");});$("vehicle-trip-save").dataset.bound="true";}
    const spendDialog=$("vehicle-month-spend-dialog");if($("vehicle-month-spend-open")&&!$("vehicle-month-spend-open").dataset.bound){$("vehicle-month-spend-open").addEventListener("click",()=>{const month=new Date().toLocaleDateString("sv-SE").slice(0,7);$("vehicle-log-from").value=month+"-01";$("vehicle-log-to").value=new Date().toLocaleDateString("sv-SE");$("vehicle-log-filter").value="all";vehicleLogOffset=0;loadVehicleLogPage();if(spendDialog&&!spendDialog.open)spendDialog.showModal();});$("vehicle-month-spend-open").dataset.bound="true";}
    // Record entry: choose which account pays for the expense.
    const logForm=$("vehicle-log-form"),logDialog=$("vehicle-log-dialog");
    if(logForm){
      if(logForm.elements.event_date&&!logForm.elements.event_date.value)logForm.elements.event_date.value=new Date().toLocaleDateString("sv-SE");
      if(logForm.elements.mileage&&!logForm.elements.mileage.value)logForm.elements.mileage.value=String(v.current_mileage);
      const titlePlaceholders={fuel:"АЗС или вид топлива",service:"Замена масла и фильтров",repair:"Что отремонтировано",insurance:"Название полиса или страховой",other:"Название операции"};
      const syncLogType=()=>{
        const type=logForm.elements.log_type.value;
        logForm.elements.fund_source.value=type==="fuel"?"fuel":["service","repair","insurance"].includes(type)?"maintenance":"general";
        const litersField=$("vehicle-liters-field");if(litersField)litersField.hidden=type!=="fuel";
        logForm.elements.title.placeholder=titlePlaceholders[type]||"Название операции";
      };
      syncLogType();
      if(!logForm.dataset.typeBound){logForm.elements.log_type.addEventListener("change",syncLogType);logForm.dataset.typeBound="true";}
      const openLog=$("vehicle-add-log-open");if(openLog&&!openLog.dataset.bound){openLog.addEventListener("click",()=>{const currentVehicle=vehicleCatalog.find(item=>Number(item.id)===Number(activeVehicleId));logForm.elements.mileage.value=String(currentVehicle?.current_mileage??v.current_mileage);if(logForm.elements.event_date&&!logForm.elements.event_date.value)logForm.elements.event_date.value=new Date().toLocaleDateString("sv-SE");logDialog?.showModal();});openLog.dataset.bound="true";}
    }

    // Maintenance rules and completion editor.
    const maintenanceList=$("vehicle-maintenance-list"),maintenanceEditor=$("vehicle-maintenance-editor"),maintenanceDialog=$("vehicle-maintenance-dialog"),addRule=$("vehicle-add-maintenance");
    const openMaintenanceEditor=rule=>{
      if(!maintenanceEditor)return;
      maintenanceEditor.replaceChildren();
      const editor=document.createElement("form");editor.className="fc-inline-form";
      const nameField=makeField("Название работы","item_name","text",rule?.item_name||"",{maxlength:160,required:true});
      const kmField=makeField("Интервал, км","interval_km","number",rule?.interval_km??"",{min:1000,max:500000,step:1});
      const monthField=makeField("Интервал, месяцев","interval_months","number",rule?.interval_months??"",{min:1,max:120,step:1});
      const notesField=makeField("Заметка","notes","textarea",rule?.notes||"",{maxlength:1000,rows:2});
      const actions=document.createElement("div");actions.className="fc-inline-form-actions";
      const save=document.createElement("button");save.type="submit";save.className="fc-small-button";save.textContent="Сохранить";
      const cancel=document.createElement("button");cancel.type="button";cancel.className="fc-text-button";cancel.textContent="Отмена";cancel.addEventListener("click",()=>{maintenanceDialog?.close();maintenanceEditor.replaceChildren();});
      actions.append(save,cancel);editor.append(nameField,kmField,monthField,notesField,actions);
      editor.addEventListener("submit",async event=>{
        event.preventDefault();const fd=new FormData(editor),item_name=String(fd.get("item_name")||"").trim();
        const km=String(fd.get("interval_km")||"").trim(),months=String(fd.get("interval_months")||"").trim();
        const interval_km=km?Number(km):null,interval_months=months?Number(months):null;
        if(!item_name||item_name.length>160||(interval_km!==null&&(!Number.isInteger(interval_km)||interval_km<1000||interval_km>500000))||
          (interval_months!==null&&(!Number.isInteger(interval_months)||interval_months<1||interval_months>120))||(interval_km===null&&interval_months===null)){
          note("Проверьте название и интервал обслуживания.");return;
        }
        save.disabled=true;
        const payload={item_name,interval_km,interval_months,notes:String(fd.get("notes")||"").slice(0,1000),
          is_active:rule?.is_active??true,last_service_mileage:rule?.last_service_mileage??null,last_service_date:rule?.last_service_date??null};
        try{
          const url="/api/v2/vehicles/"+v.id+"/maintenance"+(rule?"/"+rule.id:"");
          await ctx.apiRequest(url,{method:rule?"PATCH":"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
          maintenanceDialog?.close();maintenanceEditor.replaceChildren();await loadAll();note(rule?"Регламент обновлён.":"Регламент добавлен.");
        }catch(error){note(error.message);save.disabled=false;}
      });
      const presets=document.createElement("div");presets.className="fc-vehicle-maintenance-presets";
      const presetList=[{label:"Масло · 8 000 км / 12 мес",legacyLabel:"Масло и фильтры (8 000 км / 12 мес)",name:"Масло и фильтры",km:8000,months:12},{label:"Резина · 6 мес",legacyLabel:"Смена резины (6 мес)",name:"Смена резины",km:null,months:6},{label:"Колодки · 30 000 км",legacyLabel:"Тормозные колодки (30 000 км)",name:"Тормозные колодки",km:30000,months:null}];
      presetList.forEach(p=>{const button=document.createElement("button");button.type="button";button.className="fc-text-button";button.textContent=p.label;if(p.legacyLabel)button.title=p.legacyLabel;button.addEventListener("click",()=>{nameField.querySelector("input").value=p.name;kmField.querySelector("input").value=p.km??"";monthField.querySelector("input").value=p.months??"";});presets.append(button);});
      maintenanceEditor.append(presets,editor);maintenanceDialog?.showModal();nameField.querySelector("input").focus();
    };
    if(addRule)addRule.onclick=()=>openMaintenanceEditor(null);
    if(maintenanceList){
      empty(maintenanceList,"Загружаем регламент ТО…");
      ctx.apiRequest("/api/v2/vehicles/"+v.id+"/maintenance").then(result=>{
        if(!maintenanceList.isConnected||Number(activeVehicleId)!==Number(v.id))return;
        maintenanceList.replaceChildren();
        const activeDue=(result.items||[]).filter(rule=>rule.is_active&&(rule.overdue||(rule.remaining_km!==null&&Number(rule.remaining_km)<=Number(v.oil_warn_km??1000))));
        const oilRemaining=Number(v.oil_remaining_km??(Number(v.last_oil_mileage)+Number(v.oil_interval)-Number(v.current_mileage)));
        const dueCandidates=[...activeDue.map(rule=>rule.remaining_km===null?oilRemaining:Number(rule.remaining_km)),oilRemaining];
        const dueKm=Math.min(...dueCandidates),hasOverdueRule=activeDue.some(rule=>rule.overdue);

        const priorBanner=$("vehicle-maintenance-warning");if(priorBanner)priorBanner.remove();
        if(dueKm<=Number(v.oil_warn_km??1000)||hasOverdueRule){
          const banner=document.createElement("section");banner.id="vehicle-maintenance-warning";banner.className="fc-vehicle-maintenance-warning"+(dueKm<0?" is-overdue":"");
          const headline=document.createElement("strong");headline.textContent="До ТО осталось "+(dueKm<0?"просрочено на "+Math.abs(dueKm).toLocaleString("ru-RU"):dueKm.toLocaleString("ru-RU"))+" км — пора купить расходники";
          const noteText=document.createElement("p");noteText.textContent=String(v.parts_note||"").trim()||"Добавьте памятку по расходникам в настройках автомобиля.";
          const shopping=document.createElement("button");shopping.type="button";shopping.className="fc-small-button";shopping.textContent="В список покупок";shopping.addEventListener("click",async()=>{const lines=String(v.parts_note||"").split(/[\\n,;]+/).map(x=>x.trim()).filter(Boolean);if(!lines.length){note("Сначала заполните памятку по расходникам.");return;}try{await navigator.clipboard.writeText(lines.join("\\n"));note("Список расходников скопирован — вставьте его в покупки.");}catch(error){note("Не удалось скопировать список. Разрешите доступ к буферу обмена.");}});
          banner.append(headline,noteText,shopping);maintenanceList.before(banner);
        }
(result.items||[]).forEach(rule=>{
          const row=document.createElement("article");row.className="fc-vehicle-maintenance-row";
          const copy=document.createElement("div"),name=document.createElement("strong"),meta=document.createElement("small");
          name.textContent=rule.item_name;
          const due=[];
          if(rule.remaining_km!==null)due.push(rule.remaining_km<0?"просрочено на "+Math.abs(rule.remaining_km)+" км":"через "+rule.remaining_km+" км");
          if(rule.remaining_days!==null)due.push(rule.remaining_days<0?"просрочено на "+Math.abs(rule.remaining_days)+" дн.":"через "+rule.remaining_days+" дн.");
          meta.textContent=(rule.is_active?(rule.overdue?"Просрочено":rule.due_soon?"Скоро":"В норме"):"Отключено")+" · "+due.join(" / ")+(rule.notes?" · "+rule.notes:"");
          copy.append(name,meta);row.append(copy);
          const complete=document.createElement("button");complete.type="button";complete.className="fc-small-button";complete.textContent="Отметить ТО";complete.disabled=!rule.is_active;
          const completion=document.createElement("div");completion.className="fc-vehicle-completion-editor";
          complete.addEventListener("click",()=>{
            completion.replaceChildren();
            const editor=document.createElement("form");editor.className="fc-inline-form";
            const mileageField=makeField("Пробег, км","mileage","number",String(v.current_mileage),{min:v.current_mileage,max:2000000,required:true});
            const dateField=makeField("Дата","serviced_on","date",new Date().toLocaleDateString("sv-SE"),{max:new Date().toLocaleDateString("sv-SE"),required:true});
            const amountField=makeField("Стоимость, ₽","amount","number","0",{min:0,max:100000000,step:"0.01"});
            const sourceField=document.createElement("label");sourceField.className="fc-form-field";
            const sourceCaption=document.createElement("span");sourceCaption.textContent="Источник списания";
            const source=document.createElement("select");source.name="fund_source";
            source.append(new Option("Фонд «ТО и ремонт»","maintenance"),new Option("Общий бюджет","general"));
            sourceField.append(sourceCaption,source);
            const budgetLabel=document.createElement("label");budgetLabel.className="fc-inline-checkbox";
            const budget=document.createElement("input");budget.type="checkbox";budget.checked=false;
            const textNode=document.createElement("span");textNode.textContent="Учесть расход в бюджете";budgetLabel.append(budget,textNode);
            const actions=document.createElement("div");actions.className="fc-inline-form-actions";
            const save=document.createElement("button");save.type="submit";save.className="fc-small-button";save.textContent="Подтвердить";
            const cancel=document.createElement("button");cancel.type="button";cancel.className="fc-text-button";cancel.textContent="Отмена";cancel.addEventListener("click",()=>completion.replaceChildren());
            actions.append(save,cancel);editor.append(mileageField,dateField,amountField,sourceField,budgetLabel,actions);
            editor.addEventListener("submit",async event=>{
              event.preventDefault();const fd=new FormData(editor),mileage=Number(fd.get("mileage")),amount=Number(fd.get("amount")||0),serviced_on=String(fd.get("serviced_on")||"");
              if(!Number.isInteger(mileage)||mileage<Number(v.current_mileage)||mileage>2000000||!serviced_on||serviced_on>new Date().toLocaleDateString("sv-SE")||amount<0||Math.round(amount*100)!==amount*100){note("Проверьте пробег, дату и стоимость обслуживания.");return;}
              if(budget.checked&&amount<=0){note("Для учёта расхода укажите стоимость больше нуля.");return;}
              save.disabled=true;
              try{
                await ctx.apiRequest("/api/v2/vehicles/"+v.id+"/maintenance/"+rule.id+"/complete",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({serviced_on,mileage,amount,add_to_budget:budget.checked,fund_source:String(fd.get("fund_source")||"maintenance")})});
                completion.replaceChildren();await loadAll();note("Обслуживание отмечено.");
              }catch(error){note(error.message);save.disabled=false;}
            });
            completion.append(editor);mileageField.querySelector("input").focus();
          });
          row.append(complete,completion);
          const editButton=document.createElement("button");editButton.type="button";editButton.className="fc-text-button";editButton.textContent="Изменить";editButton.addEventListener("click",()=>openMaintenanceEditor(rule));
          const removeButton=document.createElement("button");removeButton.type="button";removeButton.className="fc-text-button";removeButton.textContent="Удалить";
          bindTwoStepDelete(removeButton,async()=>{await ctx.apiRequest("/api/v2/vehicles/"+v.id+"/maintenance/"+rule.id,{method:"DELETE"});await loadAll();note("Регламент удалён.");});
          row.append(editButton,removeButton);maintenanceList.append(row);
        });
        if(!result.items?.length)empty(maintenanceList,"Регламентов пока нет.");
      }).catch(error=>empty(maintenanceList,"Не удалось загрузить регламент: "+error.message));
    }

    // Filters remain tucked away until explicitly opened.
    const logFilter=$("vehicle-log-filter");
    if(logFilter&&!logFilter.dataset.initialized){logFilter.addEventListener("change",()=>{vehicleLogOffset=0;loadVehicleLogPage();});logFilter.dataset.initialized="true";}
    const pageSize=$("vehicle-log-page-size");
    if(pageSize&&!pageSize.dataset.initialized){pageSize.value=String(vehicleLogLimit);pageSize.addEventListener("change",()=>{const next=Number(pageSize.value);if(![20,50,100].includes(next))return;vehicleLogLimit=next;vehicleLogOffset=0;loadVehicleLogPage();});pageSize.dataset.initialized="true";}
    ["vehicle-log-from","vehicle-log-to"].forEach(id=>{const control=$(id);if(control&&!control.dataset.initialized){control.addEventListener("change",()=>{vehicleLogOffset=0;loadVehicleLogPage();});control.dataset.initialized="true";}});
    ["vehicle-log-prev","vehicle-log-next"].forEach(id=>{const control=$(id);if(control&&!control.dataset.initialized){control.addEventListener("click",()=>{vehicleLogOffset=Math.max(0,vehicleLogOffset+(id==="vehicle-log-next"?vehicleLogLimit:-vehicleLogLimit));loadVehicleLogPage();});control.dataset.initialized="true";}});
    renderVehicleLogs();
    renderVehicleRecentLogs();
    const costSummary=$("vehicle-cost-summary");if(costSummary)costSummary.textContent="Загружаю сводку расходов…";
    const monthKey=new Date().toLocaleDateString("sv-SE").slice(0,7);
    ctx.apiRequest("/api/v2/vehicles/"+v.id+"/logs/summary?date_from="+monthKey+"-01&date_to="+new Date().toLocaleDateString("sv-SE"))
      .then(result=>{
        if(!costSummary||Number(activeVehicleId)!==Number(v.id))return;
        const labels={fuel:"Топливо",service:"ТО",repair:"Ремонт",insurance:"Страхование",other:"Прочее"};
        const byType=Object.entries(result.by_type||{}).map(([type,value])=>(labels[type]||type)+": "+Number(value.count||0)+" · "+money(value.amount)).join(" / ");
        const serviceRows=vehicleLogs.filter(item=>item.log_type==="service").sort((a,b)=>String(b.event_date||"").localeCompare(String(a.event_date||""))||Number(b.mileage||0)-Number(a.mileage||0));
        const lastService=serviceRows[0],yearAgo=new Date();yearAgo.setDate(yearAgo.getDate()-365);
        const serviceSpend=vehicleLogs.filter(item=>["service","repair"].includes(item.log_type)&&String(item.event_date||"")>=yearAgo.toLocaleDateString("sv-SE")).reduce((sum,item)=>sum+Number(item.amount||0),0);
        const serviceLabel=lastService?"Последнее ТО: "+dateLabel(lastService.event_date)+" · "+Number(lastService.mileage).toLocaleString("ru-RU")+" км":"Последнее ТО: нет записей";
        const costPer=result.cost_per_100km==null?"стоимость на 100 км: недостаточно данных":"стоимость на 100 км: "+money(result.cost_per_100km)+" ("+Number(result.mileage_delta_km||0).toLocaleString("ru-RU")+" км)";
        const costPerKm=result.cost_per_km==null?"стоимость 1 км: недостаточно данных":"стоимость 1 км: "+money(result.cost_per_km)+"/км";
        costSummary.title="Учтено в бюджете: "+money(result.budgeted_amount)+" · Записей: "+Number(result.total_count||0)+" · ТО и ремонт за 12 месяцев: "+money(serviceSpend);const spendLabel=$("vehicle-month-spend-label");if(spendLabel){const count=Math.abs(Number(result.total_count||0)),lastTwo=count%100,last=count%10,word=lastTwo>=11&&lastTwo<=14?"записей":last===1?"запись":last>=2&&last<=4?"записи":"записей";spendLabel.textContent="Траты за текущий месяц: "+money(result.total_amount)+" ("+count+" "+word+")";}if(Number(result.total_count||0)===0){costSummary.hidden=true;costSummary.textContent="";}else{costSummary.hidden=false;costSummary.textContent="За месяц: "+money(result.total_amount)+" · 1 км: "+(result.cost_per_km==null?"—":money(result.cost_per_km));}
      }).catch(error=>{if(costSummary)costSummary.textContent="Не удалось загрузить сводку: "+error.message;});
  }

  async function refreshVehicleData(refreshLogs=false) {
    if(!ctx?.apiRequest)return;
    const [vehicleData,fundData]=await Promise.all([ctx.apiRequest("/api/v2/vehicles"),ctx.apiRequest("/api/v2/vehicles/funds")]);
    const vehicles=vehicleData.items||[];
    if(!vehicles.some(item=>Number(item.id)===Number(activeVehicleId)))activeVehicleId=vehicles[0]?.id??null;
    const selected=vehicles.find(item=>Number(item.id)===Number(activeVehicleId))||null;
    if(refreshLogs){const params=new URLSearchParams({limit:String(vehicleLogLimit),offset:"0"});const logs=selected?await ctx.apiRequest("/api/v2/vehicles/"+selected.id+"/logs?"+params.toString()):{items:[],total:0};vehicleLogs=logs.items||[];vehicleLogTotal=Number(logs.total||0);vehicleLogOffset=0;}
    renderVehicle({vehicle:selected,logs:vehicleLogs,logTotal:vehicleLogTotal,vehicles,vehicleFunds:fundData});
  }

  function renderVehicleRecentLogs(){
    const host=$("vehicle-recent-logs-list");if(!host)return;host.replaceChildren();
    const labels={fuel:"Заправка",service:"ТО",repair:"Ремонт",insurance:"Страховка",other:"Другое"};
    const sources={fuel:"Бензин",maintenance:"ТО и ремонт",general:"Общий бюджет"};
    const latest=[...vehicleLogs].sort((a,b)=>String(b.event_date||"").localeCompare(String(a.event_date||""))||Number(b.id||0)-Number(a.id||0)).slice(0,3);
    latest.forEach(item=>{
      const row=document.createElement("article");row.className="fc-vehicle-recent-log";
      const copy=document.createElement("div");copy.className="fc-vehicle-recent-log-copy";
      const title=document.createElement("strong"),meta=document.createElement("small");
      const type=labels[item.log_type]||"Запись",rawTitle=String(item.title||"").trim();
      title.textContent=rawTitle.toLocaleLowerCase("ru-RU")===type.toLocaleLowerCase("ru-RU")?type:(rawTitle||type);
      meta.textContent=[dateLabel(item.event_date),Number(item.mileage||0).toLocaleString("ru-RU")+" км",item.is_budgeted?"списано: "+(sources[item.fund_source]||"бюджет"):""].filter(Boolean).join(" · ");
      copy.append(title,meta);
      const amount=document.createElement("strong");amount.className="fc-vehicle-recent-log-amount";amount.textContent=Number(item.amount||0).toLocaleString("ru-RU")+" ₽";
      const remove=document.createElement("button");remove.type="button";remove.className="fc-text-button";remove.textContent="×";remove.setAttribute("aria-label","Удалить запись: "+(rawTitle||type));
      bindTwoStepDelete(remove,async()=>{await ctx.apiRequest("/api/v2/vehicles/"+activeVehicleId+"/logs/"+item.id,{method:"DELETE"});await loadAll();note("Запись удалена.");});
      row.append(copy,amount,remove);host.append(row);
    });
    if(!latest.length)empty(host,"Записей пока нет.");
  }

  function renderVehicleLogs() {
    const logs=$("vehicle-log-list");if(!logs)return;logs.replaceChildren();
    const visible=vehicleLogs;
    const count=$("vehicle-log-count");if(count){count.hidden=vehicleLogTotal===0;count.textContent=vehicleLogTotal===0?"":"Показано "+(vehicleLogOffset+1)+"–"+(vehicleLogOffset+visible.length)+" из "+vehicleLogTotal;}const filterDetails=$("vehicle-filters-details");if(filterDetails)filterDetails.hidden=false;
    const prev=$("vehicle-log-prev"),next=$("vehicle-log-next");
    const pagination=logs.closest("dialog, section")?.querySelector(".fc-vehicle-pagination");if(pagination)pagination.hidden=vehicleLogTotal<=vehicleLogLimit;
    if(prev)prev.disabled=vehicleLogOffset<=0;
    if(next)next.disabled=vehicleLogOffset+visible.length>=vehicleLogTotal;
    const labels={fuel:"Заправка",service:"ТО",repair:"Ремонт",insurance:"Страховка",other:"Другое"};
    visible.forEach(item=>{
      const row=document.createElement("div");row.className="fc-finance-row";
      const copy=document.createElement("span"),name=document.createElement("strong"),meta=document.createElement("small");
      name.textContent=item.title;const sources={fuel:"фонд «Бензин»",maintenance:"фонд «ТО и ремонт»",general:"общий бюджет"};meta.textContent=((item.title||"").trim().toLowerCase()===(labels[item.log_type]||"Запись").trim().toLowerCase()?"":(labels[item.log_type]||"Запись")+" · ")+dateLabel(item.event_date)+" · "+Number(item.mileage).toLocaleString("ru-RU")+" км"+(item.is_budgeted?" · списано: "+(sources[item.fund_source]||"бюджет"):"")+(item.notes?" · "+item.notes:"");
      copy.append(name,meta);const amount=document.createElement("strong");amount.textContent=Number(item.amount||0).toLocaleString("ru-RU")+" ₽";
      const remove=document.createElement("button");remove.type="button";remove.className="fc-text-button";remove.textContent="Удалить";remove.setAttribute("aria-label","Удалить запись: "+item.title);
      bindTwoStepDelete(remove,async()=>{
        await ctx.apiRequest("/api/v2/vehicles/"+activeVehicleId+"/logs/"+item.id,{method:"DELETE"});
        await loadAll();note("Запись удалена.");
      });
      row.append(copy,amount,remove);logs.append(row);
    });
    if(!visible.length)empty(logs,vehicleLogTotal===0?"Записей пока нет":"Для выбранных фильтров записей нет.");
    renderVehicleRecentLogs();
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
      // Background access refresh: keep the dashboard status reserved for user actions.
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
    await Promise.all(jobs.map(async([url,render])=>{try{render(await ctx.apiRequest(url));}catch(error){/* Background list refresh; do not report this as a failed save. */}}));
    try{const prefs=await ctx.apiRequest("/api/v2/profile/notification-preferences");const form=$("notification-categories-form");
      Object.entries(prefs.categories||{}).forEach(([key,value])=>{if(form?.elements[key])form.elements[key].checked=Boolean(value);});
    }catch(error){if($("notification-categories-note"))$("notification-categories-note").textContent=error.message;}
  }

  const vehicleFormError = (message="") => {
    const form=$("vehicle-form");if(!form)return;
    let node=$("vehicle-form-error");
    if(!node){node=document.createElement("p");node.id="vehicle-form-error";node.className="fc-dialog-error";node.setAttribute("role","alert");form.prepend(node);}
    node.textContent=message;node.hidden=!message;
  };
  $("vehicle-form")?.addEventListener("submit",async e=>{
    e.preventDefault();
    const form=e.currentTarget,b=form.querySelector("button[type=submit]");
    const editDialog=$("vehicle-edit-details"),editHost=$("vehicle-edit-form-host");
    b.disabled=true;
    vehicleFormError();
    const data=Object.fromEntries(new FormData(form));
    data.osago_expires_on=String(data.osago_expires_on||"").trim()||null;
    const defaults={oil_interval:10000,tank_volume:55,avg_consumption:9.5,fuel_price:60,oil_warn_km:1000};
    Object.entries(defaults).forEach(([key,value])=>{const raw=String(data[key]??"").trim();data[key]=raw&&Number(raw)!==0?Number(raw):value;});
    ["current_mileage","last_oil_mileage","work_days_per_month","commute_one_way_km","weekend_km_per_month"].forEach(k=>data[k]=Number(String(data[k]??"").trim()||0));
    data.is_shared=Boolean(form.elements.is_shared?.checked);
    try{
      if(vehicleCreating||!activeVehicleId){
        const created=await ctx.apiRequest("/api/v2/vehicles",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
        activeVehicleId=created.id;vehicleCreating=false;vehiclePreviousId=null;
      }else{
        await ctx.apiRequest("/api/v2/vehicles/"+activeVehicleId,{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
      }
      await loadAll();
      const settings=$("vehicle-form-slot")?.querySelector("details.fc-vehicle-settings")||form.closest("details.fc-vehicle-settings");
      if(settings)settings.open=false;
      if(editDialog?.open)editDialog.close();vehicleCreating=false;vehiclePreviousId=null;const deleteAction=editHost?.querySelector(".fc-vehicle-delete");if(deleteAction)deleteAction.hidden=false;
      const workspace=$("vehicle-workspace");if(workspace){workspace.hidden=false;workspace.removeAttribute("hidden");}
      $("vehicle-card")?.scrollIntoView({behavior:"smooth",block:"start"});
      note("Автомобиль сохранён");
    }catch(error){vehicleFormError(error.message);note(error.message);}finally{b.disabled=false;}
  });
  const fundManageDialog=$("vehicle-fund-manage-dialog"),fundManageForm=$("vehicle-fund-manage-form");
  $("vehicle-fund-manage")?.addEventListener("click",()=>{if(fundManageDialog&&!fundManageDialog.open)fundManageDialog.showModal();});
  fundManageForm?.elements.action?.addEventListener("change",()=>{const action=fundManageForm.elements.action.value,hint=$("vehicle-fund-manage-hint"),amount=fundManageForm.elements.amount;if(hint)hint.textContent=action==="topup"?"Сумма будет переведена из общего бюджета в выбранный авто-фонд.":action==="withdraw"?"Списание оформится как операция автомобиля и уменьшит выбранный фонд.":"Переносит весь текущий остаток фонда «Бензин» в «ТО и ремонт»; поле суммы для этого действия не используется.";if(amount)amount.disabled=action==="rollover";});
  fundManageForm?.addEventListener("submit",async event=>{event.preventDefault();if(!ctx?.apiRequest)return;const fund_name=String(fundManageForm.elements.fund_name.value),action=String(fundManageForm.elements.action.value),amount=Number(fundManageForm.elements.amount.value),button=fundManageForm.querySelector("button[type=submit]");if(action!=="rollover"&&(!Number.isFinite(amount)||amount<=0||Math.round(amount*100)!==amount*100)){note("Введите корректную сумму до копеек.");return;}button.disabled=true;try{if(action==="topup"){await ctx.apiRequest("/api/v2/vehicles/funds/topup",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({fund_name,amount})});note("Фонд «"+fund_name+"» пополнен на "+amount.toLocaleString("ru-RU")+" ₽.");}else if(action==="rollover"){if(fund_name!=="Бензин"){note("Перенос возможен только из фонда «Бензин».");return;}await ctx.apiRequest("/api/v2/vehicles/funds/rollover-fuel",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});note("Остаток бензина перенесён в «ТО и ремонт».");}else{if(!activeVehicleId){note("Сначала добавьте автомобиль.");return;}const vehicle=vehicleCatalog.find(item=>Number(item.id)===Number(activeVehicleId));await ctx.apiRequest("/api/v2/vehicles/"+activeVehicleId+"/logs",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({log_type:"other",title:"Списание из фонда «"+fund_name+"»",mileage:Number(vehicle?.current_mileage||0),amount,liters:null,fund_source:fund_name==="Бензин"?"fuel":"maintenance",event_date:new Date().toLocaleDateString("sv-SE"),notes:"Списание через управление авто-фондами",add_to_budget:true})});note("Списание "+amount.toLocaleString("ru-RU")+" ₽ из фонда «"+fund_name+"» сохранено.");}fundManageDialog?.close();fundManageForm.reset();await refreshVehicleData(true);await ctx.refresh?.();}catch(error){note(error.message);}finally{button.disabled=false;}});
  const refuelDialog=$("vehicle-refuel-dialog"),refuelForm=$("vehicle-refuel-form");
  const refuelFields=refuelForm?.elements;
  const refuelLiters=refuelFields?.liters,refuelPrice=refuelFields?.price_per_liter,refuelAmount=refuelFields?.amount;
  const refuelRecalculate=(source)=>{
    if(!refuelLiters||!refuelPrice||!refuelAmount)return;
    const liters=Number(refuelLiters.value),price=Number(refuelPrice.value),amount=Number(refuelAmount.value);
    if(source==="liters"&&refuelLiters.value.trim()!==""&&price>0){
      refuelAmount.value=(liters*price).toFixed(2);
    }else if(source==="amount"&&refuelLiters.value.trim()===""&&refuelAmount.value.trim()!==""&&amount>0&&price>0){
      refuelLiters.value=(amount/price).toFixed(2);
    }else if(source==="price"){
      if(refuelLiters.value.trim()!==""&&price>0)refuelAmount.value=(liters*price).toFixed(2);
      else if(refuelAmount.value.trim()!==""&&amount>0&&price>0)refuelLiters.value=(amount/price).toFixed(2);
    }
  };
  if(refuelForm&&!refuelForm.dataset.bound){
    refuelLiters?.addEventListener("input",()=>refuelRecalculate("liters"));
    refuelAmount?.addEventListener("input",()=>refuelRecalculate("amount"));
    refuelPrice?.addEventListener("input",()=>refuelRecalculate("price"));
    refuelForm.addEventListener("submit",async event=>{
      event.preventDefault();
      if(!activeVehicleId){note("Сначала добавьте автомобиль.");return;}
      const vehicle=vehicleCatalog.find(item=>Number(item.id)===Number(activeVehicleId));
      if(!vehicle){note("Не удалось определить выбранный автомобиль.");return;}
      const litersRaw=String(refuelLiters?.value??"").trim(),amountRaw=String(refuelAmount?.value??"").trim();
      const liters=litersRaw===""?null:Number(litersRaw),amount=amountRaw===""?0:Number(amountRaw);
      if(liters!==null&&(!Number.isFinite(liters)||liters<=0)){note("Укажите корректное количество литров.");return;}
      if(!Number.isFinite(amount)||amount<0){note("Укажите корректную сумму заправки.");return;}
      if(liters===null&&amountRaw===""){note("Укажите литры или сумму заправки.");return;}
      const button=refuelForm.querySelector('button[type="submit"]');button.disabled=true;
      try{
        await ctx.apiRequest("/api/v2/vehicles/"+activeVehicleId+"/logs",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({
          log_type:"fuel",title:"Заправка",mileage:Number(vehicle.current_mileage||0),amount,
          liters,fund_source:String(refuelFields.fund_source.value||"fuel"),
          event_date:new Date().toLocaleDateString("sv-SE"),add_to_budget:amount>0
        })});
        refuelDialog?.close();refuelForm.reset();
        await refreshVehicleData(true);await ctx.refresh?.();
        note("Заправка сохранена.");
      }catch(error){note(error.message);}
      finally{button.disabled=false;}
    });
    refuelForm.dataset.bound="true";
  }
  $("vehicle-refuel-shortcut")?.addEventListener("click",()=>{
    if(!activeVehicleId){note("Сначала добавьте автомобиль.");return;}
    const vehicle=vehicleCatalog.find(item=>Number(item.id)===Number(activeVehicleId));
    if(refuelForm){
      refuelForm.reset();
      refuelPrice.value=String(vehicle?.fuel_price??"");
      refuelFields.fund_source.value="fuel";
    }
    if(refuelDialog&&!refuelDialog.open)refuelDialog.showModal();
    refuelLiters?.focus();
  });
  const archiveDialog=$("settings-period-archive-dialog"),archiveMonth=$("settings-archive-month");
  const archiveMonthValue=()=>String(archiveMonth?.value||new Date().toLocaleDateString("sv-SE").slice(0,7));
  const renderArchiveRows=(list,items,mapper,emptyMessage)=>{if(!list)return;list.replaceChildren();if(!items.length){empty(list,emptyMessage);return;}items.forEach(item=>{const row=document.createElement("article");row.className="fc-finance-row";const copy=document.createElement("span"),title=document.createElement("strong"),meta=document.createElement("small"),amount=document.createElement("strong");title.textContent=mapper.title(item);meta.textContent=mapper.meta(item);amount.textContent=mapper.amount(item);copy.append(title,meta);row.append(copy,amount);list.append(row);});};
  async function loadClosedPeriodArchive(){if(!ctx?.apiRequest)return;const month=archiveMonthValue(),start=month+"-01",last=new Date(Number(month.slice(0,4)),Number(month.slice(5,7)),0).toLocaleDateString("sv-SE");try{
    const [finance,closedPeriods]=await Promise.all([
      ctx.apiRequest("/api/v2/finance/transactions/archive?limit=200&offset=0"),
      ctx.apiRequest("/api/v2/finance/periods/archive?limit=100&offset=0")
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
  try{const vehicles=vehicleCatalog.length?vehicleCatalog:((await ctx.apiRequest("/api/v2/vehicles")).items||[]),all=[];for(const car of vehicles){const params=new URLSearchParams({limit:"100",offset:"0",date_from:start,date_to:last});const result=await ctx.apiRequest("/api/v2/vehicles/"+car.id+"/logs?"+params.toString());(result.items||[]).forEach(item=>all.push({...item,archiveCarName:car.name||car.make_model||"Автомобиль"}));}all.sort((a,b)=>String(b.event_date||"").localeCompare(String(a.event_date||"")));renderArchiveRows($("settings-archive-auto-list"),all,{title:item=>item.archiveCarName+" · "+(item.title||"Операция"),meta:item=>dateLabel(item.event_date)+" · "+Number(item.mileage||0).toLocaleString("ru-RU")+" км · "+(item.notes||"Автомобильная операция"),amount:item=>Number(item.amount||0).toLocaleString("ru-RU",{minimumFractionDigits:2,maximumFractionDigits:2})+" ₽"},"За выбранный месяц автомобильных расходов нет.");}catch(error){empty($("settings-archive-auto-list"),"Не удалось загрузить архив авто: "+error.message);}}
  window.addEventListener("fc-v2-open-period-archive",()=>{if(!archiveDialog)return;if(archiveMonth&&!archiveMonth.value)archiveMonth.value=new Date().toLocaleDateString("sv-SE").slice(0,7);archiveDialog.showModal();loadClosedPeriodArchive();});
  archiveMonth?.addEventListener("change",loadClosedPeriodArchive);
  $("vehicle-log-form")?.addEventListener("submit",async e=>{
    e.preventDefault();const form=e.currentTarget,b=form.querySelector("button[type=submit]");b.disabled=true;
    const data=Object.fromEntries(new FormData(form));data.mileage=Number(data.mileage);data.amount=Number(data.amount||0);data.liters=String(data.liters??"").trim()===""?null:Number(data.liters);data.add_to_budget=data.amount>0;
    try{const endpoint=activeVehicleId?"/api/v2/vehicles/"+activeVehicleId+"/logs":"/api/v2/vehicle/logs";await ctx.apiRequest(endpoint,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});form.reset();$("vehicle-log-dialog")?.close();await refreshVehicleData(true);note("Запись автомобиля добавлена.");}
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

  let microphonePermission=null,microphoneAccessInitialized=false;
  const microphoneStatus=$("microphone-permission-status");
  const microphoneNote=$("microphone-permission-note");
  const microphoneButton=$("microphone-permission-request");
  const paintMicrophoneStatus=state=>{
    if(!microphoneStatus)return;
    if(state==="granted"){microphoneStatus.textContent="Разрешён";if(microphoneNote)microphoneNote.textContent="Можно использовать голосовой ввод на экране «Сегодня».";}
    else if(state==="denied"){microphoneStatus.textContent="Заблокирован в настройках iOS / браузера";if(microphoneNote)microphoneNote.textContent="Откройте настройки iPhone → Safari (или браузер) → Микрофон и разрешите доступ для сайта.";}
    else{microphoneStatus.textContent="Запросить разрешение";if(microphoneNote)microphoneNote.textContent="Нажмите кнопку ниже. Браузер покажет системный запрос доступа.";}
  };
  const initMicrophoneAccess=()=>{
    if(microphoneAccessInitialized)return;
    microphoneAccessInitialized=true;
    if(navigator.permissions?.query){
      navigator.permissions.query({name:"microphone"}).then(permission=>{
        microphonePermission=permission;paintMicrophoneStatus(permission.state);
        permission.addEventListener?.("change",()=>paintMicrophoneStatus(permission.state));
      }).catch(()=>paintMicrophoneStatus("prompt"));
    }else paintMicrophoneStatus("prompt");
    microphoneButton?.addEventListener("click",async()=>{
      if(!navigator.mediaDevices?.getUserMedia){paintMicrophoneStatus("denied");if(microphoneNote)microphoneNote.textContent="Этот браузер не предоставляет доступ к микрофону. Проверьте настройки iOS и используйте Safari по HTTPS.";return;}
      microphoneButton.disabled=true;
      try{
        const stream=await navigator.mediaDevices.getUserMedia({audio:true});
        stream.getTracks().forEach(track=>track.stop());
        paintMicrophoneStatus("granted");
        if(microphonePermission)microphonePermission.state="granted";
      }catch(error){
        paintMicrophoneStatus(error.name==="NotAllowedError"||error.name==="SecurityError"?"denied":"prompt");
        if(microphoneNote&&error.name!=="NotAllowedError")microphoneNote.textContent="Не удалось получить доступ: "+(error.message||error.name);
      }finally{microphoneButton.disabled=false;}
    });
  };
  window.FCV2Extended={render(snapshot,options){
    ctx=options||ctx;dashboardSnapshot=snapshot;members=snapshot.family?.members||[];initMicrophoneAccess();
    const select=$("chat-room-members");
    if(select&&!select.dataset.loaded){members.forEach(member=>{const option=document.createElement("option");option.value=String(member.id);option.textContent=member.display_name||"Участник";select.append(option);});select.dataset.loaded="true";}
    loadAll();
  }};
})();
