/** Чистые функции витрины. Их проверяет frontend/dashboard.test.js. */

function reasonClass(reason) {
  if (reason === "норма") return "ok";
  return "err";
}

function seriesFromAggregate(items) {
  const buckets = {};
  for (const row of items || []) {
    buckets[row.bucket] = (buckets[row.bucket] || 0) + row.n;
  }
  const labels = Object.keys(buckets).slice(-24);
  return { labels, values: labels.map((key) => buckets[key]) };
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { reasonClass, seriesFromAggregate };
}
