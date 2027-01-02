(() => {
  "use strict";
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initTodayLifecycle = function ({ refreshButton, refresh, showDashboard, dashboard, workspaceAccess, state }) {
    refreshButton?.addEventListener("click", () => {
      refresh().catch(error => {
        if (window.FCV2.dashboardNote) window.FCV2.dashboardNote.textContent = error.message;
      });
    });

    // iOS PWA pull-to-refresh: only claim a downward gesture at the page top.
    if (!window.FCV2.pullToRefreshReady) {
      const indicator = document.createElement("div");
      indicator.className = "fc-pull-refresh";
      indicator.setAttribute("role", "status");
      indicator.setAttribute("aria-live", "polite");
      indicator.innerHTML = '<span class="fc-pull-refresh-spinner" aria-hidden="true">↻</span><span data-pull-refresh-label>Потяните для обновления</span>';
      document.body.append(indicator);
      const label = indicator.querySelector("[data-pull-refresh-label]");
      const threshold = 72;
      let startY = 0;
      let pullDistance = 0;
      let tracking = false;
      let refreshing = false;

      const atPageTop = () => window.scrollY <= 0 && document.documentElement.scrollTop <= 0;
      const blocked = () => Boolean(
        dashboard?.hidden ||
        document.querySelector("dialog[open]") ||
        document.querySelector(".fc-english-app:not([hidden])")
      );
      const resetGesture = () => {
        tracking = false;
        pullDistance = 0;
        indicator.classList.remove("is-visible");
        indicator.style.transform = "";
        if (!refreshing) indicator.classList.remove("is-refreshing");
      };
      const start = (event) => {
        if (refreshing || event.touches.length !== 1 || !atPageTop() || blocked()) {
          tracking = false;
          return;
        }
        if (event.target.closest("input, textarea, select, button, a, [contenteditable='true'], .fc-english-app")) {
          tracking = false;
          return;
        }
        startY = event.touches[0].clientY;
        pullDistance = 0;
        tracking = true;
      };
      const move = (event) => {
        if (!tracking || refreshing || event.touches.length !== 1 || !atPageTop() || blocked()) {
          if (tracking) resetGesture();
          return;
        }
        const distance = Math.max(0, event.touches[0].clientY - startY);
        if (distance <= 0) {
          resetGesture();
          return;
        }
        pullDistance = Math.min(distance, 112);
        if (event.cancelable) event.preventDefault();
        indicator.classList.add("is-visible");
        label.textContent = pullDistance >= threshold
          ? "↻ Отпустите для обновления"
          : "↻ Потяните для обновления";
        indicator.style.transform = "translate(-50%, " + Math.min(0, -42 + pullDistance * 0.58) + "px)";
      };
      const end = async () => {
        if (!tracking) return;
        const shouldRefresh = pullDistance >= threshold && atPageTop() && !blocked();
        tracking = false;
        if (!shouldRefresh || refreshing) {
          resetGesture();
          indicator.style.transform = "";
          return;
        }
        refreshing = true;
        indicator.classList.add("is-visible", "is-refreshing");
        label.textContent = "Обновляем…";
        indicator.style.transform = "";
        try {
          await refresh();
        } catch (error) {
          if (window.FCV2.dashboardNote) window.FCV2.dashboardNote.textContent = error.message;
        } finally {
          refreshing = false;
          window.setTimeout(() => {
            indicator.classList.remove("is-visible", "is-refreshing");
            indicator.style.transform = "";
            label.textContent = "Потяните для обновления";
          }, 350);
        }
      };
      document.addEventListener("touchstart", start, { passive: true });
      document.addEventListener("touchmove", move, { passive: false });
      document.addEventListener("touchend", end, { passive: true });
      document.addEventListener("touchcancel", resetGesture, { passive: true });
      window.FCV2.pullToRefreshReady = true;
    }

    document.addEventListener("fc-workspace-access-changed", () => {
      workspaceAccess.workspaceOptionsLoaded = false;
      showDashboard().catch(error => {
        const note = document.getElementById("dashboard-note");
        if (note) note.textContent = error.message;
      });
    });
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "visible" && !dashboard.hidden && Date.now() - state.lastSuccessfulRefreshAt > 20000) {
        workspaceAccess.workspaceOptionsLoaded = false;
        refresh({ quiet: true, background: true }).catch(error => {
          if (window.FCV2.dashboardNote) window.FCV2.dashboardNote.textContent = error.message;
        });
      }
    });
  };
})();
