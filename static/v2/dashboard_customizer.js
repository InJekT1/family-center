(() => {
  "use strict";
  const KEY = "fc-v2-dashboard-layout";
  const labels = {
    "today-priority-card": "Важные дела", "today-todos-card": "Дела на сегодня", "birthdays-card": "Дни рождения",
    "calendar-card": "Семейный календарь", "finance-card": "Финансы", "shopping-card": "Покупки",
    "meals-card": "Меню и рецепты", "health-card": "Здоровье", "medication-card": "Лекарства",
    "vehicle-card": "Автомобиль", "storage-card": "Дом и вещи", "family-chat-card": "Семейный чат",
    "family-status-card": "Статусы семьи", "english-card": "Английский"
  };
  const read = () => { try { return JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (_) { return {}; } };
  const save = (state) => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (_) {} };
  const init = () => {
    const grid = document.querySelector(".fc-grid");
    if (!grid || grid.dataset.compactUxReady) return;
    grid.dataset.compactUxReady = "1";
    const cards = () => Array.from(grid.querySelectorAll(":scope > article.fc-card:not(#english-card)")).map((card, index) => {
      if (!card.id && !card.dataset.fcUxKey) { const title=card.querySelector(".fc-card-title")?.textContent?.trim() || "card"; card.dataset.fcUxKey="fc-card-"+index+"-"+title.toLowerCase().replace(/[^a-zа-я0-9]+/gi,"-").replace(/^-|-$/g,""); } return card;
    });
    const hasSavedLayout = (() => { try { return localStorage.getItem(KEY) !== null; } catch (_) { return false; } })();
    const state = read();
    state.hidden = Array.isArray(state.hidden) ? state.hidden.filter(id => id !== "english-card") : [];
    state.collapsed = Array.isArray(state.collapsed) ? state.collapsed : [];
    state.order = Array.isArray(state.order) ? state.order : [];
    state.compact = hasSavedLayout ? Boolean(state.compact) : true;
    state.layout = ["essential", "all", "custom"].includes(state.layout) ? state.layout : (hasSavedLayout ? "custom" : "essential");
    const keyOf = (card) => card.id || card.dataset.fcUxKey;
    const essentialTodayCards = new Set(["today-priority-card", "today-fund-balances", "today-quick-add", "today-todos-card", "finance-card", "shopping-card"]);
    if (!hasSavedLayout) {
      state.hidden = cards().filter(card => card.dataset.section === "today" && !essentialTodayCards.has(card.id)).map(keyOf);
    } else if (state.layout === "essential") {
      // Older essential layouts hid the two most useful Today cards by default.
      state.hidden = state.hidden.filter(id => id !== "today-priority-card" && id !== "today-fund-balances");
    }
    const originalOrder = cards().map(keyOf);
    const toolbar = document.createElement("section");
    toolbar.className = "fc-dashboard-customizer";
    toolbar.innerHTML = '<div class="fc-customizer-top"><div><strong>Моя главная</strong><small>Скрывайте лишнее и меняйте порядок карточек</small></div><button type="button" class="fc-small-button" aria-expanded="false">Настроить</button></div><div class="fc-customizer-panel" hidden><div class="fc-customizer-presets"><button type="button" class="fc-small-button" data-layout="essential">Только важное</button><button type="button" class="fc-small-button" data-layout="all">Показать всё</button><button type="button" class="fc-small-button" data-collapse="all">Свернуть карточки</button><button type="button" class="fc-small-button" data-collapse="none">Развернуть карточки</button><button type="button" class="fc-small-button" data-compact-toggle aria-pressed="false">Компактный вид</button></div><label class="fc-customizer-search-label">Найти карточку<input class="fc-customizer-search" type="search" maxlength="80" placeholder="Например, финансы или здоровье"></label><p class="fc-customizer-count" aria-live="polite"></p><div class="fc-customizer-items"></div><button type="button" class="fc-small-button fc-customizer-reset">Сбросить расположение</button></div>';
    grid.parentNode.insertBefore(toolbar, grid);
    const panel = toolbar.querySelector(".fc-customizer-panel");
    const trigger = toolbar.querySelector(".fc-customizer-top button");
    trigger.addEventListener("click", () => { panel.hidden = !panel.hidden; trigger.setAttribute("aria-expanded", String(!panel.hidden)); trigger.textContent = panel.hidden ? "Настроить" : "Готово"; });
    let cardSearch = "";
    const searchInput = toolbar.querySelector(".fc-customizer-search");
    searchInput.addEventListener("input", () => { cardSearch = searchInput.value.trim().toLocaleLowerCase("ru-RU"); renderOptions(); });
    const renderOptions = () => {
      const holder = toolbar.querySelector(".fc-customizer-items");
      const allCards = cards();
      const filteredCards = allCards.filter(card => [labels[card.id] || "", card.querySelector(".fc-card-title")?.textContent || "", card.textContent || ""].join(" ").toLocaleLowerCase("ru-RU").includes(cardSearch));
      const count = toolbar.querySelector(".fc-customizer-count");
      if (count) count.textContent = "Найдено " + filteredCards.length + " из " + allCards.length + " карточек · скрыто " + state.hidden.length;
      holder.replaceChildren();
      filteredCards.forEach((card) => {
        const index = allCards.indexOf(card);
        const id = keyOf(card) || "card-" + index;
        const name = labels[card.id] || card.querySelector(".fc-card-title")?.textContent?.trim() || "Карточка";
        const row = document.createElement("div"); row.className = "fc-customizer-row";
        const label = document.createElement("label");
        const check = document.createElement("input"); check.type = "checkbox"; check.checked = !state.hidden?.includes(id);
        check.addEventListener("change", () => { state.hidden = state.hidden || []; state.hidden = check.checked ? state.hidden.filter(x => x !== id) : Array.from(new Set([...state.hidden, id])); apply(); save(state); });
        label.append(check, document.createTextNode(name));
        const actions = document.createElement("div"); actions.className = "fc-customizer-move";
        [["↑","Вверх",-1],["↓","Вниз",1]].forEach(([glyph,title,delta]) => {
          const btn = document.createElement("button"); btn.type="button"; btn.textContent=glyph; btn.title=title; btn.setAttribute("aria-label",title+" "+name); btn.disabled=(delta<0&&index===0)||(delta>0&&index===cards().length-1);
          btn.addEventListener("click", () => { const list=cards(); const target=list[index+delta]; if(!target)return; if(delta<0)grid.insertBefore(card,target); else grid.insertBefore(target,card); state.order=cards().map(keyOf).filter(Boolean); save(state); renderOptions(); });
          actions.append(btn);
        });
        row.append(label,actions); holder.append(row);
      });
    };
    const apply = () => {
      grid.classList.toggle("fc-compact-mode", state.compact);
      const compactToggle = toolbar.querySelector("[data-compact-toggle]");
      if (compactToggle) {
        compactToggle.setAttribute("aria-pressed", String(state.compact));
        compactToggle.textContent = state.compact ? "Обычный размер" : "Компактный вид";
      }
      toolbar.querySelectorAll("[data-layout]").forEach(button => button.setAttribute("aria-pressed", String(state.layout === button.dataset.layout)));
      cards().forEach(card => { const key = card.id || card.dataset.fcUxKey; card.classList.toggle("fc-user-hidden", Boolean(state.hidden?.includes(key))); card.classList.toggle("fc-user-collapsed", Boolean(state.collapsed?.includes(key))); });
      if (Array.isArray(state.order)) state.order.forEach(id => { const card=cards().find(c=>(c.id || c.dataset.fcUxKey)===id); if(card)grid.appendChild(card); });
      const activeSection = document.documentElement.dataset.fcSection;
      if (activeSection && typeof window.FCV2SetSection === "function") window.FCV2SetSection(activeSection);
    };
    toolbar.querySelectorAll("[data-collapse]").forEach(button => button.addEventListener("click", () => {
      const collapse = button.dataset.collapse === "all";
      state.collapsed = collapse ? cards().map(keyOf) : [];
      state.collapsed = collapse ? cards().map(keyOf) : [];
      cards().forEach(card => {
        card.classList.toggle("fc-user-collapsed", collapse);
        const control = card.querySelector(".fc-card-collapse");
        if (control) {
          const label = labels[card.id] || card.querySelector(".fc-card-title")?.textContent?.trim() || "карточку";
          control.textContent = collapse ? "＋" : "−";
          control.setAttribute("aria-expanded", String(!collapse));
          control.setAttribute("aria-label", (collapse ? "Развернуть " : "Свернуть ") + label);
          control.title = (collapse ? "Развернуть " : "Свернуть ") + label;
        }
      });
      save(state);
    }));
    toolbar.querySelector("[data-compact-toggle]").addEventListener("click", () => {
      state.compact = !state.compact;
      apply();
      save(state);
    });
    toolbar.querySelectorAll("[data-layout]").forEach(button => button.addEventListener("click", () => {
      if (button.dataset.layout === "essential") {
        state.hidden = cards().filter(card => card.dataset.section === "today" && !essentialTodayCards.has(card.id)).map(keyOf);
        state.layout = "essential";
      } else {
        state.hidden = [];
        state.layout = "all";
      }
      apply(); save(state); renderOptions();
    }));
    toolbar.querySelector(".fc-customizer-reset").addEventListener("click", () => {
      state.hidden=[]; state.collapsed=[]; state.order=[]; state.compact=false; state.layout="all";
      originalOrder.forEach(id => { const card=cards().find(item=>keyOf(item)===id); if(card)grid.appendChild(card); });
      apply(); save(state); renderOptions();
    });
    const noCollapseCardIds = new Set(["today-fund-balances", "today-todos-card"]);
    cards().forEach(card => {
      if (noCollapseCardIds.has(card.id)) {
        card.classList.remove("fc-user-collapsed");
        state.collapsed = (state.collapsed || []).filter(id => id !== card.id);
        card.querySelectorAll(".fc-card-collapse").forEach(control => control.remove());
        return;
      }
      const head=card.querySelector(".fc-card-head"); if(!head) return;
      const initiallyCollapsed = Boolean(state.collapsed?.includes(card.id || card.dataset.fcUxKey));
      const cardLabel = labels[card.id]||card.querySelector(".fc-card-title")?.textContent?.trim()||"карточку";
      const btn=document.createElement("button"); btn.type="button"; btn.className="fc-card-collapse"; btn.textContent=initiallyCollapsed?"＋":"−"; btn.title=initiallyCollapsed?"Развернуть карточку":"Свернуть карточку"; btn.setAttribute("aria-expanded",String(!initiallyCollapsed)); btn.setAttribute("aria-label",(initiallyCollapsed?"Развернуть ":"Свернуть ")+cardLabel);
      btn.addEventListener("click",()=>{state.collapsed=state.collapsed||[]; const is=state.collapsed.includes(card.id || card.dataset.fcUxKey); state.collapsed=is?state.collapsed.filter(x=>x!==(card.id || card.dataset.fcUxKey)):[...state.collapsed,(card.id || card.dataset.fcUxKey)]; card.classList.toggle("fc-user-collapsed",!is); btn.textContent=is?"−":"＋"; btn.setAttribute("aria-expanded",String(is)); btn.title=is?"Свернуть карточку":"Развернуть карточку"; btn.setAttribute("aria-label",(is?"Свернуть ":"Развернуть ")+cardLabel); save(state);});
      head.append(btn);
    });
    apply(); renderOptions(); save(state);
  };
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
  const observer=new MutationObserver(()=>{if(!document.getElementById("dashboard-content")?.hidden)init();});
  const content=document.getElementById("dashboard-content"); if(content)observer.observe(content,{attributes:true,attributeFilter:["hidden"]});
})();