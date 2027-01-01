(() => {
  window.FCV2Medication = {
    create({ getContext, note, empty, loadAll }) {
      let courses=[], courseId=null, medicationMemberFilter="", medicationStateFilter="all", medicationCoursesExpanded=false;
      const $ = (id) => document.getElementById(id);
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
          if(!getContext())return;courseId=id;const course=courses.find(x=>x.id===id);$("medication-dose-panel").hidden=false;
          $("medication-active-title").textContent=(course?.medicine_name||"Курс")+" · "+(course?.member_name||"");
          try{const [data,adherence]=await Promise.all([
            getContext().apiRequest("/api/v2/health/medication-courses/"+id+"/doses"),
            getContext().apiRequest("/api/v2/health/medication-courses/"+id+"/adherence")
          ]);if(courseId!==id)return;
            const list=$("medication-dose-list");list.replaceChildren();
            (data.items||[]).forEach(dose=>{const row=document.createElement("div");row.className="fc-finance-row";const copy=document.createElement("span"),title=document.createElement("strong"),meta=document.createElement("small");
              title.textContent=dose.state==="taken"?"Принято":"Пропущено";meta.textContent=new Date(dose.scheduled_at).toLocaleString("ru-RU")+(dose.note?" · "+dose.note:"");copy.append(title,meta);row.append(copy);
              if(dose.can_delete){const remove=document.createElement("button");remove.type="button";remove.className="fc-text-button";remove.textContent="Отменить";remove.setAttribute("aria-label","Удалить отметку о приёме");remove.addEventListener("click",async()=>{if(!window.confirm("Удалить эту отметку о приёме?"))return;remove.disabled=true;try{await getContext().apiRequest("/api/v2/health/medication-courses/"+id+"/doses/"+dose.id,{method:"DELETE"});await openCourse(id);}catch(error){note(error.message);remove.disabled=false;}});row.append(remove);}
              list.append(row);});
            const doses=data.items||[];const taken=doses.filter(x=>x.state==="taken").length;const skipped=doses.filter(x=>x.state==="skipped").length;
            const summary=$("medication-dose-summary");if(summary)summary.textContent="Отметок: "+doses.length+" · принято: "+taken+" · пропущено: "+skipped+
              " · просрочено без отметки: "+Number(adherence.unrecorded_overdue_count||0)+
              " · выполнение: "+(adherence.adherence_percent===null?"пока нет данных":adherence.adherence_percent+"%");
            if(!data.items?.length)empty(list,"Отметок пока нет.");
          }catch(error){note(error.message);}
        }
      
        $("medication-courses-toggle")?.addEventListener("click",()=>{medicationCoursesExpanded=!medicationCoursesExpanded;renderCourses({items:courses});});
      
        $("medication-course-form")?.addEventListener("submit",async e=>{
          e.preventDefault();const form=e.currentTarget,b=form.querySelector("button[type=submit]");b.disabled=true;
          const data=Object.fromEntries(new FormData(form));data.schedule=data.schedule.split(",").map(x=>x.trim()).filter(Boolean);data.end_date=data.end_date||null;data.is_shared=form.elements.is_shared.checked;
          const editId=form.dataset.editId;const method=editId?"PATCH":"POST";const url=editId?"/api/v2/health/medication-courses/"+editId:"/api/v2/health/medication-courses";
          try{await getContext().apiRequest(url,{method,headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});form.reset();delete form.dataset.editId;form.querySelector("button[type=submit]").textContent="Сохранить курс";await loadAll();note(editId?"Курс обновлён.":"Курс добавлен.");}
          catch(error){note(error.message);}finally{b.disabled=false;}
        });
        $("medication-dose-form")?.addEventListener("submit",async e=>{
          e.preventDefault();if(!courseId)return;const form=e.currentTarget,b=form.querySelector("button[type=submit]");b.disabled=true;
          const data=Object.fromEntries(new FormData(form));
          try{await getContext().apiRequest("/api/v2/health/medication-courses/"+courseId+"/doses",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});form.reset();await openCourse(courseId);note("Отметка о приёме сохранена.");}
          catch(error){note(error.message);}finally{b.disabled=false;}
        });
      
      return { setCourses(data) { renderCourses(data); } };
    }
  };
})();
