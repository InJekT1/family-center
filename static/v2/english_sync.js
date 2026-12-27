(() => {
  const statusNode = document.getElementById("english-sync-status");
  if (!statusNode) return;
  const allowedKey = (key, userId) => {
    const id = String(userId);
    return key === "fc-v2-english-progress-v3:" + id ||
      key === "fc-v2-english-assessments:" + id ||
      key === "fc-v2-english-practice-v1:" + id ||
      key === "fc-v2-english-practice-skills:" + id ||
      key.startsWith("fc-v2-english-practice-skills:" + id + ":") ||
      key.startsWith("fc-v2-english-writing-a2:" + id + ":");
  };
  const normalizeCompletedDates = (values) => {
    const valid = new Set();
    (Array.isArray(values) ? values : []).forEach((day) => {
      if (typeof day !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(day)) return;
      const parsed = new Date(day + "T00:00:00.000Z");
      if (Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === day) valid.add(day);
    });
    return [...valid].sort().slice(-365);
  };
  const merge = (left, right, path = "") => {
    if (left && right && typeof left === "object" && typeof right === "object") {
      if (Array.isArray(left) && Array.isArray(right)) {
        if (path === "completedDates") return normalizeCompletedDates([...left, ...right]);
        if (path === "readingDictionary") {
          const values = new Map();
          [...left, ...right].forEach((item) => {
            if (!item || typeof item.en !== "string") return;
            const key = item.en.trim().toLowerCase();
            const previous = values.get(key);
            if (!previous || String(item.savedAt || "") >= String(previous.savedAt || "")) values.set(key, item);
          });
          return [...values.values()].slice(-1000);
        }
        const values = [...left];
        const seen = new Set(values.map((item) => JSON.stringify(item)));
        right.forEach((item) => {
          const key = JSON.stringify(item);
          if (!seen.has(key)) { values.push(item); seen.add(key); }
        });
        return values.slice(-10000);
      }
      if (!Array.isArray(left) && !Array.isArray(right)) {
        const result = { ...left };
        Object.keys(right).forEach((key) => { result[key] = key in result ? merge(result[key], right[key], key) : right[key]; });
        return result;
      }
    }
    if (typeof left === "number" && typeof right === "number") return Math.max(left, right);
    return right;
  };
  const collect = (userId) => {
    const records = {};
    for (let i = 0; i < localStorage.length; i += 1) {
      const key = localStorage.key(i);
      if (key && allowedKey(key, userId)) records[key] = localStorage.getItem(key);
    }
    return records;
  };
  const parse = (value) => {
    try { return JSON.parse(value); } catch (_) { return value; }
  };
  const serialize = (value, wasJson) => typeof value === "string" && !wasJson ? value : JSON.stringify(value);
  let ready = false, starting = false, revision = 0, pending = false, dirty = false;
  let timer = null, retryTimer = null, userId = null;
  const nativeSetItem = Storage.prototype.setItem;
  const push = async () => {
    if (!ready) return;
    if (pending) { dirty = true; return; }
    pending = true;
    dirty = false;
    try {
      const csrfResponse = await fetch("/api/v2/auth/csrf", { credentials: "same-origin" });
      if (!csrfResponse.ok) throw new Error("csrf");
      const csrf = (await csrfResponse.json()).csrf_token;
      const response = await fetch("/api/v2/english/progress", {
        method: "PUT", credentials: "same-origin",
        headers: { "Content-Type": "application/json", "x-csrf-token": csrf },
        body: JSON.stringify({ revision, records: collect(userId) })
      });
      if (!response.ok) throw new Error("save");
      const data = await response.json();
      revision = data.revision;
      statusNode.textContent = "Синхронизировано между устройствами · обновлено " + new Date(data.updated_at).toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" });
    } catch (_) {
      statusNode.textContent = "Нет связи с синхронизацией. Прогресс пока сохранён на этом устройстве.";
    } finally {
      pending = false;
      if (dirty) {
        clearTimeout(timer);
        timer = setTimeout(push, 250);
      }
    }
  };
  const schedulePush = () => {
    if (!ready) return;
    dirty = true;
    clearTimeout(timer);
    timer = setTimeout(push, 900);
  };
  Storage.prototype.setItem = function(key, value) {
    nativeSetItem.call(this, key, value);
    if (this === localStorage && userId && allowedKey(String(key), userId)) schedulePush();
  };
  window.addEventListener("online", schedulePush);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") schedulePush();
  });
  const start = async () => {
    if (ready || starting) return;
    starting = true;
    clearTimeout(retryTimer);
    try {
      const me = await fetch("/api/v2/auth/me", { credentials: "same-origin" });
      if (!me.ok) throw new Error("auth");
      const identity = await me.json();
      userId = Number(identity.user?.id);
      if (!Number.isInteger(userId) || userId < 1) throw new Error("profile");
      const response = await fetch("/api/v2/english/progress", { credentials: "same-origin" });
      if (!response.ok) throw new Error("load");
      const remote = await response.json();
      revision = Number(remote.revision) || 0;
      const local = collect(userId);
      const merged = { ...local };
      let changed = false;
      Object.entries(remote.records || {}).forEach(([key, raw]) => {
        if (!allowedKey(key, userId)) return;
        if (!(key in merged)) {
          merged[key] = raw;
          changed = true;
        } else {
          const left = parse(merged[key]), right = parse(raw);
          const combined = merge(left, right);
          const wasJson = typeof merged[key] !== "string" || /^[\[{]/.test(merged[key].trim());
          const encoded = serialize(combined, wasJson);
          if (encoded !== merged[key]) { merged[key] = encoded; changed = true; }
        }
      });
      Object.entries(merged).forEach(([key, value]) => {
        if (key === "fc-v2-english-progress-v3:" + userId) {
          const record = parse(value);
          if (record && typeof record === "object" && !Array.isArray(record)) {
            const daily = record.daily && typeof record.daily === "object" ? record.daily : {};
            daily.completedDates = normalizeCompletedDates(daily.completedDates);
            record.daily = daily;
            value = JSON.stringify(record);
          }
        }
        nativeSetItem.call(localStorage, key, value);
      });
      ready = true;
      starting = false;
      if (changed && sessionStorage.getItem("fc-english-sync-reload") !== "1") {
        sessionStorage.setItem("fc-english-sync-reload", "1");
        window.location.reload();
        return;
      }
      sessionStorage.removeItem("fc-english-sync-reload");
      statusNode.textContent = "Синхронизация обучения включена.";
      await push();
    } catch (_) {
      starting = false;
      statusNode.textContent = "Подключаем синхронизацию обучения… Локальный прогресс сохранён.";
      // The page can load before the user signs in. Retry after authentication
      // rather than permanently disabling sync for this browser session.
      retryTimer = setTimeout(start, 1500);
    }
  };
  window.addEventListener("online", start);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") start();
  });
  start();
})();
