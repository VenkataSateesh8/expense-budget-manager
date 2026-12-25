"use strict";

const BudgetCharts = (() => {
  const COLORS = ["#2563eb", "#dc2626", "#f59e0b", "#15803d", "#7c3aed",
                  "#0891b2", "#db2777", "#65a30d", "#ea580c", "#475569"];

  function message(canvasId, text) {
    const note = document.createElement("p");
    note.className = "text-secondary text-center mt-5";
    note.textContent = text;
    document.getElementById(canvasId).replaceWith(note);
  }

  async function load(url, canvasIds, draw) {
    try {
      if (!window.Chart) throw new Error("Chart.js did not load");
      const response = await fetch(url, { headers: { Accept: "application/json" } });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      draw(await response.json());
    } catch (error) {
      console.error(error);
      canvasIds.forEach((id) => message(id, "The chart could not be loaded."));
    }
  }

  function formatter(symbol, locale) {
    const number = new Intl.NumberFormat(locale, { maximumFractionDigits: 2 });
    return (value) => (value < 0 ? "-" : "") + symbol + number.format(Math.abs(value));
  }

  function moneyOptions(money) {
    return {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { beginAtZero: true, ticks: { callback: (v) => money(v) } } },
      plugins: { tooltip: { callbacks: { label: (c) => `${c.dataset.label}: ${money(c.parsed.y)}` } } },
    };
  }

  const bars = (rows) => [
    { label: "Income", data: rows.map((r) => Number(r.income)), backgroundColor: "#15803d", borderRadius: 4 },
    { label: "Expenses", data: rows.map((r) => Number(r.expense)), backgroundColor: "#dc2626", borderRadius: 4 },
  ];

  function dashboard(url, symbol, locale) {
    const money = formatter(symbol, locale);
    load(url, ["trendChart", "categoryChart"], ({ trend, breakdown }) => {
      new Chart(document.getElementById("trendChart"), {
        type: "bar",
        data: { labels: trend.map((r) => r.label), datasets: bars(trend) },
        options: moneyOptions(money),
      });
      if (!breakdown.rows.length) {
        message("categoryChart", "No expenses recorded this month.");
        return;
      }
      new Chart(document.getElementById("categoryChart"), {
        type: "doughnut",
        data: {
          labels: breakdown.rows.map((r) => r.name),
          datasets: [{
            data: breakdown.rows.map((r) => Number(r.total)),
            backgroundColor: breakdown.rows.map((_, i) => COLORS[i % COLORS.length]),
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: "bottom" },
            tooltip: { callbacks: { label: (c) => `${c.label}: ${money(c.parsed)}` } },
          },
        },
      });
    });
  }

  function yearly(url, symbol, locale) {
    const money = formatter(symbol, locale);
    load(url, ["yearChart"], ({ months }) => {
      new Chart(document.getElementById("yearChart"), {
        type: "bar",
        data: {
          labels: months.map((r) => r.label),
          datasets: [
            { type: "line", label: "Savings", data: months.map((r) => Number(r.savings)),
              borderColor: "#2563eb", backgroundColor: "#2563eb", tension: 0 },
            ...bars(months),
          ],
        },
        options: moneyOptions(money),
      });
    });
  }

  return { dashboard, yearly };
})();
