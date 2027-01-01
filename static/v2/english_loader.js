(() => {
  const button = document.getElementById("english-open");
  const status = document.getElementById("english-loader-status");
  if (!button) return;

  const sources = [
    "/assets/v2/english_a1_full.js",
    "/assets/v2/english_grammar_a1.js",
    "/assets/v2/imported/english_vocabulary_registry.js",
    "/assets/v2/english_content_a2.js",
    "/assets/v2/english_content_b1.js",
    "/assets/v2/english_content_b2.js",
    "/assets/v2/english_practice.js",
    "/assets/v2/english_practice_levels.js",
    "/assets/v2/english.js",
    "/assets/v2/english_assessment.js",
    "/assets/v2/english_study_plan.js",
    "/assets/v2/english_sync.js"
  ];
  const deferredSources = [
    "/assets/v2/english_content_c1.js",
    "/assets/v2/english_content_c2.js"
  ];
  // Dynamic course scripts must use the same release version as the page.
  // Otherwise a service-worker/browser cache can mix data from different deploys.
  let assetVersion = "";
  try {
    assetVersion = new URL(document.currentScript?.src || window.location.href).searchParams.get("v") || "";
  } catch (_) {}
  const versioned = (src) => assetVersion ? src + "?v=" + encodeURIComponent(assetVersion) : src;
  const loaded = new Set();
  let ready = false;
  let loading = null;
  let deferredLoading = null;

  const loadScript = (src) => new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = versioned(src);
    script.async = false;
    script.dataset.fcEnglishModule = "true";
    script.onload = () => { loaded.add(src); resolve(); };
    script.onerror = () => {
      script.remove();
      reject(new Error("Не удалось загрузить модуль английского. Проверьте соединение и повторите попытку."));
    };
    document.body.append(script);
  });

  const ensureLoaded = () => {
    if (ready) return Promise.resolve();
    if (loading) return loading;
    loading = Promise.all(sources.filter((src) => !loaded.has(src)).map(loadScript)).then(() => {
      ready = true;
    }).catch((error) => {
      loading = null;
      throw error;
    });
    return loading;
  };
  const ensureDeferred = () => {
    if (deferredSources.every((src) => loaded.has(src))) return Promise.resolve();
    if (deferredLoading) return deferredLoading;
    deferredLoading = Promise.all(deferredSources.filter((src) => !loaded.has(src)).map(loadScript))
      .catch((error) => { deferredLoading = null; throw error; });
    return deferredLoading;
  };
  window.FCV2EnglishEnsureDeferred = ensureDeferred;


  // Course bundles are intentionally not prefetched on dashboard idle:
  // the user may never open English, and B1/B2 packs are substantial on mobile.
  // They are fetched only after an explicit tap on the English tile.

  document.addEventListener("click", async (event) => {
    const trigger = event.target.closest?.("#english-open");
    if (!trigger) return;
    // Keep one deterministic open path both before and after the lazy scripts load.
    // Letting the event fall through after ready can race the newly attached
    // english.js listener during a fast mobile navigation/login transition.
    event.preventDefault();
    event.stopImmediatePropagation();
    if (button.disabled) return;
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    const app = document.getElementById("english-app");
    const card = document.getElementById("english-card");
    const syncStatus = document.getElementById("english-sync-status");
    // Reveal the workspace shell immediately. Loading a large course bundle must
    // never leave the launch tile looking unresponsive on a mobile connection.
    if (app) app.hidden = false;
    if (card) card.hidden = true;
    if (syncStatus) {
      syncStatus.hidden = false;
      syncStatus.textContent = "Загружаем учебные материалы…";
    }
    if (status) {
      status.hidden = false;
      status.textContent = "Подготавливаем курс…";
    }
    try {
      await ensureLoaded();
      if (status) { status.hidden = true; status.textContent = ""; }
      button.disabled = false;
      button.removeAttribute("aria-busy");
      // Invoke the initialized workspace directly instead of synthesizing a second
      // click. This avoids losing the open action when another listener changes focus
      // or section visibility while the deferred course scripts finish loading.
      if (typeof window.FCV2EnglishOpenWorkspace === "function") {
        window.FCV2EnglishOpenWorkspace();
      } else {
        throw new Error("Учебный модуль загружен, но не запустился. Нажмите «Английский» ещё раз.");
      }
      // C1/C2 course packs are large and not needed for the initial A1–B2 experience.
      // Load them in the background so the learning workspace opens sooner.
      ensureDeferred().then(() => window.FCV2EnglishRefreshVocabulary?.()).catch((error) => {
        const syncStatus = document.getElementById("english-sync-status");
        if (syncStatus) {
          syncStatus.hidden = false;
          syncStatus.textContent = error.message || "Не удалось загрузить расширенные уровни C1–C2.";
        }
      });
    } catch (error) {
      if (syncStatus) {
        syncStatus.hidden = false;
        syncStatus.textContent = error.message || "Не удалось загрузить обучение. Проверьте соединение и повторите попытку.";
      }
      if (status) {
        status.hidden = false;
        status.textContent = error.message || "Не удалось загрузить обучение. Попробуйте ещё раз.";
      }
      button.disabled = false;
      button.removeAttribute("aria-busy");
      button.focus();
    }
  }, true);

  document.addEventListener("click", async (event) => {
    const trigger = event.target.closest?.("#english-set-level");
    if (!trigger) return;
    const level = document.getElementById("english-manual-level")?.value;
    if (level !== "C1" && level !== "C2") return;
    if (deferredSources.every((src) => loaded.has(src))) {
      window.FCV2EnglishRefreshVocabulary?.();
      return;
    }
    event.preventDefault();
    event.stopImmediatePropagation();
    trigger.disabled = true;
    try {
      await ensureDeferred();
      window.FCV2EnglishRefreshVocabulary?.();
      // A disabled button does not dispatch a synthetic click. Re-enable it
      // before replaying so the module's own level-selection listener can run.
      trigger.disabled = false;
      trigger.click();
    } catch (error) {
      const syncStatus = document.getElementById("english-sync-status");
      if (syncStatus) {
        syncStatus.hidden = false;
        syncStatus.textContent = error.message || "Не удалось загрузить материалы выбранного уровня.";
      }
    } finally {
      trigger.disabled = false;
    }
  }, true);
 })();
