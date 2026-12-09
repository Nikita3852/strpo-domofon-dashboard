const test = require("node:test");
const assert = require("node:assert/strict");
const { reasonClass, seriesFromAggregate } = require("./dashboard.js");

test("норма красится зелёным, риск красным", () => {
  assert.equal(reasonClass("норма"), "ok");
  assert.equal(reasonClass("много SIP-ошибок"), "err");
  assert.equal(reasonClass("панель давно молчит"), "err");
});

test("агрегат складывает типы в один час и берёт последние 24", () => {
  const items = [
    { bucket: "2026-12-07 10:00", event_type: "sip_error", n: 4 },
    { bucket: "2026-12-07 10:00", event_type: "call_ok", n: 6 },
    { bucket: "2026-12-07 11:00", event_type: "reboot", n: 2 },
  ];
  const series = seriesFromAggregate(items);
  assert.deepEqual(series.labels, ["2026-12-07 10:00", "2026-12-07 11:00"]);
  assert.deepEqual(series.values, [10, 2]);
});
