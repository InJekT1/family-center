(() => {
  window.FCV2NotificationPreferences = {
    create({ getContext }) {
      const $ = (id) => document.getElementById(id);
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
          try{await getContext().apiRequest("/api/v2/profile/notification-preferences",{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({categories})});status.textContent="Категории уведомлений сохранены.";}
          catch(error){status.textContent=error.message;}finally{b.disabled=false;}
        });
      
      
    }
  };
})();
