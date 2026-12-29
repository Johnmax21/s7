---
name: s7-design-system
description: Comprehensive design system, UI style guide, Tailwind tokens, CSS classes, typography, glassmorphism, animations, and component library extracted from the S7 cricket card game templates.
---

# 🎨 S7 (Super 7) — Design System & UI Style Guide

This skill provides the complete visual identity, CSS architecture, Tailwind configuration, color tokens, typography rules, glassmorphism effects, animation specifications, and reusable HTML/CSS component templates for the **S7 (Super 7)** cricket card game.

---

## 🌟 1. Visual Theme & Aesthetics

- **Core Aesthetic:** Cyber-Cricket Pitch Noir / Tactical Sports Stadium HUD.
- **Atmosphere:** Deep dark space/stadium nights, pitch-green neon illumination, frosted glass cards, stadium floodlight gradients, and high-energy athletic scoreboard typography.
- **Lighting Dynamics:**
  - Ambient stadium turf dark tones (`#05070a`, `#0a1a0a`, `#111417`).
  - Electric neon pitch accents (`#6bfb9a`, `#4ade80`, `#16a34a`).
  - Warm golden boost/target alerts (`#fbbf24`, `#f59e0b`).
  - Striking danger/wicket reds (`#f87171`, `#ef4444`).
  - Arcane tech/ability purples (`#a5b4fc`, `#8b5cf6`, `#c4b5fd`).
- **Surface Elevation:** Translucent glassmorphism (`backdrop-filter: blur(12px - 20px)`) layered over subtle dark green radial glows, Three.js floating particle grids, and CRT scanline shader overlays.

---

## 🔤 2. Typography System

The typography is built upon a contrast between **athletic stadium typography** and **clean modern UI sans-serif**:

| Usage | Font Family | Tailwind Class | Specs |
|-------|-------------|----------------|-------|
| **Display / Hero Numbers** | `'Bebas Neue', sans-serif` | `font-display-xl` / `text-display-xl` | `64px / 60px lh`, `letter-spacing: 0.02em`, uppercase |
| **Headline Large** | `'Bebas Neue', sans-serif` | `font-headline-lg` / `text-headline-lg` | `36px / 36px lh`, `letter-spacing: 0.04em`, uppercase |
| **Mobile Headline** | `'Bebas Neue', sans-serif` | `font-headline-lg-mobile` / `text-headline-lg-mobile` | `28px / 28px lh`, `letter-spacing: 0.04em`, uppercase |
| **Card / Section Labels** | `'Bebas Neue', sans-serif` | `font-label-caps` / `text-label-caps` | `14px / 14px lh`, `letter-spacing: 0.1em`, uppercase |
| **Section Titles / Headers** | `'DM Sans', sans-serif` | `font-title-md` / `text-title-md` | `20px / 28px lh`, `font-weight: 700` |
| **Body Standard** | `'DM Sans', sans-serif` | `font-body-lg` / `text-body-lg` | `16px / 24px lh`, `font-weight: 400` |
| **Body Small / Captions** | `'DM Sans', sans-serif` | `font-body-sm` / `text-body-sm` | `14px / 20px lh`, `font-weight: 400` |
| **Icons** | `Material Symbols Outlined` | `material-symbols-outlined` | Variable font: `'FILL' 0/1, 'wght' 400/500/700, 'opsz' 24` |

### Google Fonts Import
```html
<link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=DM+Sans:wght@400;500;600;700&display=swap" rel="stylesheet"/>
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet"/>
```

---

## 🎨 3. Design Tokens & Color Palette

