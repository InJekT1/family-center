/* Family Center navigation guard and accessibility helpers */
(() => {
  'use strict';
  const knownTabs = new Set(['today','shopping','budget','tasks','chat','auto','english','health','storage','settings']);
  const moreTabs = new Set(['budget','auto','english','health','storage','settings']);
  function activateTab(tabId, btnEl, writeUrl = true) {
    const requested = String(tabId || 'today');
    const targetId = knownTabs.has(requested) ? requested : 'today';
    const target = document.getElementById(targetId);
    if (!target) {
      console.warn('[Family Center] Не найден раздел:', targetId);
      return false;
    }
    document.querySelectorAll('.section').forEach(section => {
      section.classList.toggle('active', section === target);
      section.setAttribute('aria-hidden', section === target ? 'false' : 'true');
    });
    document.querySelectorAll('.bottom-nav .nav-item').forEach(button => {
      button.classList.remove('active');
      button.removeAttribute('aria-current');
    });
    let activeButton = btnEl && btnEl.classList.contains('nav-item') ? btnEl : document.getElementById('nav-' + targetId);
    if (!activeButton && moreTabs.has(targetId)) activeButton = document.getElementById('nav-more');
    if (activeButton) {
      activeButton.classList.add('active');
      activeButton.setAttribute('aria-current','page');
    }
    try { activeTabName = targetId; } catch (error) { /* standalone page fallback */ }
    window.activeTabName = targetId;
    if (writeUrl) {
      try {
        const url = new URL(window.location.href);
        const currentTab = url.searchParams.get('tab');
        if (currentTab !== targetId) {
          url.searchParams.set('tab', targetId);
          url.searchParams.delete('close_month');
          history.pushState({ ...(history.state || {}), tab: targetId }, '', url.pathname + url.search + url.hash);
        }
      } catch (error) { console.warn('[Family Center] Не удалось обновить адрес вкладки', error); }
    }
    window.scrollTo({ top: 0, behavior: 'auto' });
    target.dispatchEvent(new CustomEvent('familycenter:tabshown', { bubbles: true }));
    return true;
  }
  window.showTab = activateTab;
  const sectionMeta = {
    shopping: { icon: '🛒', title: 'Покупки', description: 'Семейный список покупок, товары и расходы на повседневные нужды.' },
    budget: { icon: '💰', title: 'Семейный бюджет', description: 'Доходы, расходы, накопления и совместное планирование денег.' },
    tasks: { icon: '📅', title: 'Дела и расписание', description: 'Задачи, напоминания и общие семейные планы.' },
    chat: { icon: '💬', title: 'Семейный чат', description: 'Общение и сообщения внутри вашей семьи.' },
    auto: { icon: '🚗', title: 'Автомобиль', description: 'Пробег, обслуживание, расходы и планы по автомобилю.' },
    english: { icon: '🇬🇧', title: 'Английский язык', description: 'Последовательное обучение, практика и отслеживание прогресса.' },
    health: { icon: '🩺', title: 'Здоровье семьи', description: 'Медицинские записи, назначения, визиты и напоминания.' },
    storage: { icon: '📦', title: 'Хранение вещей', description: 'Каталог вещей и мест хранения с быстрым поиском.' },
    settings: { icon: '⚙️', title: 'Профиль и семья', description: 'Настройки аккаунта, семейные участники, доступы и архивы.' }
  };
  function addSectionHeadings() {
    Object.entries(sectionMeta).forEach(([id, meta]) => {
      const section = document.getElementById(id);
      if (!section || section.querySelector(':scope > .fc-section-heading')) return;
      const heading = document.createElement('header');
      heading.className = 'fc-section-heading';
      const icon = document.createElement('div');
      icon.className = 'fc-section-icon';
      icon.setAttribute('aria-hidden', 'true');
      icon.textContent = meta.icon;
      const copy = document.createElement('div');
      copy.className = 'fc-section-copy';
      const eyebrow = document.createElement('div');
      eyebrow.className = 'fc-section-eyebrow';
      eyebrow.textContent = 'Семейный центр';
      const title = document.createElement('h1');
      title.className = 'fc-section-title';
      title.textContent = meta.title;
      const description = document.createElement('p');
      description.className = 'fc-section-description';
      description.textContent = meta.description;
      copy.append(eyebrow, title, description);
      heading.append(icon, copy);
      section.insertBefore(heading, section.firstChild);
    });
  }
  document.addEventListener('DOMContentLoaded', () => {
    addSectionHeadings();
    const fromUrl = new URLSearchParams(location.search).get('tab');
    const initial = fromUrl || window.activeTabName || 'today';
    if (knownTabs.has(initial) && document.getElementById(initial)) activateTab(initial, null, false);
    else if (document.getElementById('today')) activateTab('today', null, false);
    document.querySelectorAll('.section').forEach(section => {
      if (!section.classList.contains('active')) section.setAttribute('aria-hidden','true');
    });
  });
  function syncTabFromLocation() {
    const requested = new URLSearchParams(window.location.search).get('tab');
    const tab = requested && knownTabs.has(requested) && document.getElementById(requested)
      ? requested
      : (document.getElementById('today') ? 'today' : null);
    if (tab) activateTab(tab, null, false);
  }
  window.addEventListener('pageshow', syncTabFromLocation);
  window.addEventListener('popstate', syncTabFromLocation);
})();
