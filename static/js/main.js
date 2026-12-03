/* ============================================================
   main.js — Global JavaScript
   Handles: flash messages, navbar, loading states, utilities
   ============================================================ */

"use strict";

// ── Flash Message Auto-dismiss ────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {

  // Auto-dismiss flash messages after 4 seconds
  const flashes = document.querySelectorAll(".flash-msg");
  flashes.forEach((el, i) => {
    setTimeout(() => dismissFlash(el), 4000 + i * 600);
    el.addEventListener("click", () => dismissFlash(el));
  });

  // Mobile hamburger menu
  const menuBtn = document.getElementById("menuToggle");
  const navLinks = document.querySelector(".nav-links");
  if (menuBtn && navLinks) {
    menuBtn.addEventListener("click", () => {
      navLinks.classList.toggle("open");
    });
  }

  // Close mobile nav when link clicked
  document.querySelectorAll(".nav-links a").forEach(a => {
    a.addEventListener("click", () => {
      navLinks?.classList.remove("open");
    });
  });

  // Tooltip initialisation (simple title tooltips)
  document.querySelectorAll("[data-tooltip]").forEach(el => {
    el.setAttribute("title", el.dataset.tooltip);
  });
});

function dismissFlash(el) {
  el.style.transition = "all 0.3s ease";
  el.style.opacity = "0";
  el.style.transform = "translateX(120%)";
  setTimeout(() => el.remove(), 320);
}

// ── Loading Overlay ───────────────────────────────────────────
const Loading = {
  overlay: null,

  show(message = "Loading…") {
    if (this.overlay) return;
    this.overlay = document.createElement("div");
    this.overlay.className = "loading-overlay";
    this.overlay.innerHTML = `
      <div class="spinner"></div>
      <p class="loading-text">${message}</p>
    `;
    document.body.appendChild(this.overlay);
  },

  updateMessage(message) {
    const txt = this.overlay?.querySelector(".loading-text");
    if (txt) txt.textContent = message;
  },

  hide() {
    if (!this.overlay) return;
    this.overlay.style.opacity = "0";
    this.overlay.style.transition = "opacity 0.3s ease";
    setTimeout(() => {
      this.overlay?.remove();
      this.overlay = null;
    }, 320);
  }
};

// ── Score Color Helper ────────────────────────────────────────
function scoreColor(score) {
  if (score >= 75) return "var(--neon-green)";
  if (score >= 50) return "var(--neon-orange, #fb923c)";
  return "var(--neon-red)";
}

function scoreClass(score) {
  if (score >= 75) return "high";
  if (score >= 50) return "mid";
  return "low";
}

// ── Score Ring SVG ────────────────────────────────────────────
function renderScoreRing(containerId, score, size = 120) {
  const el = document.getElementById(containerId);
  if (!el) return;

  const r = (size / 2) - 10;
  const circ = 2 * Math.PI * r;
  const filled = (score / 100) * circ;
  const color = scoreColor(score);
  const fontSize = size * 0.22;

  el.innerHTML = `
    <svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}">
      <circle cx="${size/2}" cy="${size/2}" r="${r}"
        fill="none" stroke="rgba(255,255,255,0.07)" stroke-width="8"/>
      <circle cx="${size/2}" cy="${size/2}" r="${r}"
        fill="none" stroke="${color}" stroke-width="8"
        stroke-linecap="round"
        stroke-dasharray="${filled} ${circ - filled}"
        style="transform:rotate(-90deg);transform-origin:50% 50%;
               transition:stroke-dasharray 1s cubic-bezier(0.4,0,0.2,1);
               filter:drop-shadow(0 0 6px ${color})"/>
    </svg>
    <span style="position:absolute;font-family:var(--font-display);
                 font-weight:800;font-size:${fontSize}px;color:${color}">
      ${score}
    </span>
  `;
}

// ── Animate number counting ───────────────────────────────────
function animateCount(el, end, duration = 1000) {
  const start = 0;
  const step = (timestamp) => {
    if (!startTime) startTime = timestamp;
    const progress = Math.min((timestamp - startTime) / duration, 1);
    el.textContent = Math.round(progress * end);
    if (progress < 1) requestAnimationFrame(step);
  };
  let startTime = null;
  requestAnimationFrame(step);
}

// ── Copy to clipboard ─────────────────────────────────────────
function copyToClipboard(text) {
  navigator.clipboard.writeText(text).then(() => {
    showToast("Copied to clipboard!", "success");
  });
}

// ── Toast helper ─────────────────────────────────────────────
function showToast(message, type = "info") {
  const container = document.querySelector(".flash-container")
    || (() => {
      const d = document.createElement("div");
      d.className = "flash-container";
      document.body.appendChild(d);
      return d;
    })();

  const icons = { success: "✓", error: "✕", warning: "⚠", info: "ℹ" };
  const toast = document.createElement("div");
  toast.className = `flash-msg ${type}`;
  toast.innerHTML = `<span>${icons[type] || "ℹ"}</span><span>${message}</span>`;
  container.appendChild(toast);

  setTimeout(() => dismissFlash(toast), 3500);
}

// ── Format date ───────────────────────────────────────────────
function formatDate(isoString) {
  if (!isoString) return "—";
  const d = new Date(isoString);
  return d.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}