### Tailwind Configuration Script
```javascript
tailwind.config = {
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        // Deep Stadium Backgrounds & Surfaces
        "background": "#111417",
        "surface": "#111417",
        "surface-dim": "#111417",
        "surface-bright": "#37393d",
        "surface-variant": "#323539",
        "surface-container-lowest": "#0c0e12",
        "surface-container-low": "#191c1f",
        "surface-container": "#1d2023",
        "surface-container-high": "#282a2e",
        "surface-container-highest": "#323539",

        // Primary Electric Pitch Greens
        "primary": "#6bfb9a",
        "primary-container": "#4ade80",
        "primary-fixed": "#6dfe9c",
        "primary-fixed-dim": "#4de082",
        "on-primary": "#003919",
        "on-primary-container": "#005e2d",
        "surface-tint": "#4de082",

        // Secondary Mint / Dark Turf
        "secondary": "#95d3ba",
        "secondary-container": "#0b513d",
        "secondary-fixed": "#b0f0d6",
        "secondary-fixed-dim": "#95d3ba",
        "on-secondary": "#003829",
        "on-secondary-container": "#83c2a9",

        // Tertiary Tech Violet
        "tertiary": "#d8e0fa",
        "tertiary-container": "#bcc4de",
        "tertiary-fixed": "#dae2fd",
        "tertiary-fixed-dim": "#bec6e0",
        "on-tertiary": "#283044",
        "on-tertiary-container": "#495166",

        // Danger / Wickets / Out
        "error": "#ffb4ab",
        "error-container": "#93000a",
        "on-error": "#690005",
        "on-error-container": "#ffdad6",

        // High-Contrast Text & Outlines
        "on-background": "#e1e2e7",
        "on-surface": "#e1e2e7",
        "on-surface-variant": "#bccabb",
        "outline": "#869486",
        "outline-variant": "#3d4a3e",
        "inverse-surface": "#e1e2e7",
        "inverse-on-surface": "#2e3134"
      },
      borderRadius: {
        "DEFAULT": "0.25rem",
        "lg": "0.5rem",
        "xl": "0.75rem",
        "full": "9999px"
      },
      spacing: {
        "bottom-nav-height": "80px",
        "gutter": "16px",
        "unit": "4px",
        "margin-mobile": "20px",
        "margin-desktop": "48px"
      },
      fontFamily: {
        "label-caps": ["Bebas Neue"],
        "display-xl": ["Bebas Neue"],
        "headline-lg": ["Bebas Neue"],
        "headline-lg-mobile": ["Bebas Neue"],
        "title-md": ["DM Sans"],
        "body-lg": ["DM Sans"],
        "body-sm": ["DM Sans"]
      },
      fontSize: {
        "display-xl": ["64px", { lineHeight: "60px", letterSpacing: "0.02em", fontWeight: "400" }],
        "headline-lg": ["36px", { lineHeight: "36px", letterSpacing: "0.04em", fontWeight: "400" }],
        "headline-lg-mobile": ["28px", { lineHeight: "28px", letterSpacing: "0.04em", fontWeight: "400" }],
        "label-caps": ["14px", { lineHeight: "14px", letterSpacing: "0.1em", fontWeight: "400" }],
        "title-md": ["20px", { lineHeight: "28px", fontWeight: "700" }],
        "body-lg": ["16px", { lineHeight: "24px", fontWeight: "400" }],
        "body-sm": ["14px", { lineHeight: "20px", fontWeight: "400" }]
      }
    }
  }
};
```

---

## 🔮 4. Glassmorphism & Core CSS Utilities

```css
/* Base Canvas */
body {
  font-family: 'DM Sans', sans-serif;
  background-color: #05070a;
  min-height: 100vh;
  min-height: max(884px, 100dvh);
  overflow-x: hidden;
}

/* Glass Panels */
.glass {
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-radius: 16px;
}

.glass-card {
  background: rgba(6, 78, 59, 0.4);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.1);
}

/* Neon Glows */
.active-glow {
  border: 1px solid #6bfb9a;
  box-shadow: 0 0 20px rgba(77, 224, 130, 0.25);
}

/* 3D Flip Card System */
.perspective-1000 {
  perspective: 1000px;
}
.card-inner {
  transition: transform 0.6s cubic-bezier(0.23, 1, 0.32, 1);
  transform-style: preserve-3d;
}
.card-inner.flipped {
  transform: rotateY(180deg);
}
.card-face {
  backface-visibility: hidden;
}
.card-back {
  transform: rotateY(180deg);
}

/* Animations */
.pulse-glow {
  animation: pulse-green 2s infinite;
}
@keyframes pulse-green {
  0% { box-shadow: 0 0 0 0 rgba(77, 224, 130, 0.4); }
  70% { box-shadow: 0 0 0 10px rgba(77, 224, 130, 0); }
  100% { box-shadow: 0 0 0 0 rgba(77, 224, 130, 0); }
}

.spin {
  display: inline-block;
  width: 40px;
  height: 40px;
  border: 3px solid rgba(34, 197, 94, 0.15);
  border-top-color: #4ade80;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}
@keyframes spin {
  to { transform: rotate(360deg); }
}
```

---

## 🧩 5. Core Component Library

