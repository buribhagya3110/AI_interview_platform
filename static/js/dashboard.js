/* ============================================================
   dashboard.js — Dashboard Charts using Chart.js
   ============================================================ */

"use strict";

// Chart.js global defaults
if (typeof Chart !== "undefined") {
  Chart.defaults.color = "#94a3b8";
  Chart.defaults.font.family = "'DM Sans', sans-serif";
  Chart.defaults.plugins.legend.labels.usePointStyle = true;
  Chart.defaults.plugins.legend.labels.padding = 16;
}

// ── Trend Line Chart ──────────────────────────────────────────
function renderTrendChart(canvasId, labels, scores) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;

  new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [{
        label: "Overall Score",
        data: scores,
        borderColor: "#3b82f6",
        backgroundColor: "rgba(59,130,246,0.08)",
        borderWidth: 2.5,
        pointBackgroundColor: "#3b82f6",
        pointBorderColor: "#060b18",
        pointBorderWidth: 2,
        pointRadius: 5,
        tension: 0.4,
        fill: true,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { intersect: false, mode: "index" },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "rgba(13,21,38,0.95)",
          borderColor: "rgba(255,255,255,0.1)",
          borderWidth: 1,
          padding: 12,
          callbacks: {
            label: ctx => ` Score: ${ctx.raw}/100`,
          }
        },
      },
      scales: {
        x: {
          grid: { color: "rgba(255,255,255,0.04)" },
          border: { display: false },
        },
        y: {
          min: 0,
          max: 100,
          grid: { color: "rgba(255,255,255,0.04)" },
          border: { display: false },
          ticks: {
            callback: v => v + "%"
          }
        }
      }
    }
  });
}

// ── Domain Doughnut Chart ─────────────────────────────────────
function renderDomainChart(canvasId, domainData) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;

  const labels = Object.keys(domainData);
  const values = Object.values(domainData);
  const colors = [
    "#3b82f6", "#a78bfa", "#34d399", "#fb923c",
    "#f87171", "#38bdf8", "#fbbf24"
  ];

  new Chart(ctx, {
    type: "doughnut",
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: colors.slice(0, labels.length),
        borderColor: "rgba(255,255,255,0.05)",
        borderWidth: 2,
        hoverBorderColor: "rgba(255,255,255,0.2)",
        hoverOffset: 8,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "68%",
      plugins: {
        legend: {
          position: "bottom",
          labels: {
            padding: 14,
            font: { size: 11 },
          }
        },
        tooltip: {
          backgroundColor: "rgba(13,21,38,0.95)",
          borderColor: "rgba(255,255,255,0.1)",
          borderWidth: 1,
          padding: 10,
          callbacks: {
            label: ctx => ` ${ctx.label}: ${ctx.raw} session${ctx.raw !== 1 ? "s" : ""}`,
          }
        }
      }
    }
  });
}

// ── Results Radar Chart ───────────────────────────────────────
function renderRadarChart(canvasId, tech, comm, conf) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;

  new Chart(ctx, {
    type: "radar",
    data: {
      labels: ["Technical", "Communication", "Confidence"],
      datasets: [{
        label: "Your Scores",
        data: [tech, comm, conf],
        backgroundColor: "rgba(59,130,246,0.15)",
        borderColor: "#3b82f6",
        borderWidth: 2,
        pointBackgroundColor: "#3b82f6",
        pointRadius: 5,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "rgba(13,21,38,0.95)",
          borderColor: "rgba(255,255,255,0.1)",
          borderWidth: 1,
          padding: 10,
        }
      },
      scales: {
        r: {
          min: 0,
          max: 100,
          ticks: { display: false, stepSize: 25 },
          grid:  { color: "rgba(255,255,255,0.07)" },
          angleLines: { color: "rgba(255,255,255,0.07)" },
          pointLabels: {
            color: "#94a3b8",
            font: { size: 12, weight: "600" }
          }
        }
      }
    }
  });
}

// ── Accordion toggle (results page) ──────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".accordion-header").forEach(header => {
    header.addEventListener("click", () => {
      header.classList.toggle("open");
      const body = header.nextElementSibling;
      if (body) body.classList.toggle("open");
    });
  });

  // History filter buttons
  document.querySelectorAll(".filter-btn[data-filter]").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".filter-btn[data-filter]").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");

      const filter = btn.dataset.filter;
      document.querySelectorAll("tr[data-domain]").forEach(row => {
        if (filter === "all" || row.dataset.domain === filter) {
          row.style.display = "";
        } else {
          row.style.display = "none";
        }
      });
    });
  });
});
