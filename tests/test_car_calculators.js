const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const test = require("node:test");
const assert = require("node:assert/strict");

const source = fs.readFileSync(
    path.join(__dirname, "..", "static", "car-calculators.js"),
    "utf8"
);

function loadCalculators(values = {}) {
    const elements = new Map();
    const ids = [
        "car-work-days", "car-work-distance", "car-weekend-days",
        "car-weekend-distance", "car-month-consumption", "car-month-price",
        "car-month-km", "car-month-litres", "car-month-base",
        "car-month-buffer", "car-month-total", "car-trip-tank",
        "car-trip-distance", "car-trip-consumption", "car-trip-price",
        "car-trip-cost", "car-trip-litres", "car-trip-full-range",
        "car-trip-safe-range", "car-trip-stops", "car-trip-advice"
    ];
    ids.forEach(id => elements.set(id, {
        value: values[id] === undefined ? "" : String(values[id]),
        textContent: "",
        listeners: {},
        addEventListener(event, callback) { this.listeners[event] = callback; }
    }));
    const document = {
        readyState: "complete",
        getElementById(id) { return elements.get(id) || null; }
    };
    const window = {};
    vm.runInNewContext(source, { window, document, Intl, Number, Math });
    return { calculators: window.FamilyCarCalculators, elements };
}

test("monthly fuel budget combines commute and weekend mileage with exactly 10% reserve", () => {
    const { calculators } = loadCalculators({
        "car-work-days": 20,
        "car-work-distance": 50,
        "car-weekend-days": 8,
        "car-weekend-distance": 30,
        "car-month-consumption": 8,
        "car-month-price": 70
    });
    const result = calculators.calculateMonthly();
    assert.equal(result.distance, 1240);
    assert.equal(result.litres, 99.2);
    assert.equal(result.base, 6944);
    assert.ok(Math.abs(result.reserve - 694.4) < 1e-9);
    assert.ok(Math.abs(result.total - 7638.4) < 1e-9);
});

test("monthly calculator treats missing, zero, and negative inputs as zero", () => {
    const { calculators } = loadCalculators({
        "car-work-days": -3,
        "car-work-distance": 40,
        "car-weekend-days": 0,
        "car-weekend-distance": 25,
        "car-month-consumption": 9,
        "car-month-price": 75
    });
    const result = calculators.calculateMonthly();
    assert.equal(result.distance, 0);
    assert.equal(result.litres, 0);
    assert.equal(result.total, 0);
});

test("long-trip calculator calculates fuel, cost, range, reserve interval and stops", () => {
    const { calculators } = loadCalculators({
        "car-trip-tank": 50,
        "car-trip-distance": 1200,
        "car-trip-consumption": 8,
        "car-trip-price": 70
    });
    const result = calculators.calculateTrip();
    assert.equal(result.litres, 96);
    assert.equal(result.cost, 6720);
    assert.equal(result.fullRange, 625);
    assert.equal(result.safeRange, 531.25);
    assert.equal(result.stops, 2);
});

test("trip calculator does not suggest a refuel stop for a trip within safe range", () => {
    const { calculators } = loadCalculators({
        "car-trip-tank": 50,
        "car-trip-distance": 500,
        "car-trip-consumption": 8,
        "car-trip-price": 70
    });
    assert.equal(calculators.calculateTrip().stops, 0);
});

test("trip calculator updates its result when an input changes", () => {
    const { elements } = loadCalculators({
        "car-trip-tank": 50,
        "car-trip-distance": 500,
        "car-trip-consumption": 8,
        "car-trip-price": 70
    });
    const input = elements.get("car-trip-distance");
    input.value = "1200";
    input.listeners.input();
    assert.equal(elements.get("car-trip-stops").textContent, "2");
    assert.equal(elements.get("car-trip-cost").textContent.replace(/\\D/g, ""), "6720");
});