### A. Cricket Player Card (`.card`)
```html
<div class="card"
     onclick="selectCard(this)"
     style="border: 2px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 6px; background: rgba(255, 255, 255, 0.04); cursor: pointer; transition: all 0.18s; text-align: center;">
  <img src="/media/players/card.png"
       alt="Player"
       style="width: 100%; aspect-ratio: 1/1; object-fit: cover; border-radius: 6px; margin-bottom: 4px;"/>
  <div style="font-size: 10px; font-weight: 500; color: #e5e7eb;">Player Name</div>
  <div style="font-size: 9px; color: #6b7280; margin-top: 2px;">BAT: 85 | BWL: 40</div>
</div>
```
*Selection State (`.card.selected`):* `border-color: #16a34a; background: rgba(22, 163, 74, 0.12); transform: translateY(-3px);`

---

### B. Match Scoreboard HUD (`.scoreboard`)
```html
<div class="scoreboard grid grid-cols-[1fr_auto_1fr] items-center gap-2 p-3 bg-black/40 border border-white/10 rounded-2xl">
  <!-- Team 1 -->
  <div class="text-center">
    <div class="text-[10px] tracking-widest uppercase text-gray-400">INDIA</div>
    <div class="font-display-xl text-4xl text-white leading-none">84/2</div>
    <div class="text-[11px] text-gray-400">Overs 5.1</div>
  </div>

  <!-- Innings & Target Center Badge -->
  <div class="text-center px-3">
    <span class="inline-block bg-primary/10 border border-primary/20 text-primary text-[10px] font-medium px-2.5 py-0.5 rounded-full mb-1">
      2nd INNINGS
    </span>
    <div class="text-[11px] text-yellow-400 font-semibold">Target: 95</div>
    <div class="text-[10px] text-yellow-300">Need 11 off 5 balls</div>
  </div>

  <!-- Team 2 -->
  <div class="text-center">
    <div class="text-[10px] tracking-widest uppercase text-gray-400">AUSTRALIA</div>
    <div class="font-display-xl text-4xl text-white leading-none">94/4</div>
    <div class="text-[11px] text-gray-400">Completed</div>
  </div>
</div>
```

---

### C. Round Resolution Matrix (Batter vs Bowler Duel)
```html
<div class="grid grid-cols-[1fr_50px_1fr] gap-2 items-center bg-black/50 border border-white/10 rounded-2xl p-3.5">
  <!-- Batter Card (Left) -->
  <div class="p-2.5 rounded-xl border border-green-500/20 bg-white/[0.04] text-center flex flex-col items-center">
    <span class="text-[8px] font-bold tracking-wider px-2 py-0.5 rounded-full bg-green-500/15 text-green-400 mb-2">BATTER</span>
    <img src="/media/players/batter.png" class="w-24 h-24 object-cover rounded-lg border border-white/10 mb-2" alt="Batter"/>
    <div class="text-xs font-semibold text-white">Rohit Sharma</div>
    <div class="w-full flex justify-between items-center text-[9px] font-bold px-1.5 py-1 rounded bg-purple-500/15 border border-purple-500/20 text-purple-300 mt-1">
      <span>Opener Bonus</span>
      <span>+10</span>
    </div>
    <div class="w-full flex justify-between items-center border-t border-white/10 pt-1.5 mt-1.5">
      <span class="text-[8px] uppercase tracking-wider text-gray-400">TOTAL</span>
      <span class="text-lg font-bold text-white">92</span>
    </div>
  </div>

  <!-- Center Outcome Circle -->
  <div class="flex flex-col items-center justify-center text-center">
    <div class="w-10 h-10 rounded-full flex items-center justify-center text-xl bg-green-500/15 border-2 border-green-500/40 text-green-400">
      🏏
    </div>
    <span class="font-label-caps text-xs text-gray-500 tracking-widest mt-1">VS</span>
    <span class="text-[9px] text-gray-300 font-semibold mt-0.5">+18 Runs</span>
  </div>

  <!-- Bowler Card (Right) -->
  <div class="p-2.5 rounded-xl border border-red-500/20 bg-white/[0.04] text-center flex flex-col items-center">
    <span class="text-[8px] font-bold tracking-wider px-2 py-0.5 rounded-full bg-red-500/15 text-red-400 mb-2">BOWLER</span>
    <img src="/media/players/bowler.png" class="w-24 h-24 object-cover rounded-lg border border-white/10 mb-2" alt="Bowler"/>
    <div class="text-xs font-semibold text-white">Mitchell Starc</div>
    <div class="w-full flex justify-between items-center text-[9px] font-bold px-1.5 py-1 rounded bg-yellow-500/15 border border-yellow-500/20 text-yellow-300 mt-1">
      <span>Pace Support</span>
      <span>+2</span>
    </div>
    <div class="w-full flex justify-between items-center border-t border-white/10 pt-1.5 mt-1.5">
      <span class="text-[8px] uppercase tracking-wider text-gray-400">TOTAL</span>
      <span class="text-lg font-bold text-white">78</span>
    </div>
  </div>
</div>
```

