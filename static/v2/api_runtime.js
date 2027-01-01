(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initApiRuntime = function ({ state }) {
    let csrfToken = "";
    const getCsrf = async () => {
      const response = await fetch("/api/v2/auth/csrf", { credentials: "same-origin" });
      if (!response.ok) throw new Error("Не удалось подготовить безопасное соединение.");
      const data = await response.json();
      csrfToken = data.csrf_token;
    };
    const apiRequest = async (url, options = {}) => {
      const workspaceHeader = state.selectedWorkspaceOwnerId
        ? { "X-Workspace-Owner-ID": String(state.selectedWorkspaceOwnerId) } : {};
      const response = await fetch(url, {
        credentials: "same-origin",
        ...options,
        headers: { ...workspaceHeader, ...(options.headers || {}), ...(options.method && options.method !== "GET" ? { "X-CSRF-Token": csrfToken } : {}) }
      });
      if (!response.ok) {
        let detail = "";
        try {
          const data = await response.json();
          detail = typeof data.detail === "string" ? data.detail : data.detail ? JSON.stringify(data.detail) : "";
        } catch (_) {
          detail = await response.text().catch(() => "");
        }
        const method = String(options.method || "GET").toUpperCase();
        const fallback = method === "GET" ? "Не удалось загрузить данные." : "Не удалось сохранить изменения.";
        throw new Error("HTTP " + response.status + (detail ? ": " + detail : ": " + fallback));
      }
      return response.status === 204 ? null : response.json();
    };
    return { getCsrf, apiRequest, getCsrfToken: () => csrfToken };
  };
})();
