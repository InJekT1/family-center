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
        url.searchParams.set('tab', targetId);
        url.searchParams.delete('close_month');
        history.replaceState({ ...(history.state || {}), tab: targetId }, '', url.pathname + url.search + url.hash);
      } catch (error) { console.warn('[Family Center] Не удалось обновить адрес вкладки', error); }
    }
    window.scrollTo({ top: 0, behavior: 'auto' });
    target.dispatchEvent(new CustomEvent('familycenter:tabshown', { bubbles: true }));
    return true;
  }
  window.showTab = activateTab;
  document.addEventListener('DOMContentLoaded', () => {
    const fromUrl = new URLSearchParams(location.search).get('tab');
    const initial = fromUrl || window.activeTabName || 'today';
    if (knownTabs.has(initial) && document.getElementById(initial)) activateTab(initial, null, false);
    else if (document.getElementById('today')) activateTab('today', null, false);
    document.querySelectorAll('.section').forEach(section => {
      if (!section.classList.contains('active')) section.setAttribute('aria-hidden','true');
    });
  });
  window.addEventListener('pageshow', () => {
    const tab = new URLSearchParams(location.search).get('tab');
    if (tab && knownTabs.has(tab) && document.getElementById(tab)) activateTab(tab, null, false);
  });
})();
