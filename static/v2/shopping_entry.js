(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initShoppingEntry = function ({
    apiRequest, showDashboard, getSnapshot, renderShoppingStoreManager, quickShoppingForm
  }) {
  quickStorePicker?.addEventListener("change", async () => {
    if (quickStorePicker.value !== "__manage_stores__") {
      quickStorePicker.dataset.previousValue = quickStorePicker.value;
      return;
    }
    quickStorePicker.value = quickStorePicker.dataset.previousValue || "";
    const dialog = document.getElementById("shopping-stores-dialog");
    if (typeof dialog?.showModal === "function") dialog.showModal();
    await renderShoppingStoreManager();
  });
  const productInput = quickShoppingForm?.elements.title;
  const productSuggestions = document.getElementById("shopping-product-suggestions");
  const frequentProducts = document.getElementById("shopping-frequent-products");
  let productSuggestionSequence = 0;
  const parseShoppingQuantity = (rawTitle) => {
    const raw = String(rawTitle || "").trim().replace(/\s+/g, " ");
    const match = raw.match(/^(.*?)\s+(\d+(?:[.,]\d+)?)\s*(шт\.?|штук(?:а|и)?|кг|г|гр|грамм(?:а|ов)?|л|литр(?:а|ов)?|мл|уп\.?|упаковк(?:а|и)?)$/i);
    if (!match || !match[1].trim()) return { title: raw, quantity: "" };
    return { title: match[1].trim(), quantity: match[2].replace(",", ".") + " " + match[3].replace(/\.$/, "") };
  };
  const clearProductEntry = () => {
    if (productInput) productInput.value = "";
    if (productSuggestions) { productSuggestions.hidden = true; productSuggestions.replaceChildren(); }
    if (frequentProducts) { frequentProducts.hidden = true; frequentProducts.replaceChildren(); }
    productInput?.focus({ preventScroll: true });
  };
  const addShoppingProduct = async (title, quantity = "") => {
    const parsed = quantity ? { title: String(title || "").trim(), quantity } : parseShoppingQuantity(title);
    const storeName = quickStorePicker?.value === "__manage_stores__" ? "" : (quickStorePicker?.value || "");
    return apiRequest("/api/v2/shopping/items", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: parsed.title, quantity: parsed.quantity, store_name: storeName })
    });
  };
  const renderFrequentShoppingProducts = () => {
    if (!frequentProducts || !getSnapshot()) return;
    const counts = new Map();
    (getSnapshot().shopping?.items || []).forEach((item) => {
      const name = String(item.title || "").trim(); if (!name || item.is_purchased) return;
      const key = name.toLocaleLowerCase("ru-RU"), entry = counts.get(key) || { name, count: 0 };
      entry.count += 1; counts.set(key, entry);
    });
    const ranked = [...counts.values()].sort((a,b) => b.count-a.count).map(item => item.name);
    const catalog = ["Молоко","Хлеб","Яйца","Сметана","Сыр","Яблоки","Бананы","Картофель","Сахар","Курица"];
    const names = [...ranked,...catalog].filter((name,index,all) => all.findIndex(other => other.toLocaleLowerCase("ru-RU") === name.toLocaleLowerCase("ru-RU")) === index).slice(0,6);
    frequentProducts.replaceChildren();
    names.forEach((name) => {
      const chip = document.createElement("button"); chip.type = "button"; chip.textContent = name;
      chip.addEventListener("pointerdown", event => { if (event.pointerType === "mouse") event.preventDefault(); });
      chip.addEventListener("click", async () => {
        const selectedStore = quickStorePicker?.value || ""; chip.disabled = true;
        try { await addShoppingProduct(name); clearProductEntry(); await showDashboard(); if (quickStorePicker) quickStorePicker.value = selectedStore; productInput?.focus({preventScroll:true}); }
        catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
        finally { chip.disabled = false; }
      });
      frequentProducts.append(chip);
    });
    frequentProducts.hidden = !names.length;
  };
  productInput?.addEventListener("focus", () => { if (!productInput.value.trim()) renderFrequentShoppingProducts(); });
  productInput?.addEventListener("input", async () => {
    const query = productInput.value.trim();
    const sequence = ++productSuggestionSequence;
    if (!query) { productSuggestions.hidden = true; productSuggestions.replaceChildren(); renderFrequentShoppingProducts(); return; }
    if (frequentProducts) frequentProducts.hidden = true;
    try {
      const result = await apiRequest("/api/v2/shopping/items/suggestions?q=" + encodeURIComponent(query));
      if (sequence !== productSuggestionSequence || productInput.value.trim() !== query) return;
      productSuggestions.replaceChildren();
      (result.items || []).forEach((name) => {
        const option = document.createElement("button");
        option.type = "button";
        option.className = "fc-product-suggestion";
        option.setAttribute("role", "option");
        option.textContent = name;
        option.addEventListener("pointerdown", (event) => {
          if (event.pointerType === "mouse") event.preventDefault();
        });
        option.addEventListener("click", async (event) => {
          event.preventDefault();
          const submit = quickShoppingForm.querySelector('button[type="submit"]');
          submit.disabled = true;
          productSuggestions.hidden = true;
          try {
            const selectedStore = quickStorePicker?.value || "";
            await addShoppingProduct(name);
            clearProductEntry();
            await showDashboard();
            if (quickStorePicker) quickStorePicker.value = selectedStore;
            productInput?.focus({ preventScroll: true });
          } catch (error) {
            document.getElementById("dashboard-note").textContent = "Не удалось добавить «" + name + "»: " + error.message;
          } finally { submit.disabled = false; }
        });
        productSuggestions.append(option);
      });
      productSuggestions.hidden = !(result.items || []).length;
      if (frequentProducts) frequentProducts.hidden = true;
    } catch (_) { productSuggestions.hidden = true; }
  });

  const voiceButton = document.getElementById("shopping-voice-button");
  const voiceStopButton = document.getElementById("shopping-voice-stop");
  const voicePanel = document.getElementById("shopping-voice-panel");
  const voiceStatus = document.getElementById("shopping-voice-status");
  const voiceTranscript = document.getElementById("shopping-voice-transcript");
  const voiceMeter = document.getElementById("shopping-voice-meter");
  const SpeechRecognitionAPI = window.SpeechRecognition || window.webkitSpeechRecognition;
  let activeRecognition = null;
  let voiceFinalTranscript = "";
  let voiceStream = null;
  let voiceAudioContext = null;
  let voiceAnimationFrame = 0;
  let voiceFinalizing = false;
  const splitDictatedProducts = (phrase) => {
    const normalized = String(phrase || "").replace(/[.!?]+$/g, "").trim();
    if (!normalized) return [];
    const splitAtConjunctions = (value) => value.split(/\s+и\s+/i).map((part) => part.trim()).filter(Boolean);
    const clean = (value) => value.trim().replace(/^\s*(?:и|а)\s+/i, "").replace(/\s+/g, " ");
    const adjectiveEndings = /(?:ая|яя|ое|ее|ый|ий|ой|ые|ие|ого|его|ому|ему|ую|юю)$/i;
    const units = new Set(["г", "гр", "грамм", "грамма", "граммов", "кг", "килограмм", "килограмма", "л", "литр", "литра", "литров", "мл", "миллилитр", "шт", "штук", "уп", "упаковка"]);
    const connectors = new Set(["без", "с", "со", "для", "из", "от", "до", "на", "в", "во", "к", "по", "под", "над", "при"]);
    const splitWordsSmartly = (part) => {
      const words = clean(part).split(/\s+/).filter(Boolean);
      const products = [];
      for (let index = 0; index < words.length;) {
        let item = words[index++];
        const lower = item.toLocaleLowerCase("ru-RU");
        if (/^\d+(?:[.,]\d+)?$/.test(item) && index < words.length && units.has(words[index].toLocaleLowerCase("ru-RU"))) {
          item += " " + words[index++];
          if (products.length) products[products.length - 1] += " " + item;
          else products.push(item);
          continue;
        } else if (adjectiveEndings.test(lower) && index < words.length) {
          item += " " + words[index++];
        } else if (connectors.has(lower) && index < words.length) {
          item += " " + words[index++];
        }
        products.push(clean(item));
      }
      return products.filter((item) => item.length > 1);
    };
    const explicitParts = normalized.split(/[,;\n]+/).flatMap(splitAtConjunctions).map(clean).filter(Boolean);
    return explicitParts.flatMap((part) => splitWordsSmartly(part));
  };
  const stopVoiceMeter = () => {
    if (voiceAnimationFrame) cancelAnimationFrame(voiceAnimationFrame);
    voiceAnimationFrame = 0;
    voiceStream?.getTracks().forEach((track) => track.stop());
    voiceStream = null;
    if (voiceAudioContext && voiceAudioContext.state !== "closed") voiceAudioContext.close().catch(() => {});
    voiceAudioContext = null;
    voiceMeter?.style.setProperty("--voice-level", "0.12");
  };
  const startVoiceMeter = async () => {
    if (!navigator.mediaDevices?.getUserMedia || !(window.AudioContext || window.webkitAudioContext)) return;
    try {
      voiceStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      voiceAudioContext = new AudioContextClass();
      const source = voiceAudioContext.createMediaStreamSource(voiceStream);
      const analyser = voiceAudioContext.createAnalyser();
      analyser.fftSize = 128;
      source.connect(analyser);
      const samples = new Uint8Array(analyser.frequencyBinCount);
      const draw = () => {
        analyser.getByteTimeDomainData(samples);
        let energy = 0;
        for (const sample of samples) { const delta = (sample - 128) / 128; energy += delta * delta; }
        const level = Math.min(1, Math.max(0.08, Math.sqrt(energy / samples.length) * 4.5));
        voiceMeter?.style.setProperty("--voice-level", String(level));
        voiceAnimationFrame = requestAnimationFrame(draw);
      };
      draw();
    } catch (_) {
      // Speech recognition can still work even when the browser denies the separate meter stream.
    }
  };
  const finishVoiceCapture = async () => {
    if (voiceFinalizing) return;
    voiceFinalizing = true;
    stopVoiceMeter();
    const phrase = voiceFinalTranscript.trim();
    const products = splitDictatedProducts(phrase);
    if (voicePanel) voicePanel.hidden = true;
    if (voiceButton) voiceButton.hidden = false;
    if (voiceStopButton) voiceStopButton.hidden = true;
    if (!products.length) {
      if (voiceStatus) voiceStatus.textContent = phrase ? "Не удалось разделить диктовку на товары." : "Ничего не распознано. Попробуйте ещё раз.";
      voiceFinalizing = false;
      return;
    }
    let added = 0;
    try {
      for (const title of products) { await addShoppingProduct(title); added += 1; }
      if (voiceStatus) voiceStatus.textContent = "Добавлено отдельных товаров: " + added + ".";
      clearProductEntry();
      await showDashboard();
      productInput?.focus({ preventScroll: true });
    } catch (error) {
      if (voiceStatus) voiceStatus.textContent = "Добавлено " + added + " из " + products.length + ". " + error.message;
      await showDashboard();
    } finally { voiceFinalizing = false; }
  };
  voiceButton?.addEventListener("click", async () => {
    if (!SpeechRecognitionAPI) {
      if (voiceStatus) voiceStatus.textContent = "Голосовой ввод недоступен в этом браузере. Введите товары вручную.";
      return;
    }
    const recognition = new SpeechRecognitionAPI();
    activeRecognition = recognition;
    voiceFinalTranscript = "";
    voiceFinalizing = false;
    recognition.lang = "ru-RU";
    recognition.interimResults = true;
    recognition.continuous = true;
    recognition.maxAlternatives = 1;
    recognition.onresult = (event) => {
      let interim = "";
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        const result = event.results[index];
        const transcript = result[0]?.transcript || "";
        if (result.isFinal) voiceFinalTranscript += " " + transcript;
        else interim += transcript;
      }
      if (voiceTranscript) voiceTranscript.textContent = (voiceFinalTranscript + " " + interim).trim() || "Слушаю вас…";
      if (voiceStatus) voiceStatus.textContent = "Идёт запись голосового списка.";
    };
    recognition.onerror = (event) => {
      if (voiceStatus) voiceStatus.textContent = event.error === "not-allowed"
        ? "Разрешите доступ к микрофону в настройках браузера."
        : "Проблема распознавания: " + event.error;
    };
    recognition.onend = () => {
      activeRecognition = null;
      finishVoiceCapture();
    };
    if (voicePanel) voicePanel.hidden = false;
    if (voiceButton) voiceButton.hidden = true;
    if (voiceStopButton) voiceStopButton.hidden = false;
    if (voiceTranscript) voiceTranscript.textContent = "Слушаю вас…";
    if (voiceStatus) voiceStatus.textContent = "Идёт запись. Нажмите «Стоп», когда закончите.";
    startVoiceMeter();
    try { recognition.start(); }
    catch (_) {
      if (voiceStatus) voiceStatus.textContent = "Не удалось запустить микрофон. Повторите попытку.";
      if (voicePanel) voicePanel.hidden = true;
      if (voiceButton) voiceButton.hidden = false;
      if (voiceStopButton) voiceStopButton.hidden = true;
      stopVoiceMeter();
    }
  });
  voiceStopButton?.addEventListener("click", () => {
    if (activeRecognition) activeRecognition.stop();
  });

  productInput?.addEventListener("keydown", (event) => {
    if (event.key === "Escape") productSuggestions.hidden = true;
  });
  document.addEventListener("click", (event) => {
    if (!quickShoppingForm?.contains(event.target) && !productSuggestions?.contains(event.target)) {
      if (productSuggestions) productSuggestions.hidden = true;
    }
  });

  document.getElementById("quick-shopping-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const title = String(form.elements.title.value || "").trim();
    if (!title) return;
    const selectedStore = quickStorePicker?.value || "";
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    try {
      await addShoppingProduct(title);
      clearProductEntry();
      await showDashboard();
      if (quickStorePicker) quickStorePicker.value = selectedStore;
      productInput?.focus({ preventScroll: true });
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { submit.disabled = false; }
  });
    return { quickStorePicker, productInput, clearProductEntry };
  };
})();
