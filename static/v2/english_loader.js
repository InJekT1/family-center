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
    "/assets/v2/english_content_c1.js",
    "/assets/v2/english_content_c2.js",
    "/assets/v2/english_practice.js",
    "/assets/v2/english_practice_levels.js",
    "/assets/v2/english.js",
    "/assets/v2/english_assessment.js",
    "/assets/v2/english_study_plan.js",
    "/assets/v2/english_sync.js"
  ];
  const loaded = new Set();
  let ready = false;
  let loading = null;

  const loadScript = (src) => new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = src;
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


  // Warm the cache after the first paint. The full module remains unexecuted
  // until the user opens English, so the dashboard does not pay its parse cost.
  const prefetch = () => {
    sources.forEach((src) => {
      if (document.querySelector('link[rel="prefetch"][href="' + src + '"]')) return;
      const link = document.createElement("link");
      link.rel = "prefetch";
      link.as = "script";
      link.href = src;
      document.head.append(link);
    });
  };
  if ("requestIdleCallback" in window) {
    window.requestIdleCallback(prefetch, { timeout: 2500 });
  } else {
    window.setTimeout(prefetch, 1200);
  }

  document.addEventListener("click", async (event) => {
    const trigger = event.target.closest?.("#english-open");
    if (!trigger || ready) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (button.disabled) return;
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    if (status) {
      status.hidden = false;
      status.textContent = "Загружаем учебные материалы…";
    }
    try {
      await ensureLoaded();
      if (status) { status.hidden = true; status.textContent = ""; }
      button.disabled = false;
      button.removeAttribute("aria-busy");
      button.click();
    } catch (error) {
      if (status) {
        status.hidden = false;
        status.textContent = error.message || "Не удалось загрузить обучение. Попробуйте ещё раз.";
      }
      button.disabled = false;
      button.removeAttribute("aria-busy");
      button.focus();
    }
  }, true);
})();
