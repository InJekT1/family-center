(function () {
    "use strict";

    const numberFrom = (id) => {
        const node = document.getElementById(id);
        if (!node) return 0;
        const value = Number.parseFloat(node.value);
        return Number.isFinite(value) && value > 0 ? value : 0;
    };
    const format = (value, digits = 0) => new Intl.NumberFormat("ru-RU", {
        maximumFractionDigits: digits,
        minimumFractionDigits: 0
    }).format(Number.isFinite(value) ? value : 0);
    const setText = (id, value) => {
        const node = document.getElementById(id);
        if (node) node.textContent = value;
    };

    function calculateMonthly() {
        const workKm = numberFrom("car-work-days") * numberFrom("car-work-distance");
        const weekendKm = numberFrom("car-weekend-days") * numberFrom("car-weekend-distance");
        const distance = workKm + weekendKm;
        const consumption = numberFrom("car-month-consumption");
        const price = numberFrom("car-month-price");
        const litres = distance * consumption / 100;
        const base = litres * price;
        const reserve = base * 0.10;
        const total = base + reserve;

        setText("car-month-km", format(distance) + " км");
        setText("car-month-litres", format(litres, 1) + " л");
        setText("car-month-base", format(base) + " ₽");
        setText("car-month-buffer", format(reserve) + " ₽");
        setText("car-month-total", format(total) + " ₽");
        return { distance, litres, base, reserve, total };
    }

    function calculateTrip() {
        const tank = numberFrom("car-trip-tank");
        const distance = numberFrom("car-trip-distance");
        const consumption = numberFrom("car-trip-consumption");
        const price = numberFrom("car-trip-price");
        if (!tank || !distance || !consumption || !price) {
            ["car-trip-cost", "car-trip-litres", "car-trip-full-range", "car-trip-safe-range", "car-trip-stops"]
                .forEach(id => setText(id, "Укажите параметры"));
            setText("car-trip-advice", "");
            return null;
        }
        const litres = distance * consumption / 100;
        const cost = litres * price;
        const fullRange = tank / consumption * 100;
        const safeRange = fullRange * 0.85;
        const stops = Math.max(0, Math.ceil(distance / safeRange) - 1);
        setText("car-trip-cost", format(cost) + " ₽");
        setText("car-trip-litres", format(litres, 1) + " л");
        setText("car-trip-full-range", format(fullRange) + " км");
        setText("car-trip-safe-range", format(safeRange) + " км");
        setText("car-trip-stops", String(stops));
        const advice = stops
            ? "Планируйте первую заправку примерно через " + format(safeRange) +
              " км, затем не превышайте такой же отрезок между остановками. Не рассчитывайте маршрут до полного опустошения бака."
            : "При полном баке поездку можно пройти без плановой заправки по расчётной модели. Всё равно учитывайте пробки, погоду и доступность АЗС.";
        setText("car-trip-advice", advice);
        return { litres, cost, fullRange, safeRange, stops };
    }

    function bindLiveInputs(ids, callback) {
        ids.forEach(id => {
            const node = document.getElementById(id);
            if (!node) return;
            node.addEventListener("input", callback);
            node.addEventListener("change", callback);
        });
    }

    function init() {
        const vehicleSelector = document.getElementById("car-vehicle-select");
        if (vehicleSelector) {
            vehicleSelector.addEventListener("change", () => {
                if (vehicleSelector.form) vehicleSelector.form.submit();
            });
        }
        bindLiveInputs([
            "car-work-days", "car-work-distance", "car-weekend-days",
            "car-weekend-distance", "car-month-consumption", "car-month-price"
        ], calculateMonthly);
        bindLiveInputs([
            "car-trip-tank", "car-trip-distance",
            "car-trip-consumption", "car-trip-price"
        ], calculateTrip);
        calculateMonthly();
        calculateTrip();
    }

    window.FamilyCarCalculators = { calculateMonthly, calculateTrip };
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init, { once: true });
    } else {
        init();
    }
})();