---

### D. Interactive Buttons & Triggers

#### 1. Play Button (`.btn-play`)
```html
<button class="w-full py-3 px-6 rounded-xl font-semibold font-body-lg text-white bg-green-600 hover:bg-green-700 active:scale-[0.98] transition-all shadow-[0_0_15px_rgba(34,197,94,0.3)]">
  Play Card →
</button>
```

#### 2. Boost Button (`.boost-btn`)
```css
.boost-btn {
  background: rgba(99, 102, 241, 0.1);
  border: 1px solid rgba(99, 102, 241, 0.3);
  color: #a5b4fc;
  border-radius: 10px;
  padding: 7px 10px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}
.boost-btn.active {
  background: rgba(234, 179, 8, 0.15);
  border-color: rgba(234, 179, 8, 0.4);
  color: #fbbf24;
  animation: pulse-boost 1.5s infinite;
}
@keyframes pulse-boost {
  0%, 100% { box-shadow: 0 0 0 0 rgba(234, 179, 8, 0.3); }
  50% { box-shadow: 0 0 0 6px rgba(234, 179, 8, 0); }
}
```

#### 3. Support Trigger Button (`.support-trigger-btn`)
```html
<button class="bg-yellow-500/10 border border-yellow-500/30 text-yellow-400 rounded-xl px-3 py-1.5 text-xs font-semibold hover:bg-yellow-500/20 transition-colors">
  🛡️ Support
</button>
```

---

### E. Fixed Bottom Navigation Bar
```html
<nav class="fixed bottom-0 left-0 right-0 h-[80px] bg-[#191c1f]/95 backdrop-blur-lg border-t border-white/10 z-40">
  <div class="grid grid-cols-5 h-full max-w-md mx-auto">
    <a href="/app/lobby/" class="flex flex-col items-center justify-center gap-1 text-primary relative after:content-[''] after:absolute after:-bottom-0 after:left-0 after:w-full after:h-[2px] after:bg-primary after:shadow-[0_0_10px_rgba(107,251,154,1)]">
      <span class="material-symbols-outlined text-[22px]" style="font-variation-settings: 'FILL' 1;">sports_cricket</span>
      <span class="text-[10px] font-medium">Play</span>
    </a>
    <a href="/app/my-decks/" class="flex flex-col items-center justify-center gap-1 text-gray-400 hover:text-primary transition-colors">
      <span class="material-symbols-outlined text-[22px]">style</span>
      <span class="text-[10px] font-medium">Decks</span>
    </a>
    <a href="/app/tournaments/" class="flex flex-col items-center justify-center gap-1 text-gray-400 hover:text-primary transition-colors">
      <span class="material-symbols-outlined text-[22px]">emoji_events</span>
      <span class="text-[10px] font-medium">Compete</span>
    </a>
    <a href="/app/watch/" class="flex flex-col items-center justify-center gap-1 text-gray-400 hover:text-primary transition-colors">
      <span class="material-symbols-outlined text-[22px]">visibility</span>
      <span class="text-[10px] font-medium">Watch</span>
    </a>
    <a href="/app/profile/" class="flex flex-col items-center justify-center gap-1 text-gray-400 hover:text-primary transition-colors">
      <span class="material-symbols-outlined text-[22px]">account_circle</span>
      <span class="text-[10px] font-medium">Profile</span>
    </a>
  </div>
</nav>
```

---

## 🛠️ 6. Rules for Creating New Pages

When developing new pages or updating existing UI in S7:
1. **Always inherit from `base.html`** or include the Tailwind configuration with the custom colors, fonts (`Bebas Neue` & `DM Sans`), and Material Symbols Outlined.
2. **Never use plain raw CSS colors** like `red`, `blue`, or `green`. Use the tailored tokens: `#6bfb9a` / `primary` for actions, `#fbbf24` for boosts & alerts, `#f87171` for wickets/errors.
3. **Always wrap card surfaces in glass containers** (`.glass`, `.glass-card`) with hairline borders (`border: 1px solid rgba(255,255,255,0.08)`).
4. **Use uppercase `Bebas Neue`** for headings, scores, numbers, tab titles, and badges; use `DM Sans` for body copy and detailed statistics.
5. **Mobile-first padding & spacing:** Keep bottom clearance (`pb-28` or `pb-32`) so content is never covered by the fixed 80px bottom navigation bar.
