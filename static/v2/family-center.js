(() => {
  "use strict";
  const cleanTitle = value => String(value || "")
    .replace(/[.!?;]+$/g, "")
    .replace(/^\s*(?:и|а|затем|потом)\s+/i, "")
    .replace(/^[,;\s]+|[,;\s]+$/g, "")
    .replace(/\s+/g, " ")
    .trim();

  const toTime = (hourValue, minuteValue, suffix) => {
    let hour = Number(hourValue), minute = Number(minuteValue || 0);
    if (!Number.isInteger(hour) || hour < 0 || hour > 23 || minute < 0 || minute > 59) return null;
    const period = String(suffix || "").toLocaleLowerCase("ru-RU");
    if (period === "утра") hour = hour % 12;
    else if (period === "дня" || period === "вечера") hour = hour === 12 ? 12 : hour + 12;
    else if (period === "ночи") hour = hour % 12;
    if (hour > 23) return null;
    return String(hour).padStart(2, "0") + ":" + String(minute).padStart(2, "0");
  };

  const parseOne = phrase => {
    const source = String(phrase || "").trim();
    if (!source) return [];
    const pattern = /(^|[\s,;])(?:(в|до)\s+(\d{1,2})(?::([0-5]\d))?\s*(утра|дня|вечера|ночи)?|(\d{1,2}):([0-5]\d))/gi;
    const markers = [];
    let match;
    while ((match = pattern.exec(source)) !== null) {
      const hour = match[3] || match[6], minute = match[4] || match[7] || "00";
      const suffix = match[5] || "";
      const time = toTime(hour, minute, suffix);
      if (time) markers.push({ start: match.index + match[1].length, end: pattern.lastIndex, time });
    }
    if (!markers.length) {
      const title = cleanTitle(source);
      return title ? [{ title, time: null }] : [];
    }
    const result = [];
    const prefix = cleanTitle(source.slice(0, markers[0].start));
    if (prefix) {
      result.push({ title: prefix, time: markers[0].time });
      for (let index = 1; index < markers.length; index += 1) {
        const title = cleanTitle(source.slice(markers[index - 1].end, markers[index].start));
        if (title) result.push({ title, time: markers[index].time });
      }
    } else {
      for (let index = 0; index < markers.length; index += 1) {
        const end = index + 1 < markers.length ? markers[index + 1].start : source.length;
        const title = cleanTitle(source.slice(markers[index].end, end));
        if (title) result.push({ title, time: markers[index].time });
      }
    }
    return result;
  };

  const parseTodoUtterance = (text, options = {}) => {
    const source = String(text || "").trim();
    if (!source) return [];
    const listMode = Boolean(options.listMode);
    if (listMode || /[,;\n]/.test(source)) {
      return source.split(/[,;\n]+/).flatMap(parseOne).filter(item => item.title);
    }
    return parseOne(source).filter(item => item.title);
  };

  window.FCV2Todos = Object.freeze({ parseTodoUtterance });
})();