(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initTaskRenderer = function ({ apiRequest, state, todayLocalDate }) {
    if (!window.FCV2.todoRescheduleOutsideClickReady) {
      document.addEventListener("click", (event) => {
        if (event.target.closest(".fc-todo-reschedule-menu") ||
            event.target.closest(".fc-todo-time-badge")) return;
        document.querySelectorAll("[data-reschedule-menu]").forEach((menu) => {
          menu.hidden = true;
          menu.closest(".fc-todo-reschedule-menu")
            ?.querySelector(".fc-todo-reschedule")
            ?.setAttribute("aria-expanded", "false");
        });
      });
      window.FCV2.todoRescheduleOutsideClickReady = true;
    }
    return function renderTasks(snapshot) {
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
                title.addEventListener("click",openTitleEditor);
                row.querySelector(".fc-todo-time-badge")?.addEventListener("click",openDateEditor);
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
              const body=document.createElement("div");body.className="fc-todo-group-items";items.forEach(task=>body.append(makeRow(task,false)));section.append(body);
              if(key==="overdue"){
                const openBulk=document.createElement("button");openBulk.type="button";openBulk.className="fc-small-button fc-todo-bulk-open";openBulk.textContent="📅 Перенести";
                const panel=document.createElement("div");panel.className="fc-todo-bulk-reschedule";panel.hidden=true;
                const head=document.createElement("div");head.className="fc-todo-bulk-head";
                const caption=document.createElement("strong");caption.textContent="Перенос просроченных дел";
                const close=document.createElement("button");close.type="button";close.className="fc-text-button";close.textContent="✕";close.setAttribute("aria-label","Закрыть перенос");
                head.append(caption,close);
                const selection=document.createElement("div");selection.className="fc-todo-bulk-list";
                const checks=[];
                items.forEach(task=>{const label=document.createElement("label");const input=document.createElement("input");input.type="checkbox";input.checked=true;input.dataset.taskId=String(task.id);const title=document.createElement("span");title.textContent=task.title||"Без названия";label.append(input,title);selection.append(label);checks.push(input);});
                const actions=document.createElement("div");actions.className="fc-todo-bulk-actions";
                const selectAll=document.createElement("button");selectAll.type="button";selectAll.className="fc-text-button";selectAll.textContent="Снять выделение";
                const count=document.createElement("span");const updateCount=()=>{const selected=checks.filter(x=>x.checked).length;count.textContent="Выбрано: "+selected;submit.textContent="Перенести ("+selected+")";selectAll.textContent=selected===checks.length?"Снять выделение":"Выбрать все";submit.disabled=!selected;};checks.forEach(x=>x.addEventListener("change",updateCount));
                selectAll.addEventListener("click",()=>{const all=checks.every(x=>x.checked);checks.forEach(x=>x.checked=!all);updateCount();});
                actions.append(selectAll,count);
                const fields=document.createElement("div");fields.className="fc-todo-bulk-fields";
                const date=document.createElement("input");date.type="date";date.value=todayKey;date.setAttribute("aria-label","Новая дата");
                const time=document.createElement("input");time.type="time";time.setAttribute("aria-label","Новое время");
                const quick=document.createElement("div");quick.className="fc-todo-bulk-actions";
                const today=document.createElement("button");today.type="button";today.className="fc-text-button";today.textContent="Сегодня";today.addEventListener("click",()=>{date.value=todayKey;});
                const tomorrow=document.createElement("button");tomorrow.type="button";tomorrow.className="fc-text-button";tomorrow.textContent="Завтра";tomorrow.addEventListener("click",()=>{const d=new Date(todayKey+"T12:00:00");d.setDate(d.getDate()+1);date.value=dayKey(d);});
                quick.append(today,tomorrow);fields.append(date,time);
                const submit=document.createElement("button");submit.type="button";submit.className="fc-primary-button";submit.textContent="Перенести ("+items.length+")";
                submit.addEventListener("click",async()=>{const selected=checks.filter(x=>x.checked);if(!selected.length||!date.value)return;submit.disabled=true;const due=date.value+"T"+(time.value||"23:59")+":00";try{const results=await Promise.allSettled(selected.map(input=>apiRequest("/api/v2/tasks/"+encodeURIComponent(input.dataset.taskId),{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({due_at:due})})));const failed=results.filter(x=>x.status==="rejected");if(failed.length)showTodoError(new Error("Не удалось перенести "+failed.length+" дел. Остальные перенесены."));await renderTodayTodos();}catch(error){showTodoError(error);}finally{submit.disabled=false;}});
                close.addEventListener("click",()=>{panel.hidden=true;openBulk.setAttribute("aria-expanded","false");});
                openBulk.addEventListener("click",()=>{panel.hidden=!panel.hidden;openBulk.setAttribute("aria-expanded",String(!panel.hidden));});
                panel.append(head,selection,actions,fields,quick,submit);section.insertBefore(openBulk,body);section.insertBefore(panel,body);updateCount();
              }
              list.append(section);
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
      
    };
  };
})();
