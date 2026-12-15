/* Family Center navigation guard and accessibility helpers */
(() => {
  'use strict';
  document.documentElement.classList.add('fc-shopping-js');
  const knownTabs = new Set(['today','shopping','budget','tasks','chat','auto','english','health','storage','profile','settings']);
  const moreTabs = new Set(['budget','auto','english','health','storage','profile','settings']);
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
        } else if (url.searchParams.has('close_month')) {
          url.searchParams.delete('close_month');
          history.replaceState({ ...(history.state || {}), tab: targetId }, '', url.pathname + url.search + url.hash);
        }
      } catch (error) { console.warn('[Family Center] Не удалось обновить адрес вкладки', error); }
    }
    window.scrollTo({ top: 0, behavior: 'auto' });
    target.dispatchEvent(new CustomEvent('familycenter:tabshown', { bubbles: true }));
    return true;
  }
  window.showTab = activateTab;
  const shoppingViews = new Set(['list', 'history', 'mealplan', 'recipes']);
  function switchShoppingView(viewName) {
    const requested = String(viewName || 'list');
    const targetView = shoppingViews.has(requested) ? requested : 'list';
    const panel = document.querySelector('[data-shopping-view="' + targetView + '"]');
    if (!panel) return false;
    document.querySelectorAll('#shopping [data-shopping-view]').forEach(view => {
      const active = view === panel;
      view.hidden = !active;
      view.classList.toggle('active', active);
    });
    document.querySelectorAll('#shopping [data-shopping-tab]').forEach(tab => {
      const active = tab.dataset.shoppingTab === targetView;
      tab.classList.toggle('active', active);
      tab.setAttribute('aria-selected', String(active));
      tab.tabIndex = active ? 0 : -1;
    });
    window.activeShoppingView = targetView;
    return true;
  }
  window.switchShoppingView = switchShoppingView;
  document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('shopping')) switchShoppingView('list');
  });

  const sectionMeta = {
    shopping: { icon: '🛒', eyebrow: 'ПЛАНИРОВАНИЕ', title: 'Покупки', description: 'Список продуктов, меню и расходы на покупки.' },
    budget: { icon: '💰', eyebrow: 'ФИНАНСЫ', title: 'Семейный бюджет', description: 'Доходы, расходы, обязательные платежи и накопления.' },
    tasks: { icon: '📅', eyebrow: 'СЕМЕЙНЫЕ ДЕЛА', title: 'Дела и расписание', description: 'Задачи, напоминания и важные даты семьи.' },
    chat: { icon: '💬', eyebrow: 'ОБЩЕНИЕ', title: 'Семейный чат', description: 'Сообщения и общение с участниками семьи.' },
    auto: { icon: '🚗', eyebrow: 'ОБСЛУЖИВАНИЕ', title: 'Автомобиль', description: 'Пробег, обслуживание и расходы на автомобиль.' },
    english: { icon: '🇬🇧', eyebrow: 'ОБУЧЕНИЕ', title: 'Английский язык', description: 'Уроки, практика и отслеживание прогресса.' },
    health: { icon: '🩺', eyebrow: 'ЗДОРОВЬЕ', title: 'Здоровье семьи', description: 'Медицинские записи, лечение и визиты к врачу.' },
    storage: { icon: '📦', eyebrow: 'ДОМ', title: 'Хранение вещей', description: 'Каталог вещей и мест их хранения.' },
    profile: { icon: '👤', eyebrow: 'АККАУНТ', title: 'Профиль', description: 'Личные данные и участие в семье.' },
    settings: { icon: '⚙️', eyebrow: 'ПРИЛОЖЕНИЕ', title: 'Настройки', description: 'Внешний вид, уведомления и параметры приложения.' }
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
      eyebrow.textContent = meta.eyebrow;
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

  const modalFocusReturn = new WeakMap();
  const focusableSelector = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
  function syncModalAccessibility(modal) {
    const isOpen = modal.classList.contains('open');
    const dialog = modal.querySelector('.sheet') || modal;
    modal.setAttribute('aria-hidden', isOpen ? 'false' : 'true');
    document.querySelectorAll('[aria-controls]').forEach(trigger => {
      if (trigger.getAttribute('aria-controls') === modal.id) {
        trigger.setAttribute('aria-expanded', String(isOpen));
      }
    });
    dialog.setAttribute('role', 'dialog');
    dialog.setAttribute('aria-modal', 'true');
    if (!dialog.hasAttribute('tabindex')) dialog.setAttribute('tabindex', '-1');
    const heading = dialog.querySelector('h1, h2, h3, [role="heading"]');
    if (heading) {
      if (!heading.id) heading.id = 'fc-dialog-title-' + Math.random().toString(36).slice(2, 10);
      dialog.setAttribute('aria-labelledby', heading.id);
    }
    const wasOpen = modal.dataset.fcWasOpen === '1';
    if (isOpen && !wasOpen) {
      modalFocusReturn.set(modal, document.activeElement);
      const first = dialog.querySelector(focusableSelector);
      (first || dialog).focus({ preventScroll: true });
    } else if (!isOpen && wasOpen) {
      const previous = modalFocusReturn.get(modal);
      if (previous && previous.isConnected && typeof previous.focus === 'function') previous.focus({ preventScroll: true });
    }
    modal.dataset.fcWasOpen = isOpen ? '1' : '0';
  }
  function setupAccessibleModals() {
    document.querySelectorAll('.modal-backdrop').forEach(modal => {
      modal.dataset.fcWasOpen = modal.classList.contains('open') ? '1' : '0';
      syncModalAccessibility(modal);
      new MutationObserver(() => syncModalAccessibility(modal)).observe(modal, {
        attributes: true,
        attributeFilter: ['class']
      });
    });
  }
  document.addEventListener('keydown', event => {
    const openModals = Array.from(document.querySelectorAll('.modal-backdrop.open'));
    const modal = openModals[openModals.length - 1];
    if (!modal) return;
    const dialog = modal.querySelector('.sheet') || modal;
    if (event.key === 'Escape') {
      event.preventDefault();
      if (typeof window.closeSheet === 'function' && modal.id) window.closeSheet(modal.id);
      else modal.classList.remove('open');
      return;
    }
    if (event.key === 'Tab') {
      const focusable = Array.from(dialog.querySelectorAll(focusableSelector))
        .filter(element => element.getClientRects().length > 0);
      if (!focusable.length) {
        event.preventDefault();
        dialog.focus();
        return;
      }
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && (document.activeElement === first || !dialog.contains(document.activeElement))) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (document.activeElement === last || !dialog.contains(document.activeElement))) {
        event.preventDefault();
        first.focus();
      }
    }
  });
  document.addEventListener('DOMContentLoaded', setupAccessibleModals);
})();
