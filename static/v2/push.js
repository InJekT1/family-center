(() => {
  const subscribeButton = document.getElementById("v2-push-subscribe");
  const testButton = document.getElementById("v2-push-test");
  const note = document.getElementById("v2-push-note");
  if (!subscribeButton || !testButton || !note) return;

  const say = (message) => { note.textContent = message; };
  (async () => {
    try {
      if (!("serviceWorker" in navigator) || !("PushManager" in window)) return;
      const registration = await navigator.serviceWorker.getRegistration("/");
      const subscription = await registration?.pushManager?.getSubscription();
      testButton.hidden = !subscription;
    } catch (_) { testButton.hidden = true; }
  })();
  const decodeKey = (encoded) => {
    const padding = "=".repeat((4 - encoded.length % 4) % 4);
    const raw = atob((encoded + padding).replace(/-/g, "+").replace(/_/g, "/"));
    return Uint8Array.from(raw, (char) => char.charCodeAt(0));
  };
  const csrf = async () => {
    const response = await fetch("/api/v2/auth/csrf", { credentials: "same-origin" });
    if (!response.ok) throw new Error("Не удалось получить CSRF-токен (HTTP " + response.status + ")");
    return (await response.json()).csrf_token;
  };
  const post = async (url, body) => {
    const token = await csrf();
    const response = await fetch(url, {
      method: "POST", credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": token },
      body: body === undefined ? "{}" : JSON.stringify(body)
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error("HTTP " + response.status + ": " + (data.detail || "Ошибка сервера"));
    return data;
  };

  subscribeButton.addEventListener("click", async () => {
    subscribeButton.disabled = true;
    try {
      if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) {
        throw new Error("Этот браузер не поддерживает Web Push. На iPhone откройте установленное приложение с экрана «Домой».");
      }
      if (Notification.permission === "denied") {
        throw new Error("Разрешение уведомлений запрещено в настройках iPhone. Разрешите уведомления для Family Center.");
      }
      const permission = Notification.permission === "granted" ? "granted" : await Notification.requestPermission();
      if (permission !== "granted") throw new Error("Разрешение на уведомления не получено.");
      const registration = await navigator.serviceWorker.register("/sw.js", { scope: "/" });
      await navigator.serviceWorker.ready;
      const keyResponse = await fetch("/api/v2/push/vapid-key", { credentials: "same-origin" });
      if (!keyResponse.ok) throw new Error("Не удалось получить VAPID-ключ (HTTP " + keyResponse.status + ")");
      const { public_key } = await keyResponse.json();
      const expectedApplicationKey = decodeKey(public_key);
      let subscription = await registration.pushManager.getSubscription();
      if (subscription) {
        // A browser may retain a subscription created with a previous VAPID key.
        // Recreate it so the server's current private key can deliver to it.
        const existingApplicationKey = subscription.options?.applicationServerKey;
        const existingKeyBytes = existingApplicationKey ? new Uint8Array(existingApplicationKey) : null;
        const matchesCurrentKey = existingKeyBytes &&
          existingKeyBytes.length === expectedApplicationKey.length &&
          expectedApplicationKey.every((value, index) => value === existingKeyBytes[index]);
        if (!matchesCurrentKey) {
          await subscription.unsubscribe();
          subscription = null;
        }
      }
      if (!subscription) {
        subscription = await registration.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: expectedApplicationKey
        });
      }
      await post("/api/v2/push/subscribe", { subscription: subscription.toJSON() });
      say("Уведомления подключены к этому устройству.");
      testButton.hidden = false;
    } catch (error) {
      say("Не удалось подключить push: " + error.message);
    } finally {
      subscribeButton.disabled = false;
    }
  });

  testButton.addEventListener("click", async () => {
    testButton.disabled = true;
    try {
      await post("/api/v2/push/test");
      say("Тестовое уведомление отправлено. Доставка зависит от разрешений iOS и сети.");
    } catch (error) {
      say("Не удалось отправить тест: " + error.message);
    } finally {
      testButton.disabled = false;
    }
  });
})();
