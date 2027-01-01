(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initDashboardRenderer = function ({
    apiRequest, showDashboard, todayLocalDate, setSection, loadShoppingFunds,
    updateShoppingSelectionControls, state
  }) {
  const renderDashboard = (snapshot) => {
    state.latestDashboardSnapshot = snapshot;
    window.FCV2Priorities.render(snapshot, { apiRequest, refresh: showDashboard });
    window.FCV2HealthContext = { apiRequest, refresh: showDashboard };
    window.FCV2HomeContext = { apiRequest, refresh: showDashboard };
    window.FCV2Extended?.render(snapshot, { apiRequest, refresh: showDashboard });
    if (window.FCV2Home) {
      window.FCV2Home.render(snapshot.home?.items || [], {
        isAdmin: Boolean(snapshot.family?.is_admin),
        apiRequest,
        refresh: showDashboard
      });
    }
    if (window.FCV2Health) {
      window.FCV2Health.render(snapshot.health?.items || [], {
        isAdmin: Boolean(snapshot.family?.is_admin),
        apiRequest,
        refresh: showDashboard
      });
    }
    window.FCV2Finance.render(
      snapshot.finance || {},
      Boolean(snapshot.family?.is_admin || !snapshot.family?.id),
      { apiRequest, showDashboard }
    );
    const taskOpenCount = document.getElementById("task-open-count");
    if (taskOpenCount) taskOpenCount.textContent = snapshot.tasks?.open ?? 0;
    const taskDoneCount = document.getElementById("task-done-count");
    if (taskDoneCount) taskDoneCount.textContent = snapshot.tasks?.completed ?? 0;

    const tasksList = document.getElementById("tasks-list");
    const renderTaskRows = (items) => {
      // The task card may be absent in a reduced/permission-filtered layout.
      // Keep dashboard rendering alive instead of dereferencing a missing node.
      if (!tasksList) return;
      const dueFilter = document.getElementById("task-due-filter")?.value || "all";
      const repeatFilter = document.getElementById("task-repeat-filter")?.value || "all";
      const now = Date.now();
      const search = (document.getElementById("task-search-filter")?.value || "").trim().toLocaleLowerCase("ru-RU");
      items = items.filter((task) => {
        if (search && !String(task.title || "").toLocaleLowerCase("ru-RU").includes(search) &&
            !String(task.notes || "").toLocaleLowerCase("ru-RU").includes(search)) return false;
        const recurring = Boolean(task.repeat_interval && task.repeat_interval !== "once");
        if (repeatFilter === "recurring" && !recurring) return false;
        if (repeatFilter === "once" && recurring) return false;
        if (task.is_completed) return dueFilter === "all";
        const due = task.due_at ? new Date(task.due_at).getTime() : NaN;
        if (dueFilter === "undated") return !task.due_at;
        if (dueFilter === "overdue") return Number.isFinite(due) && due < now;
        if (dueFilter === "upcoming") return Number.isFinite(due) && due >= now;
        return true;
      });
      tasksList.replaceChildren();
      if (!items.length) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty";
        empty.textContent = "Для выбранного исполнителя открытых дел нет.";
        tasksList.append(empty);
      }
      const ordered = [...items].sort((a, b) => {
        const aDue = a.due_at ? new Date(a.due_at).getTime() : Number.POSITIVE_INFINITY;
        const bDue = b.due_at ? new Date(b.due_at).getTime() : Number.POSITIVE_INFINITY;
        const aOverdue = !a.is_completed && Number.isFinite(aDue) && aDue < Date.now();
        const bOverdue = !b.is_completed && Number.isFinite(bDue) && bDue < Date.now();
        if (aOverdue !== bOverdue) return aOverdue ? -1 : 1;
        return aDue - bDue || String(a.title || "").localeCompare(String(b.title || ""), "ru") ||
          Number(a.id || 0) - Number(b.id || 0);
      });
      const taskToggle = document.getElementById("tasks-show-all");
      const taskCount = document.getElementById("tasks-visible-count");
      const visibleTasks = state.showAllDashboardTasks ? ordered : ordered.slice(0, 5);
      if (taskToggle) {
        taskToggle.hidden = ordered.length <= 5;
        taskToggle.textContent = state.showAllDashboardTasks ? "Свернуть список" : "Показать все (" + ordered.length + ")";
        taskToggle.setAttribute("aria-expanded", String(state.showAllDashboardTasks));
      }
      if (taskCount) taskCount.textContent = ordered.length ? "Совпадений: " + ordered.length + " · показано " + visibleTasks.length : "Дела не найдены";
      visibleTasks.forEach((task) => {
        const row = document.createElement("label");
        row.className = "fc-data-row";
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.checked = Boolean(task.is_completed);
        checkbox.addEventListener("change", async () => {
          checkbox.disabled = true;
          try {
            await apiRequest("/api/v2/tasks/" + task.id, {
              method: "PATCH",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ is_completed: checkbox.checked })
            });
            await showDashboard();
          } catch (error) {
            checkbox.checked = !checkbox.checked;
            document.getElementById("dashboard-note").textContent = error.message;
            checkbox.disabled = false;
          }
        });
        const copy = document.createElement("span");
        const title = document.createElement("span");
        title.textContent = task.title;
        copy.append(title);
        if (Number(snapshot.workspace_member_count || 0) > 1 && task.created_by_name) {
          const author = document.createElement("small");
          author.className = "fc-item-author";
          author.textContent = "Добавил: " + task.created_by_name;
          copy.append(author);
        }
        const repeatLabels = { daily: "Каждый день", weekly: "Каждую неделю", monthly: "Каждый месяц", "3months": "Каждые 3 месяца", "6months": "Каждые 6 месяцев", yearly: "Каждый год", custom: "По своей дате" };
        if (task.repeat_interval && task.repeat_interval !== "once") {
          const repeat = document.createElement("small");
          repeat.className = "fc-task-repeat-label";
          repeat.textContent = "↻ " + (repeatLabels[task.repeat_interval] || "Повторяется");
          copy.append(repeat);
        }
        if (task.due_at) {
          const due = document.createElement("small");
          const dueDate = new Date(task.due_at);
          const overdue = !task.is_completed && Number.isFinite(dueDate.getTime()) && dueDate.getTime() < Date.now();
          due.textContent = (overdue ? "Просрочено · " : "Срок · ") + dueDate.toLocaleString("ru-RU", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
          copy.append(due);
        }
        row.append(checkbox, copy);
        tasksList.append(row);
      });
    };
    const renderTodayTodos=async(localTasks=null)=>{
      const list=document.getElementById("today-todos-list");
      const completedList=document.getElementById("today-todos-completed-list");
      const completedWrap=document.getElementById("today-todos-completed");
      if(!list||!completedList||!completedWrap)return;
      const todayKey=snapshot.date||todayLocalDate();
      let all=Array.isArray(localTasks)?localTasks:(snapshot.tasks?.items||[]);
      if(!Array.isArray(localTasks)){try{const fullTaskList=await apiRequest("/api/v2/tasks?include_completed=true");if(Array.isArray(fullTaskList.items))all=fullTaskList.items;}catch(_){}}
      const dayKey=value=>{
        if(!value)return "";
        const raw=String(value);
        if(/^\d{4}-\d{2}-\d{2}/.test(raw))return raw.slice(0,10);
        const d=new Date(value);return Number.isFinite(d.getTime())?[d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-"):"";
      };
      const active=all.filter(task=>!task.is_completed&&!task.is_archived);
      const done=all.filter(task=>task.is_completed&&!task.is_archived).sort((a,b)=>Number(b.id||0)-Number(a.id||0));
      const todayDate=new Date(todayKey+"T00:00:00");
      const horizon=new Date(todayDate);horizon.setDate(horizon.getDate()+90);
      const horizonKey=dayKey(horizon);
      const overdueTasks=active.filter(task=>task.due_at&&dayKey(task.due_at)<todayKey);
      const todayTasks=active.filter(task=>task.due_at&&dayKey(task.due_at)===todayKey);
      const futureTasks=active.filter(task=>task.due_at&&dayKey(task.due_at)>todayKey&&dayKey(task.due_at)<=horizonKey);
      const noDateTasks=active.filter(task=>!task.due_at);
      let activeCountValue=active.length,completedCountValue=done.length;
      window.FCV2TodayTaskCount=activeCountValue;
      const priorityCount=document.getElementById("today-priority-task-count");if(priorityCount)priorityCount.textContent=String(activeCountValue);
      const parseStamp=task=>{const d=task.due_at?new Date(task.due_at):null;return d&&Number.isFinite(d.getTime())?d.getTime():Number.MAX_SAFE_INTEGER;};
      const sortTasks=(a,b)=>parseStamp(a)-parseStamp(b)||String(a.title||"").localeCompare(String(b.title||""),"ru");
      [overdueTasks,todayTasks,futureTasks,noDateTasks].forEach(items=>items.sort(sortTasks));
      const makeRow=(task,isDone)=>{
        const row=document.createElement("div");row.className="fc-todo-row"+(isDone?" is-completed":"");
        const check=document.createElement("input");check.type="checkbox";check.checked=Boolean(task.is_completed);check.setAttribute("aria-label",isDone?"Вернуть дело в активные":"Отметить дело выполненным");
        check.addEventListener("change",async()=>{
          const next=check.checked,parent=row.parentElement,nextSibling=row.nextSibling;
          check.disabled=true;activeCountValue=Math.max(0,activeCountValue+(next?-1:1));completedCountValue=Math.max(0,completedCountValue+(next?1:-1));row.classList.toggle("is-completed",next);
          if(next){row.remove();completedList.append(row);completedWrap.hidden=false;}else{row.remove();list.append(row);}
          updateCounts();
          try{await apiRequest("/api/v2/tasks/"+task.id,{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({is_completed:next})});await renderTodayTodos();}
          catch(error){activeCountValue=Math.max(0,activeCountValue+(next?1:-1));completedCountValue=Math.max(0,completedCountValue+(next?-1:1));check.checked=!next;check.disabled=false;row.classList.toggle("is-completed",!next);if(parent)parent.insertBefore(row,nextSibling);updateCounts();showTodoError(error);}
        });
        const title=document.createElement("button");title.type="button";title.className="fc-todo-title fc-todo-title-button";title.textContent=task.title||"Без названия";title.setAttribute("aria-label","Изменить дело: "+title.textContent);row.append(check,title);
        const dueDate=task.due_at?new Date(task.due_at):null;
        const validDue=dueDate&&Number.isFinite(dueDate.getTime());
        if(validDue){
          const badge=document.createElement("button");badge.type="button";badge.className="fc-todo-time-badge"+(dayKey(task.due_at)<todayKey||dueDate.getTime()<Date.now()?" is-overdue":"");
          badge.textContent=dayKey(task.due_at)===todayKey?dueDate.toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit"}):dueDate.toLocaleString("ru-RU",{day:"2-digit",month:"short",hour:"2-digit",minute:"2-digit"});
          badge.setAttribute("aria-label","Изменить дату и время дела");row.append(badge);
        }
        if(!isDone){
          const editor=document.createElement("div");editor.className="fc-todo-inline-editor";editor.hidden=true;
          const nameInput=document.createElement("input");nameInput.type="text";nameInput.maxLength=500;nameInput.value=task.title||"";nameInput.className="fc-todo-edit-title";nameInput.setAttribute("aria-label","Текст дела");
          const saveTitle=document.createElement("button");saveTitle.type="button";saveTitle.textContent="✓";saveTitle.setAttribute("aria-label","Сохранить текст дела");
          const controls=document.createElement("div");controls.className="fc-todo-edit-actions";
          const dateInput=document.createElement("input");dateInput.type="date";dateInput.className="fc-todo-edit-date";dateInput.setAttribute("aria-label","Новая дата дела");dateInput.value=validDue?dayKey(task.due_at):todayKey;
          const time=document.createElement("input");time.type="time";time.className="fc-todo-time-input";time.setAttribute("aria-label","Время дела");if(validDue)time.value=String(dueDate.getHours()).padStart(2,"0")+":"+String(dueDate.getMinutes()).padStart(2,"0");
          const today=document.createElement("button");today.type="button";today.textContent="Сегодня";
          const tomorrow=document.createElement("button");tomorrow.type="button";tomorrow.textContent="Завтра";
          const clearDue=document.createElement("button");clearDue.type="button";clearDue.textContent="Без даты";
          const patch=async(payload)=>{
            editor.querySelectorAll("button,input").forEach(node=>node.disabled=true);
            const previous={};Object.keys(payload).forEach(key=>{previous[key]=task[key];task[key]=payload[key];});
            await renderTodayTodos(all);
            try{await apiRequest("/api/v2/tasks/"+task.id,{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});await renderTodayTodos(all);}
            catch(error){Object.keys(previous).forEach(key=>{task[key]=previous[key];});await renderTodayTodos(all);showTodoError(error);}
          };
          const saveName=()=>{const value=nameInput.value.trim();if(!value){nameInput.focus();return;}patch({title:value});};
          const saveDate=()=>{if(!dateInput.value){dateInput.focus();return;}patch({due_at:dateInput.value+"T"+(time.value||"23:59")+":00"});};
          saveTitle.addEventListener("click",saveName);nameInput.addEventListener("keydown",event=>{if(event.key==="Enter"){event.preventDefault();saveName();}if(event.key==="Escape"){editor.hidden=true;nameInput.value=task.title||"";}});
          today.addEventListener("click",()=>{dateInput.value=todayKey;saveDate();});
          tomorrow.addEventListener("click",()=>{const d=new Date(todayKey+"T12:00:00");d.setDate(d.getDate()+1);dateInput.value=dayKey(d);saveDate();});
          dateInput.addEventListener("change",saveDate);time.addEventListener("change",saveDate);
          clearDue.addEventListener("click",()=>patch({due_at:null}));
          controls.append(dateInput,time,today,tomorrow,clearDue);editor.append(nameInput,saveTitle,controls);row.append(editor);
          const openTitleEditor=()=>{editor.hidden=false;controls.hidden=true;nameInput.hidden=false;saveTitle.hidden=false;nameInput.focus();nameInput.select();};
          const openDateEditor=()=>{editor.hidden=false;controls.hidden=false;nameInput.hidden=true;saveTitle.hidden=true;dateInput.focus();};
          title.addEventListener("click",openTitleEditor);row.querySelector(".fc-todo-time-badge")?.addEventListener("click",openDateEditor);
          if(overdueTasks.includes(task)){const reschedule=document.createElement("button");reschedule.type="button";reschedule.className="fc-todo-reschedule";reschedule.textContent="Перенести";reschedule.addEventListener("click",openDateEditor);row.append(reschedule);}
        }
        if(!isDone){const remove=document.createElement("button");remove.type="button";remove.className="fc-todo-delete";remove.textContent="×";remove.setAttribute("aria-label","Удалить дело: "+(task.title||"Без названия"));remove.title="Удалить дело";remove.addEventListener("click",async()=>{const parent=row.parentElement,next=row.nextSibling;row.remove();remove.disabled=true;activeCountValue=Math.max(0,activeCountValue-1);updateCounts();try{await apiRequest("/api/v2/tasks/"+task.id,{method:"DELETE"});await renderTodayTodos();}catch(error){if(parent)parent.insertBefore(row,next);activeCountValue++;remove.disabled=false;updateCounts();showTodoError(error);}});row.append(remove);}
        return row;
      };
      const showTodoError=error=>{const note=document.getElementById("dashboard-note");if(note)note.textContent=error?.message||"Не удалось сохранить задачу.";};
      const updateCounts=()=>{window.FCV2TodayTaskCount=activeCountValue;const priorityCount=document.getElementById("today-priority-task-count");if(priorityCount)priorityCount.textContent=String(activeCountValue);const activeCount=document.getElementById("today-todos-active-count");if(activeCount)activeCount.textContent="· "+activeCountValue;const count=document.getElementById("today-todos-completed-count");if(count)count.textContent=String(completedCountValue);};
      const renderGroup=(label,items,key,open=false)=>{
        if(!items.length)return;
        const section=document.createElement("details");section.className="fc-todo-group fc-todo-group-"+key;section.open=open;
        const summary=document.createElement("summary");summary.className="fc-todo-group-summary";
        const name=document.createElement("span");name.textContent=label;
        const count=document.createElement("span");count.className="fc-todo-group-count";count.textContent=String(items.length);
        const arrow=document.createElement("span");arrow.className="fc-todo-group-arrow";arrow.textContent="⌄";
        summary.append(name,count,arrow);section.append(summary);
        const body=document.createElement("div");body.className="fc-todo-group-items";items.forEach(task=>body.append(makeRow(task,false)));section.append(body);list.append(section);
      };
      list.replaceChildren();
      renderGroup("Просрочено",overdueTasks,"overdue",true);
      renderGroup("Сегодня",todayTasks,"today",true);
      renderGroup("Ближайшие 90 дней",futureTasks,"future",false);
      renderGroup("Без даты",noDateTasks,"no-date",false);
      if(!active.length){const empty=document.createElement("p");empty.className="fc-list-empty";empty.textContent="На сегодня пока нет активных дел.";list.append(empty);}
      completedList.replaceChildren();done.forEach(task=>completedList.append(makeRow(task,true)));
      completedWrap.hidden=!done.length;
      updateCounts();
    };
    renderTodayTodos();

    const taskSearch = document.getElementById("task-search-filter");
    if (taskSearch && !taskSearch.dataset.initialized) {
      taskSearch.addEventListener("input", () => {
        state.showAllDashboardTasks = false;
        const selected = document.getElementById("task-assignee-filter")?.value;
        if (selected) document.getElementById("task-assignee-filter").dispatchEvent(new Event("change", { bubbles: true }));
        else renderTaskRows(state.latestDashboardSnapshot?.tasks?.items || []);
      });
      taskSearch.dataset.initialized = "true";
    }
    if (taskSearch && !taskSearch.dataset.escapeReady) {
      taskSearch.addEventListener("keydown", (event) => {
        if (event.key !== "Escape" || !taskSearch.value) return;
        taskSearch.value = "";
        taskSearch.dispatchEvent(new Event("input", { bubbles: true }));
      });
      taskSearch.dataset.escapeReady = "true";
    }
    const dueFilter = document.getElementById("task-due-filter");
    if (dueFilter && !dueFilter.dataset.initialized) {
      dueFilter.addEventListener("change", () => {
        state.showAllDashboardTasks = false;
        const selected = document.getElementById("task-assignee-filter")?.value;
        if (selected) document.getElementById("task-assignee-filter").dispatchEvent(new Event("change", { bubbles: true }));
        else renderTaskRows(state.latestDashboardSnapshot?.tasks?.items || []);
      });
      dueFilter.dataset.initialized = "true";
    }
    const repeatFilterControl = document.getElementById("task-repeat-filter");
    if (repeatFilterControl && !repeatFilterControl.dataset.initialized) {
      repeatFilterControl.addEventListener("change", () => {
        state.showAllDashboardTasks = false;
        const selected = document.getElementById("task-assignee-filter")?.value;
        if (selected) document.getElementById("task-assignee-filter").dispatchEvent(new Event("change", { bubbles: true }));
        else renderTaskRows(state.latestDashboardSnapshot?.tasks?.items || []);
      });
      repeatFilterControl.dataset.initialized = "true";
    }
    const tasksShowAll = document.getElementById("tasks-show-all");
    if (tasksShowAll && !tasksShowAll.dataset.initialized) {
      tasksShowAll.addEventListener("click", () => {
        state.showAllDashboardTasks = !state.showAllDashboardTasks;
        const selected = document.getElementById("task-assignee-filter")?.value;
        if (selected) {
          const sequence = (Number(document.getElementById("task-assignee-filter").dataset.sequence) || 0) + 1;
          document.getElementById("task-assignee-filter").dataset.sequence = String(sequence);
          apiRequest("/api/v2/tasks?include_completed=false&assignee_id=" + encodeURIComponent(selected))
            .then((result) => {
              if (document.getElementById("task-assignee-filter").dataset.sequence === String(sequence)) renderTaskRows(result.items || []);
            })
            .catch((error) => { /* Background refresh/filter failures stay out of dashboard notes. */ });
        } else {
          renderTaskRows(state.latestDashboardSnapshot?.tasks?.items || []);
        }
      });
      tasksShowAll.dataset.initialized = "true";
    }
    const allTaskFiltersReset = document.getElementById("task-filters-reset");
    if (allTaskFiltersReset && !allTaskFiltersReset.dataset.initialized) {
      allTaskFiltersReset.addEventListener("click", () => {
        if (taskFilter) taskFilter.value = "";
        if (taskSearch) taskSearch.value = "";
        if (dueFilter) dueFilter.value = "all";
        if (repeatFilterControl) repeatFilterControl.value = "all";
        state.showAllDashboardTasks = false;
        if (taskFilter) taskFilter.dispatchEvent(new Event("change", { bubbles: true }));
        else renderTaskRows(state.latestDashboardSnapshot?.tasks?.items || []);
      });
      allTaskFiltersReset.dataset.initialized = "true";
    }
    const taskFilter = document.getElementById("task-assignee-filter");
    const taskFilterReset = document.getElementById("task-assignee-reset");
    if (taskFilterReset && !taskFilterReset.dataset.initialized) {
      taskFilterReset.addEventListener("click", () => {
        if (!taskFilter) return;
        taskFilter.value = "";
        taskFilter.dispatchEvent(new Event("change", { bubbles: true }));
      });
      taskFilterReset.dataset.initialized = "true";
    }
    if (taskFilter) {
      const selectedAssignee = taskFilter.value;
      taskFilter.replaceChildren();
      const allOption = document.createElement("option");
      allOption.value = "";
      allOption.textContent = "Все исполнители";
      taskFilter.append(allOption);
      (snapshot.family?.members || []).forEach((member) => {
        const option = document.createElement("option");
        option.value = String(member.id);
        option.textContent = member.display_name || "Участник";
        taskFilter.append(option);
      });
      taskFilter.value = selectedAssignee;
      if (!taskFilter.dataset.initialized) {
        taskFilter.addEventListener("change", async () => {
          const sequence = (Number(taskFilter.dataset.sequence) || 0) + 1;
          taskFilter.dataset.sequence = String(sequence);
          if (!taskFilter.value) {
            renderTaskRows(state.latestDashboardSnapshot?.tasks?.items || []);
            return;
          }
          taskFilter.disabled = true;
          try {
            const result = await apiRequest("/api/v2/tasks?include_completed=false&assignee_id=" +
              encodeURIComponent(taskFilter.value));
            if (taskFilter.dataset.sequence === String(sequence)) renderTaskRows(result.items || []);
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
          } finally {
            taskFilter.disabled = false;
          }
        });
        taskFilter.dataset.initialized = "true";
      }
    }
    const taskAssigneeEditor = document.getElementById("quick-task-assignees");
    if (taskAssigneeEditor) {
      const selectedIds = new Set(Array.from(
        taskAssigneeEditor.querySelectorAll('input[name="assigned_user_ids"]:checked'),
        (input) => input.value
      ));
      taskAssigneeEditor.replaceChildren();
      const members = snapshot.family?.members || [];
      if (!members.length) {
        const empty = document.createElement("span");
        empty.className = "fc-form-hint";
        empty.textContent = "Сначала добавьте участников в семейное пространство.";
        taskAssigneeEditor.append(empty);
      }
      members.forEach((member) => {
        const label = document.createElement("label");
        label.className = "fc-check-line";
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.name = "assigned_user_ids";
        checkbox.value = String(member.id);
        checkbox.checked = selectedIds.has(String(member.id));
        label.append(checkbox, document.createTextNode(member.display_name || "Участник"));
        taskAssigneeEditor.append(label);
      });
    }
    if (taskFilter?.value) {
      const sequence = (Number(taskFilter.dataset.sequence) || 0) + 1;
      taskFilter.dataset.sequence = String(sequence);
      apiRequest("/api/v2/tasks?include_completed=false&assignee_id=" + encodeURIComponent(taskFilter.value))
        .then((result) => {
          if (taskFilter.dataset.sequence === String(sequence)) renderTaskRows(result.items || []);
        })
        .catch((error) => { /* Background refresh/filter failures stay out of dashboard notes. */ });
    } else {
      renderTaskRows(snapshot.tasks?.items || []);
    }

    const shoppingList = document.getElementById("shopping-list");
    shoppingList.replaceChildren();
    const shoppingItems = snapshot.shopping?.items || [];
    const miniShoppingList=document.getElementById("today-shopping-mini-list");
    const miniShoppingCount=document.getElementById("today-shopping-mini-count");
    const pendingMiniShopping=shoppingItems.filter(item=>!item.is_purchased);
    if(miniShoppingCount)miniShoppingCount.textContent=String(pendingMiniShopping.length);
    if(miniShoppingList){
      miniShoppingList.replaceChildren();
      if(!pendingMiniShopping.length){const empty=document.createElement("div");empty.className="fc-today-shopping-empty";empty.textContent="Все куплено";const add=document.createElement("button");add.type="button";add.className="fc-today-shopping-open";add.textContent="Добавить покупки";add.addEventListener("click",()=>window.FCV2SetSection?.("shopping"));miniShoppingList.append(empty,add);}
      else pendingMiniShopping.slice(0,7).forEach(item=>{
        const row=document.createElement("label");row.className="fc-today-shopping-row";
        const checkbox=document.createElement("input");checkbox.type="checkbox";checkbox.checked=false;checkbox.setAttribute("aria-label","Отметить купленным: "+(item.title||"товар"));
        const title=document.createElement("span");title.className="fc-today-shopping-title";title.textContent=item.title||"Без названия";
        row.append(checkbox,title);
        if(item.quantity){const quantity=document.createElement("small");quantity.textContent=String(item.quantity);row.append(quantity);}
        checkbox.addEventListener("change",async()=>{checkbox.disabled=true;try{const updated=await apiRequest("/api/v2/shopping/items/"+item.id,{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({is_purchased:true})});Object.assign(item,updated);snapshot.shopping.active_count=shoppingItems.filter(entry=>!entry.is_purchased).length;renderDashboard(snapshot);}catch(error){checkbox.checked=false;checkbox.disabled=false;const note=document.getElementById("dashboard-note");if(note)note.textContent=error.message||"Не удалось обновить покупку.";}});
        miniShoppingList.append(row);
      });
    }
    const miniShoppingOpen=document.getElementById("today-shopping-open");if(miniShoppingOpen&&!miniShoppingOpen.dataset.initialized){miniShoppingOpen.dataset.initialized="true";miniShoppingOpen.addEventListener("click",event=>{event.preventDefault();event.stopPropagation();window.FCV2SetSection?.("shopping");});}
    const shoppingSearchInput = document.getElementById("shopping-search");
    const shoppingStoreSelect = document.getElementById("shopping-store-filter");
    const stores = snapshot.shopping?.stores || [];
    if (shoppingSearchInput && !shoppingSearchInput.dataset.initialized) {
      shoppingSearchInput.addEventListener("input", () => {
        state.showAllShoppingItems = false;
        state.shoppingSearch = shoppingSearchInput.value.trim().toLocaleLowerCase("ru-RU");
        if (state.latestDashboardSnapshot) renderDashboard(state.latestDashboardSnapshot);
      });
      shoppingSearchInput.dataset.initialized = "true";
    }
    if (shoppingSearchInput && !shoppingSearchInput.dataset.escapeReady) {
      shoppingSearchInput.addEventListener("keydown", (event) => {
        if (event.key !== "Escape" || !shoppingSearchInput.value) return;
        shoppingSearchInput.value = "";
        shoppingSearchInput.dispatchEvent(new Event("input", { bubbles: true }));
      });
      shoppingSearchInput.dataset.escapeReady = "true";
    }
    if (shoppingStoreSelect && !shoppingStoreSelect.dataset.initialized) {
      shoppingStoreSelect.addEventListener("change", () => {
        state.showAllShoppingItems = false;
        state.shoppingStoreFilter = shoppingStoreSelect.value;
        if (state.latestDashboardSnapshot) renderDashboard(state.latestDashboardSnapshot);
      });
      shoppingStoreSelect.dataset.initialized = "true";
    }
    if (shoppingSearchInput) shoppingSearchInput.value = state.shoppingSearch;
    if (shoppingStoreSelect) {
      const knownStores = new Set(stores.map((store) => store.store_name).filter(Boolean));
      if (state.shoppingStoreFilter && !knownStores.has(state.shoppingStoreFilter)) state.shoppingStoreFilter = "";
      const current = state.shoppingStoreFilter;
      shoppingStoreSelect.replaceChildren();
      const all = document.createElement("option"); all.value = ""; all.textContent = "Все магазины"; shoppingStoreSelect.append(all);
      stores.forEach((store) => { if (!store.store_name || store.store_name === "Без магазина") return; const option = document.createElement("option"); option.value = store.store_name; option.textContent = store.store_name; shoppingStoreSelect.append(option); });
      shoppingStoreSelect.value = current;
    }
    const quickStoreSelect = document.querySelector('#quick-shopping-form select[name="store_name"]');
    if (quickStoreSelect) {
      const currentStore = quickStoreSelect.value;
      quickStoreSelect.replaceChildren();
      const emptyStore = document.createElement("option");
      emptyStore.value = ""; emptyStore.textContent = "Магазин";
      quickStoreSelect.append(emptyStore);
      stores.forEach((store) => {
        if (!store.store_name || store.store_name === "Без магазина") return;
        const option = document.createElement("option");
        option.value = store.store_name; option.textContent = store.store_name;
        quickStoreSelect.append(option);
      });
      const manageStoresOption = document.createElement("option");
      manageStoresOption.value = "__manage_stores__";
      manageStoresOption.textContent = "＋ Добавить / изменить магазины";
      quickStoreSelect.append(manageStoresOption);
      quickStoreSelect.value = currentStore === "__manage_stores__" ? "" : currentStore;
    }
    const shoppingReset = document.getElementById("shopping-filter-reset");
    if (shoppingReset && !shoppingReset.dataset.initialized) {
      shoppingReset.addEventListener("click", () => {
        state.shoppingSearch = "";
        state.shoppingStoreFilter = "";
        state.showAllShoppingItems = false;
        state.showAllShoppingStores = false;
        if (shoppingSearchInput) shoppingSearchInput.value = "";
        if (shoppingStoreSelect) shoppingStoreSelect.value = "";
        if (state.latestDashboardSnapshot) renderDashboard(state.latestDashboardSnapshot);
      });
      shoppingReset.dataset.initialized = "true";
    }
    const filteredShoppingItems = shoppingItems.slice().sort((a, b) => Number(Boolean(a.is_purchased)) - Number(Boolean(b.is_purchased))).filter((item) => {
      const text = [item.title, item.quantity, item.store_name, item.notes].join(" ").toLocaleLowerCase("ru-RU");
      return (!state.shoppingSearch || text.includes(state.shoppingSearch)) && (!state.shoppingStoreFilter || item.store_name === state.shoppingStoreFilter);
    });
    const shoppingFilterSummary = document.getElementById("shopping-filter-summary");
    if (shoppingFilterSummary) shoppingFilterSummary.textContent = "Показано " + filteredShoppingItems.length + " из " + shoppingItems.length + " товаров";
    const purchaseAllButton = document.getElementById("shopping-purchase-all");
    const checkedForCheckout = shoppingItems.filter((item) => item.is_purchased);
    if (purchaseAllButton) {
      purchaseAllButton.hidden = checkedForCheckout.length === 0;
      purchaseAllButton.textContent = "Закрыть покупку (" + checkedForCheckout.length + ")";
      purchaseAllButton.disabled = false;
      if (!purchaseAllButton.dataset.initialized) {
        purchaseAllButton.addEventListener("click", async () => {
          await loadShoppingFunds();
          const checked = (state.latestDashboardSnapshot?.shopping?.items || []).filter((item) => item.is_purchased);
          if (!checked.length) return;
          const dialog = document.getElementById("shopping-checkout-dialog");
          const form = document.getElementById("shopping-checkout-form");
          document.getElementById("shopping-checkout-count").textContent = "В чеке будет " + checked.length + " отмеченных товаров.";
          form.elements.item_ids.value = JSON.stringify(checked.map((item) => item.id));
          form.elements.store_name.value = quickShoppingForm?.elements.store_name.value || checked[0]?.store_name || "";
          form.elements.receipt_total.value = "";
          // Budget recording is available in personal and shared workspaces alike.
          form.elements.add_to_budget.disabled = false;
          if (typeof dialog.showModal === "function") dialog.showModal();
        });
        purchaseAllButton.dataset.initialized = "true";
      }
    }
    const calendarStats = snapshot.calendar_agenda?.stats || {};
    const calendarStatsNode = document.getElementById("calendar-stats-summary");
    if (calendarStatsNode) calendarStatsNode.textContent = "Дел просрочено: " + Number(calendarStats.tasks_overdue || 0) + " · без срока: " + Number(calendarStats.tasks_undated || 0) + " · событий просрочено: " + Number(calendarStats.events_overdue || 0) + " · событий на 7 дней: " + Number(calendarStats.events_upcoming_7d || 0);
    const shoppingCount = document.getElementById("shopping-count");
    if (shoppingCount) shoppingCount.hidden = true;
    const storeSummary = document.getElementById("shopping-store-summary");
    if (storeSummary) {
      storeSummary.replaceChildren();
      storeSummary.hidden = true;
    }
    const groupedStores = new Map();
    filteredShoppingItems.forEach((item) => {
      const storeName = (item.store_name || "").trim() || "Без магазина";
      if (!groupedStores.has(storeName)) groupedStores.set(storeName, []);
      groupedStores.get(storeName).push(item);
    });
    const orderedStoreGroups = [...groupedStores.entries()].sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0], "ru"));
    if (!state.shoppingAccordionInitialized) {
      const availableStoreNames = new Set(orderedStoreGroups.map(([name]) => name));
      for (const savedName of [...state.expandedShoppingStores]) {
        if (!availableStoreNames.has(savedName)) state.expandedShoppingStores.delete(savedName);
      }
      if (orderedStoreGroups.length && !state.expandedShoppingStores.size) state.expandedShoppingStores.add(orderedStoreGroups[0][0]);
      state.shoppingAccordionInitialized = true;
      try { localStorage.setItem("fc-v2-shopping-expanded-stores", JSON.stringify([...state.expandedShoppingStores])); } catch (_) {}
    }
    const visibleShoppingItems = orderedStoreGroups.flatMap(([, items]) => items);
    const shoppingItemsToggle = document.getElementById("shopping-items-toggle");
    if (shoppingItemsToggle) { shoppingItemsToggle.hidden = true; shoppingItemsToggle.setAttribute("aria-expanded", "true"); }
    if (!visibleShoppingItems.length) {
      const empty = document.createElement("p"); empty.className = "fc-list-empty"; empty.textContent = "Список пока пуст."; shoppingList.append(empty);
    }
    if (shoppingFilterSummary) { shoppingFilterSummary.textContent = ""; shoppingFilterSummary.hidden = true; }
    orderedStoreGroups.forEach(([storeName, items]) => {
      const section = document.createElement("section"); section.className = "fc-shopping-store-accordion";
      const expanded = state.expandedShoppingStores.has(storeName);
      const pendingCount = items.filter((item) => !item.is_purchased).length;
      const heading = document.createElement("button"); heading.type = "button";
      heading.className = "fc-shopping-store-group" + (expanded ? " is-expanded" : "");
      heading.setAttribute("aria-expanded", String(expanded)); heading.textContent = storeName + " (" + pendingCount + ")";
      const rows = document.createElement("div"); rows.className = "fc-shopping-store-items"; rows.hidden = !expanded;
      heading.addEventListener("click", () => {
        const open = !state.expandedShoppingStores.has(storeName);
        if (open) state.expandedShoppingStores.add(storeName); else state.expandedShoppingStores.delete(storeName);
        try { localStorage.setItem("fc-v2-shopping-expanded-stores", JSON.stringify([...state.expandedShoppingStores])); } catch (_) {}
        heading.setAttribute("aria-expanded", String(open)); heading.classList.toggle("is-expanded", open); rows.hidden = !open;
      });
      section.append(heading, rows); shoppingList.append(section);
      items.forEach((item) => {
        const row = document.createElement("div"); row.className = "fc-data-row fc-shopping-row" + (item.is_purchased ? " is-purchased" : "");
        const checkbox = document.createElement("input"); checkbox.type = "checkbox"; checkbox.className = "fc-shopping-select";
        checkbox.checked = state.shoppingSelectionMode ? state.selectedShoppingIds.has(item.id) : Boolean(item.is_purchased);
        checkbox.setAttribute("aria-label", state.shoppingSelectionMode ? "Выбрать для удаления: " + item.title : (item.is_purchased ? "Снять отметку покупки: " : "Отметить купленным: ") + item.title);
        checkbox.addEventListener("change", async () => {
          if (state.shoppingSelectionMode) { if (checkbox.checked) state.selectedShoppingIds.add(item.id); else state.selectedShoppingIds.delete(item.id); updateShoppingSelectionControls(); return; }
          checkbox.disabled = true;
          try {
            const updated = await apiRequest("/api/v2/shopping/items/" + item.id, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ is_purchased: checkbox.checked }) });
            // Patch the cached item and rerender from memory; avoid a 12-section snapshot fetch.
            const cached = state.latestDashboardSnapshot?.shopping?.items?.find((entry) => Number(entry.id) === Number(item.id));
            if (cached) Object.assign(cached, updated);
            if (state.latestDashboardSnapshot?.shopping) {
              state.latestDashboardSnapshot.shopping.active_count = state.latestDashboardSnapshot.shopping.items.filter((entry) => !entry.is_purchased).length;
              renderDashboard(state.latestDashboardSnapshot);
            }
          } catch (error) { checkbox.checked = !checkbox.checked; document.getElementById("dashboard-note").textContent = error.message; checkbox.disabled = false; }
        });
        const copy = document.createElement("span"); copy.className = "fc-shopping-copy";
        const title = document.createElement("strong"); title.textContent = item.title;
        copy.append(title);
        if (Number(snapshot.workspace_member_count || 0) > 1 && item.created_by_name) {
          const author = document.createElement("small");
          author.className = "fc-item-author";
          author.textContent = "Добавил: " + item.created_by_name;
          copy.append(author);
        }
        const edit = document.createElement("button"); edit.type = "button"; edit.className = "fc-text-button fc-shopping-edit"; edit.textContent = "✎"; edit.setAttribute("aria-label", "Редактировать: " + item.title);
        edit.addEventListener("click", () => {
          const dialog = document.getElementById("shopping-item-dialog"); const form = document.getElementById("shopping-item-edit-form");
          form.elements.item_id.value = String(item.id); form.elements.title.value = item.title || ""; form.elements.quantity.value = item.quantity || ""; form.elements.store_name.value = item.store_name || ""; form.elements.notes.value = item.notes || "";
          if (typeof dialog.showModal === "function") dialog.showModal(); else document.getElementById("dashboard-note").textContent = "Ваш браузер не поддерживает диалог редактирования.";
        });
        row.append(checkbox, copy);
        if (item.quantity) {
          const quantity = document.createElement("span");
          quantity.className = "fc-shopping-quantity-badge";
          quantity.textContent = item.quantity;
          row.append(quantity);
        }
        row.append(edit); rows.append(row);
      });
    });
    updateShoppingSelectionControls();

    const mealData = snapshot.meals || {};
    const dayNames = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"];
    const mealLabels = { breakfast: "Завтрак", lunch: "Обед", dinner: "Ужин" };
    const weekList = document.getElementById("meal-week-list");
    weekList.replaceChildren();
    const weekItems = mealData.week || [];
    const filledSlots = weekItems.filter((item) => Boolean(item.recipe_title || item.custom_title)).length;
    const selectedDayFilled = weekItems.filter((item) => item.day_index === window.FCV2.selectedWeekDay && Boolean(item.recipe_title || item.custom_title)).length;
    const mealSummary = document.getElementById("meal-week-summary");
    if (mealSummary) mealSummary.textContent = dayNames[window.FCV2.selectedWeekDay] + " · заполнено " + selectedDayFilled + " из 3 приёмов пищи";
    const mealProgress = document.getElementById("meal-week-progress");
    if (mealProgress) mealProgress.textContent = "Меню недели: " + filledSlots + " из 21 · " + Math.round(filledSlots / 21 * 100) + "%";
    mealDayButtons.forEach((button) => {
      const dayIndex = Number(button.dataset.mealDay);
      const active = dayIndex === window.FCV2.selectedWeekDay;
      const dayFilled = weekItems.filter((item) => item.day_index === dayIndex && Boolean(item.recipe_title || item.custom_title)).length;
      button.dataset.mealsFilled = String(dayFilled);
      button.setAttribute("aria-pressed", String(active));
      button.setAttribute("aria-label", dayNames[dayIndex] + ", " + dayFilled + " из 3 приёмов пищи заполнено");
      button.title = dayNames[dayIndex] + " · " + dayFilled + "/3";
    });
    const weeklyIngredientsButton = document.getElementById("weekly-menu-ingredients-open");
    const weeklyIngredientCount = (mealData.ingredients || []).length;
    if (weeklyIngredientsButton) {
      weeklyIngredientsButton.disabled = weeklyIngredientCount === 0;
      weeklyIngredientsButton.textContent = weeklyIngredientCount
        ? "В покупки · " + weeklyIngredientCount + " ингредиентов"
        : "Отправить ингредиенты недели в список покупок";
    }
    const recipeMap = new Map((mealData.recipes || []).map((recipe) => [String(recipe.id), recipe]));
    ["breakfast", "lunch", "dinner"].forEach((mealType) => {
      const slot = weekItems.find((item) => item.day_index === window.FCV2.selectedWeekDay && item.meal_type === mealType);
      const value = slot?.recipe_title || slot?.custom_title || "";
      const item = document.createElement("button");
      item.type = "button";
      item.className = "fc-meal-slot-card" + (value ? " is-filled" : "");
      const title = document.createElement("strong");
      title.textContent = mealLabels[mealType];
      const detail = document.createElement("span");
      detail.textContent = value || "＋ Добавить блюдо";
      item.append(title, detail);
      item.addEventListener("click", () => {
        const hiddenForm = document.getElementById("quick-meal-form");
        const recipeSelect = document.getElementById("meal-slot-recipe");
        const recipeOptions = [...(document.getElementById("meal-recipe-select")?.options || [])].map((option) => option.cloneNode(true));
        recipeSelect.replaceChildren(...recipeOptions);
        recipeSelect.value = slot?.recipe_id ? String(slot.recipe_id) : "";
        document.getElementById("meal-slot-custom-title").value = slot?.custom_title || "";
        document.getElementById("meal-slot-is-shared").checked = Boolean(slot?.is_shared);
        hiddenForm.elements.day_index.value = String(window.FCV2.selectedWeekDay);
        document.getElementById("meal-slot-day").value = String(window.FCV2.selectedWeekDay);
        hiddenForm.elements.meal_type.value = mealType;
        document.getElementById("meal-slot-type").value = mealType;
        document.getElementById("meal-slot-title").textContent = mealLabels[mealType] + " · " + dayNames[window.FCV2.selectedWeekDay];
        const mealError = document.getElementById("meal-slot-error");
        if (mealError) { mealError.hidden = true; mealError.textContent = ""; }
        document.getElementById("meal-slot-clear").hidden = !value;
        document.getElementById("meal-slot-clear").setAttribute("aria-label", "Убрать блюдо: " + mealLabels[mealType] + " · " + dayNames[window.FCV2.selectedWeekDay]);
        document.getElementById("meal-slot-dialog").showModal();
      });
      weekList.append(item);
    });
    const fillRecipeSelect = (selectId) => {
      const select = document.getElementById(selectId);
      const selected = select.value;
      select.replaceChildren();
      const empty = document.createElement("option");
      empty.value = "";
      empty.textContent = "Выбрать рецепт";
      select.append(empty);
      (mealData.recipes || []).forEach((recipe) => {
        const option = document.createElement("option");
        option.value = String(recipe.id);
        option.textContent = recipe.title;
        select.append(option);
      });
      if ([...select.options].some((option) => option.value === selected)) select.value = selected;
    };
    fillRecipeSelect("meal-recipe-select");
    const recipeList = document.getElementById("recipe-list");
    recipeList.replaceChildren();
    const recipeSearch = document.getElementById("recipe-search");
    const recipeCategoryFilter = document.getElementById("recipe-category-filter");
    const applyRecipeFilters = () => {
      const term = (recipeSearch?.value || "").trim().toLocaleLowerCase("ru-RU");
      const category = (recipeCategoryFilter?.value || "").trim().toLocaleLowerCase("ru-RU");
      let visible = 0;
      Array.from(recipeList.children).forEach((node) => {
        const searchText = node.dataset.recipeSearchText || "";
        const categoryText = node.dataset.recipeCategory || "";
        const hasRecipe = Boolean(node.dataset.recipeSearchText);
        const matches = hasRecipe
          ? (!term || searchText.includes(term)) && (!category || categoryText.includes(category))
          : !(term || category);
        node.hidden = !matches;
        if (matches && node.dataset.recipeSearchText) visible += 1;
      });
      const existing = recipeList.querySelector("[data-recipe-filter-empty]");
      if (existing) existing.remove();
      if ((term || category) && visible === 0) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty";
        empty.dataset.recipeFilterEmpty = "true";
        empty.textContent = "По заданным условиям рецепты не найдены.";
        recipeList.append(empty);
      }
    };
    [recipeSearch, recipeCategoryFilter].forEach((control) => {
      if (control && !control.dataset.initialized) {
        control.addEventListener("input", applyRecipeFilters);
        control.addEventListener("change", applyRecipeFilters);
        control.dataset.initialized = "true";
      }
    });
    [recipeSearch, recipeCategoryFilter].forEach((control) => {
      if (control && !control.dataset.escapeReady) {
        control.addEventListener("keydown", (event) => {
          if (event.key !== "Escape" || !control.value) return;
          control.value = "";
          applyRecipeFilters();
        });
        control.dataset.escapeReady = "true";
      }
    });
    const recipes = mealData.recipes || [];
    if (!recipes.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Рецептов пока нет.";
      recipeList.append(empty);
    }
    recipes.forEach((recipe) => {
      const recipeSearchText = [recipe.title, recipe.category, recipe.ingredients, recipe.instructions]
        .filter(Boolean).join(" ").toLocaleLowerCase("ru-RU");
      const recipeCategoryText = String(recipe.category || "").toLocaleLowerCase("ru-RU");
      const row = document.createElement("div");
      row.className = "fc-data-row fc-recipe-row";
      row.dataset.recipeSearchText = recipeSearchText;
      row.dataset.recipeCategory = recipeCategoryText;
      const copy = document.createElement("span");
      copy.className = "fc-shopping-copy";
      const title = document.createElement("strong");
      title.textContent = recipe.title;
      const meta = document.createElement("small");
      meta.textContent = recipe.category || "Другое";
      copy.append(title, meta);
      const openRecipe = document.createElement("button");
      openRecipe.type = "button";
      openRecipe.className = "fc-small-button";
      openRecipe.textContent = "Открыть";
      openRecipe.addEventListener("click", () => {
        document.getElementById("recipe-detail-title").textContent = recipe.title;
        document.getElementById("recipe-detail-category").textContent = recipe.category || "Другое";
        document.getElementById("recipe-detail-ingredients").textContent = recipe.ingredients || "Ингредиенты не указаны.";
        const stepsView = document.getElementById("recipe-detail-instructions");
        stepsView.replaceChildren();
        const recipeSteps = String(recipe.instructions || "").replace(/\\n/g, "\n").split(/\r?\n/).map((step) => step.trim()).filter(Boolean);
        const progressKey = "fc-v2-recipe-step-progress:" + String(snapshot.current_user_id || "guest");
        const progressSignature = recipeSteps.join("\\n");
        let progressStore = {};
        try {
          const parsed = JSON.parse(window.localStorage.getItem(progressKey) || "{}");
          if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) progressStore = parsed;
        } catch (_) {}
        const savedProgress = progressStore[String(recipe.id)];
        const completedSteps = savedProgress && savedProgress.signature === progressSignature
          && Array.isArray(savedProgress.completed)
          ? new Set(savedProgress.completed.filter((index) => Number.isInteger(index) && index >= 0 && index < recipeSteps.length))
          : new Set();
        const persistStepProgress = () => {
          progressStore[String(recipe.id)] = {
            signature: progressSignature,
            completed: [...completedSteps].sort((a, b) => a - b)
          };
          const entries = Object.entries(progressStore).slice(-100);
          try { window.localStorage.setItem(progressKey, JSON.stringify(Object.fromEntries(entries))); } catch (_) {}
        };
        if (!recipeSteps.length) { const empty = document.createElement("p"); empty.className = "fc-form-hint"; empty.textContent = "Приготовление не добавлено."; stepsView.append(empty); }
        recipeSteps.forEach((step, index) => {
          const card = document.createElement("button"); card.type = "button"; card.className = "fc-recipe-step-card";
          const done = completedSteps.has(index);
          card.classList.toggle("is-done", done);
          card.setAttribute("aria-pressed", String(done));
          card.setAttribute("aria-label", "Шаг " + (index + 1) + (done ? ", выполнен" : ", не выполнен"));
          const heading = document.createElement("strong"); heading.textContent = "Шаг " + (index + 1);
          const content = document.createElement("span"); content.textContent = step;
          const check = document.createElement("span"); check.className = "fc-recipe-step-check"; check.textContent = "✓";
          check.hidden = !done;
          card.append(heading, content, check);
          card.addEventListener("click", () => {
            const nextDone = !completedSteps.has(index);
            if (nextDone) completedSteps.add(index); else completedSteps.delete(index);
            card.classList.toggle("is-done", nextDone);
            card.setAttribute("aria-pressed", String(nextDone));
            card.setAttribute("aria-label", "Шаг " + (index + 1) + (nextDone ? ", выполнен" : ", не выполнен"));
            check.hidden = !nextDone;
            persistStepProgress();
          });
          stepsView.append(card);
        });
        const editButton = document.getElementById("recipe-detail-edit");
        editButton.hidden = recipe.owner_id !== snapshot.current_user_id;
        editButton.dataset.recipeId = String(recipe.id);
        const deleteButton = document.getElementById("recipe-detail-delete");
        deleteButton.hidden = recipe.owner_id !== snapshot.current_user_id;
        deleteButton.dataset.recipeId = String(recipe.id);
        document.getElementById("recipe-detail-shopping").dataset.recipeId = String(recipe.id);
        document.getElementById("recipe-detail-menu").dataset.recipeId = String(recipe.id);
        document.getElementById("recipe-detail-dialog").showModal();
      });
      row.append(copy, openRecipe);
      recipeList.append(row);
    });
    applyRecipeFilters();
    const datedList = document.getElementById("dated-meals-list");
    datedList.replaceChildren();
    const datedMeals = mealData.dated || [];
    const datedMealsToggle = document.getElementById("dated-meals-show-all");
    if (datedMealsToggle) {
      datedMealsToggle.hidden = datedMeals.length <= 8;
      datedMealsToggle.textContent = state.showAllDatedMeals ? "Свернуть список" : "Показать все (" + datedMeals.length + ")";
      datedMealsToggle.setAttribute("aria-expanded", String(state.showAllDatedMeals));
      if (!datedMealsToggle.dataset.initialized) {
        datedMealsToggle.addEventListener("click", () => {
          state.showAllDatedMeals = !state.showAllDatedMeals;
          if (state.latestDashboardSnapshot) renderDashboard(state.latestDashboardSnapshot);
        });
        datedMealsToggle.dataset.initialized = "true";
      }
    }
    const mealTypeLabels = { breakfast: "Завтрак", lunch: "Обед", dinner: "Ужин", holiday: "Праздничный стол" };
    const visibleDatedMeals = state.showAllDatedMeals ? datedMeals : datedMeals.slice(0, 8);
    visibleDatedMeals.forEach((item) => {
      const row = document.createElement("div");
      row.className = "fc-dated-meal-row";
      const date = document.createElement("span");
      date.textContent = new Date(item.plan_date + "T12:00:00").toLocaleDateString("ru-RU", { day: "numeric", month: "short" }) +
        " · " + (mealTypeLabels[item.meal_type] || "Приём пищи");
      const title = document.createElement("strong");
      title.textContent = item.recipe_title || item.custom_title || "Блюдо";
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "fc-text-button";
      remove.textContent = "×";
      remove.setAttribute("aria-label", "Удалить блюдо: " + date.textContent + " — " + title.textContent);
      remove.addEventListener("click", async () => {
        remove.disabled = true;
        try {
          await apiRequest("/api/v2/meals/dated/" + item.plan_date + "/" + item.meal_type, { method: "DELETE" });
          await showDashboard();
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
          remove.disabled = false;
        }
      });
      row.append(date, title, remove);
      datedList.append(row);
    });

    window.FCV2Birthdays.render(snapshot, { apiRequest, showDashboard });

    window.FamilyCenterCalendar?.render({ snapshot, apiRequest, refreshDashboard: showDashboard });
    window.FCV2.updateFamilyHubSummaries(snapshot);
    window.FCV2.observeFamilyHubSummarySources();
    setSection(state.activeSection);
  };

    return renderDashboard;
  };
})();
