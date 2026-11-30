/* ============================================================
 * 专注小蛙 · 共享池塘场景 v1.9.8
 *
 * 用于每日校准的「自然观察」/「专注教学」，以及成长日记的陪伴场景：固定、低刺激、
 * 睁眼观察。复用 PondEffects / DressUp 的同一套小蛙、装扮、荷叶
 * 几何，只做缓慢同步起伏、规律水面波纹与一次受控原地跳跃；
 * 没有剧情、奖励、闪光、自动跳跃或追踪任务；成长日记场景不创建校准
 * 计时、脑电采集或教学状态机。
 * ============================================================ */
(function () {
  "use strict";

  const BOB_PERIOD_SEC = 4.0;
  const BOB_MIN = 8;
  const BOB_MAX = 12;
  const JUMP_SEC = 0.9;
  const JUMP_TAKEOFF_SEC = 0.16;
  const JUMP_LAND_SEC = 0.62;
  const RIPPLE_PERIOD_SEC = 3.8;
  const BREATH_PERIOD_SEC = 5.6;

  function palette() {
    if (window.SkyTheme && window.SkyTheme.palette) {
      try {
        return window.SkyTheme.palette(window.SkyTheme.sky());
      } catch (_) { /* 回退到固定日间色 */ }
    }
    return {
      sky: ["#e7f7f4", "#d6f0ea", "#c6e9e2"],
      water: ["#a9dfe3", "#78c3cf"],
      hills: ["rgba(184, 224, 211, .72)", "rgba(157, 207, 197, .84)"],
      flora: "none", frog: "none",
    };
  }

  function create(canvas, options) {
    if (!canvas || !canvas.getContext) return null;
    const opts = options || {};
    const ctx = canvas.getContext("2d");
    // pond-effects.js 用 const 声明，挂在全局词法作用域而不是 window 上。
    const PE = window.PondEffects || (typeof PondEffects !== "undefined" ? PondEffects : null);
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    const bobMin = Number.isFinite(opts.bobMin) ? opts.bobMin : BOB_MIN;
    const bobMax = Number.isFinite(opts.bobMax) ? opts.bobMax : BOB_MAX;
    const scaleMin = Number.isFinite(opts.scaleMin) ? opts.scaleMin : 0.78;
    const scaleMax = Number.isFinite(opts.scaleMax) ? opts.scaleMax : 1.15;
    const scaleBoost = Number.isFinite(opts.scaleBoost) ? opts.scaleBoost : 1;
    const breathing = opts.breathing === true;
    let raf = 0;
    let running = false;
    let lastTick = 0;
    let clock = 0;
    let blinkT = -1;
    let blinkCount = 0;
    let nextBlink = 4.5;
    let jumpT = -1;
    let takeoffRippled = false;
    let landRippled = false;
    let nextRipple = RIPPLE_PERIOD_SEC;
    let outfit = opts.outfit ? Object.assign({}, opts.outfit) : null;
    let ro = null;
    const ripples = [];
    let w = 0, h = 0, dpr = 1;

    function resize() {
      const rect = canvas.getBoundingClientRect();
      const cssW = Math.max(opts.minWidth || 280, rect.width || 640);
      const cssH = Math.max(opts.minHeight || 160, rect.height || cssW * 9 / 16);
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(cssW * dpr);
      canvas.height = Math.round(cssH * dpr);
      w = cssW;
      h = cssH;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function currentOutfit() {
      if (outfit) return outfit;
      if (window.DressUp && typeof DressUp.wearing === "function") {
        try { return DressUp.wearing(); } catch (_) { /* ignore */ }
      }
      return {};
    }

    function setOutfit(next) {
      outfit = next ? Object.assign({}, next) : null;
      if (!running) draw();
      return api;
    }

    function bobAmplitude() {
      // 校准默认 ±8～12px；成长日记传入 ±5～8px，按实际画布高度缩放。
      return Math.max(bobMin, Math.min(bobMax, h * 0.0228));
    }

    function bobValue() {
      if (reduced.matches) return 0;
      return Math.sin(clock * (Math.PI * 2 / BOB_PERIOD_SEC)) * bobAmplitude();
    }

    function breathScale() {
      if (!breathing || reduced.matches) return 1;
      // 只做极轻微的纵向呼吸，不拉伸四肢、不改变装扮比例。
      return 1 + Math.sin(clock * (Math.PI * 2 / BREATH_PERIOD_SEC)) * 0.006;
    }

    function sceneScale() {
      // 先沿用 v1.9.7 的宽度比例，再按场景放大；校准默认 boost=1，
      // 因此原有校准构图不会变化。
      const base = Math.min(1.15, Math.max(0.78, w / 720));
      // 高度适配只用于成长日记的矮卡片；校准保持 v1.9.7 的宽度比例。
      const heightFit = opts.heightFit ? Math.min(1, Math.max(0.6, h / 260)) : 1;
      return Math.max(scaleMin, Math.min(scaleMax, base * scaleBoost * heightFit));
    }

    function jumpPose() {
      if (jumpT < 0) return { lift: 0, dip: 0, squash: 1, phase: "idle" };
      const u = Math.max(0, Math.min(1, jumpT / JUMP_SEC));
      const height = Math.max(30, Math.min(54, h * 0.10));
      if (u < JUMP_TAKEOFF_SEC) {
        const k = u / JUMP_TAKEOFF_SEC;
        return {
          lift: 0,
          dip: 4 * (1 - Math.cos(k * Math.PI / 2)),
          squash: 1 - 0.08 * (1 - Math.cos(k * Math.PI / 2)),
          phase: "crouch",
        };
      }
      if (u < JUMP_LAND_SEC) {
        const k = (u - JUMP_TAKEOFF_SEC) / (JUMP_LAND_SEC - JUMP_TAKEOFF_SEC);
        return {
          lift: Math.sin(k * Math.PI) * height,
          // 腾空时荷叶轻轻回弹；水面中心的波纹不跟着青蛙移动。
          dip: -3 * Math.sin(k * Math.PI),
          squash: 1.035,
          phase: "air",
        };
      }
      const k = Math.min(1, (u - JUMP_LAND_SEC) / (1 - JUMP_LAND_SEC));
      const c = Math.sin(k * Math.PI);
      return {
        lift: 0,
        dip: 6 * c,
        squash: 1 - 0.065 * c,
        phase: "land",
      };
    }

    function addRipple(strength) {
      if (reduced.matches) return;
      ripples.push({
        age: 0,
        life: 2.8 + (strength > 0.8 ? 0.5 : 0),
        strength: Math.max(0.35, Math.min(1, strength)),
      });
      if (ripples.length > 8) ripples.splice(0, ripples.length - 8);
    }

    function lily(cx, cy, scale) {
      ctx.save();
      ctx.translate(cx, cy);
      ctx.scale(scale, scale);
      if (PE && PE.paintLily) PE.paintLily(ctx);
      ctx.restore();
    }

    function frog(cx, cy, scale, t, lift, squash) {
      if (!PE || !PE.paintFrog) return;
      const set = currentOutfit();
      const breathe = breathScale();
      const shapes = window.DressUp && DressUp.skinEllipses
        ? DressUp.skinEllipses(set, PE.frogEllipses)
        : PE.frogEllipses;
      const mouth = window.DressUp && DressUp.skinMouth
        ? DressUp.skinMouth(set)
        : PE.frogMouth;
      const skin = window.DressUp && DressUp.skin
        ? DressUp.skin(set)
        : { deep: "#346951", body: "#609b68" };
      const liftRatio = Math.min(1, (lift || 0) / 54);

      // 影子留在荷叶上，不随青蛙身体一起飞起；腾空越高越柔。
      ctx.save();
      ctx.globalAlpha = 0.14 * (1 - 0.62 * liftRatio);
      ctx.fillStyle = "#1d6f86";
      ctx.beginPath();
      ctx.ellipse(cx, cy + 30 * scale, 25 * scale, 8 * scale, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      ctx.save();
      ctx.translate(cx, cy - (lift || 0));
      // 起跳压缩/腾空伸展/落地缓冲与轻微呼吸都作用于整只青蛙，
      // 背饰、面饰、颈饰和光效一起同步，不会脱离身体。
      ctx.scale(scale * (1 + (1 - squash) * 0.35), scale * squash * breathe);
      if (window.DressUp) DressUp.drawCanvas(ctx, "back", t, set);
      PE.paintFrog(ctx, shapes, mouth);
      if (blinkT >= 0 && blinkT < 0.16) {
        // 轻眨眼：用当前肤色盖住眼白，不做夸张表情或突然睁大。
        ctx.fillStyle = skin.body || "#609b68";
        [-14, 14].forEach(function (x) {
          ctx.beginPath();
          ctx.ellipse(x, -12, 10, 10, 0, 0, Math.PI * 2);
          ctx.fill();
        });
        ctx.strokeStyle = skin.deep || "#346951";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(-20, -12); ctx.quadraticCurveTo(-14, -8, -8, -12);
        ctx.moveTo(8, -12); ctx.quadraticCurveTo(14, -8, 20, -12);
        ctx.stroke();
      }
      if (window.DressUp) DressUp.drawCanvas(ctx, "front", t, set);
      ctx.restore();
    }

    function drawRipples(waterY) {
      if (!ripples.length) return;
      ctx.save();
      for (const r of ripples) {
        const u = Math.max(0, Math.min(1, r.age / r.life));
        if (u >= 1) continue;
        const rx = 48 + u * (76 + r.strength * 30);
        const ry = 14 + u * (18 + r.strength * 10);
        const alpha = (0.16 * r.strength) * Math.pow(1 - u, 1.6);
        ctx.strokeStyle = "rgba(255,255,255," + alpha.toFixed(3) + ")";
        ctx.lineWidth = 1.1 + 0.5 * r.strength;
        ctx.beginPath();
        ctx.ellipse(w * 0.5, waterY, rx, ry, 0, 0, Math.PI * 2);
        ctx.stroke();
        if (r.strength > 0.8 && u < 0.55) {
          ctx.strokeStyle = "rgba(255,255,255," + (alpha * 0.52).toFixed(3) + ")";
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.ellipse(w * 0.5, waterY, rx * 0.74, ry * 0.74, 0, 0, Math.PI * 2);
          ctx.stroke();
        }
      }
      ctx.restore();
    }

    function draw() {
      const p = palette();
      const sky = ctx.createLinearGradient(0, 0, 0, h * 0.62);
      sky.addColorStop(0, p.sky[0]);
      sky.addColorStop(0.55, p.sky[1]);
      sky.addColorStop(1, p.sky[2]);
      ctx.fillStyle = sky;
      ctx.fillRect(0, 0, w, h);

      // 远山只保留两三层很淡的轮廓，避免强对比。
      const hillBase = h * 0.56;
      for (let i = 0; i < 2; i++) {
        ctx.fillStyle = (p.hills && p.hills[i]) || "rgba(170, 214, 202, .7)";
        ctx.beginPath();
        ctx.moveTo(-20, hillBase + i * 12);
        ctx.quadraticCurveTo(w * 0.22, hillBase - 34 + i * 12, w * 0.46, hillBase + 2 + i * 10);
        ctx.quadraticCurveTo(w * 0.72, hillBase - 22 + i * 12, w + 20, hillBase + 8 + i * 10);
        ctx.lineTo(w + 20, h);
        ctx.lineTo(-20, h);
        ctx.closePath();
        ctx.fill();
      }

      const waterTop = hillBase + 10;
      const water = ctx.createLinearGradient(0, waterTop, 0, h);
      water.addColorStop(0, (p.water && p.water[0]) || "#a9dfe3");
      water.addColorStop(1, (p.water && p.water[1]) || "#78c3cf");
      ctx.fillStyle = water;
      ctx.fillRect(0, waterTop, w, h - waterTop);

      // 极轻的水波：三条低对比正弦线，缓慢横移。
      const wavePhase = reduced.matches ? 0 : clock * 0.18;
      ctx.lineWidth = 1.2;
      for (let k = 0; k < 3; k++) {
        ctx.strokeStyle = "rgba(255,255,255," + (0.16 - k * 0.04) + ")";
        ctx.beginPath();
        for (let x = -20; x <= w + 20; x += 12) {
          const y = waterTop + 34 + k * 34 + Math.sin((x / 90) + wavePhase + k * 1.7) * 3.2;
          if (x === -20) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }

      const lilyScale = sceneScale();
      const baseLilyY = h * 0.78;
      const waterY = baseLilyY + 8;          // 水波中心固定，不随青蛙起伏
      const bob = bobValue();
      const pose = jumpPose();
      const lilyY = baseLilyY + bob + pose.dip;
      const lilyX = w * 0.5;

      // 远处的小荷叶，只做静态点景。
      lily(w * 0.19, h * 0.69, lilyScale * 0.56);
      lily(w * 0.82, h * 0.72, lilyScale * 0.48);

      // 水波从荷叶所在水面扩散，中心固定在水面，不跟随青蛙身体。
      drawRipples(waterY);

      lily(lilyX, lilyY, lilyScale);
      // 青蛙与荷叶共享 bob；跳跃时只增加向上的 lift，不产生水平位移。
      frog(lilyX, lilyY - 28 * lilyScale, lilyScale * 0.92, clock,
        pose.lift, pose.squash);
    }

    function tick(ts) {
      if (!running) return;
      raf = requestAnimationFrame(tick);
      // 30fps 足够表现轻微漂浮，也避免校准页占用过多资源。
      if (ts - lastTick < 30) return;
      const dt = Math.min(0.1, (ts - lastTick) / 1000);
      lastTick = ts;
      clock += dt;
      if (!reduced.matches) {
        nextBlink -= dt;
        if (nextBlink <= 0) {
          blinkT = 0;
          blinkCount += 1;
          nextBlink = 5.2 + Math.random() * 2.6;
        }
        if (blinkT >= 0) {
          blinkT += dt;
          if (blinkT > 0.2) blinkT = -1;
        }
        // 固定周期的轻柔水波；不是随机闪烁。
        nextRipple -= dt;
        if (nextRipple <= 0) {
          nextRipple = RIPPLE_PERIOD_SEC;
          addRipple(0.55);
        }
        for (const r of ripples) r.age += dt;
        while (ripples.length && ripples[0].age > ripples[0].life) ripples.shift();
        if (jumpT >= 0) {
          const before = jumpT;
          jumpT += dt;
          if (before < JUMP_TAKEOFF_SEC && jumpT >= JUMP_TAKEOFF_SEC && !takeoffRippled) {
            takeoffRippled = true;
            addRipple(0.65);
          }
          if (before < JUMP_LAND_SEC && jumpT >= JUMP_LAND_SEC && !landRippled) {
            landRippled = true;
            addRipple(1.0);
          }
          if (jumpT >= JUMP_SEC) {
            jumpT = -1;
            takeoffRippled = false;
            landRippled = false;
          }
        }
      }
      draw();
    }

    function start() {
      if (running) return api;
      running = true;
      resize();
      draw();
      lastTick = 0;
      if (!reduced.matches) raf = requestAnimationFrame(tick);
      return api;
    }

    function stop() {
      running = false;
      if (raf) cancelAnimationFrame(raf);
      raf = 0;
      jumpT = -1;
      takeoffRippled = false;
      landRippled = false;
      return api;
    }

    function hop() {
      // 一次跳跃未结束时不接受第二次，避免连点/重复动画。
      if (jumpT >= 0) return false;
      if (reduced.matches) {
        draw();
        return false;
      }
      jumpT = 0;
      takeoffRippled = false;
      landRippled = false;
      addRipple(0.65);
      takeoffRippled = true;
      return true;
    }

    function snapshot() {
      const pose = jumpPose();
      const scale = sceneScale();
      const bob = bobValue();
      const waterY = h * 0.78 + 8;
      const lilyY = h * 0.78 + bob + pose.dip;
      return {
        running,
        reduced: reduced.matches,
        bobAmp: bobAmplitude(),
        bobPeriod: BOB_PERIOD_SEC,
        bob,
        waterY,
        lilyY,
        frogY: lilyY - 28 * scale,
        lilyDip: pose.dip,
        jumpPhase: pose.phase,
        jumping: jumpT >= 0,
        jumpSec: JUMP_SEC,
        lift: pose.lift,
        squash: pose.squash,
        ripples: ripples.length,
        blinking: blinkT >= 0,
        blinkCount,
        breathing,
        breath: breathScale(),
        scene: opts.scene || "calibration",
        sceneScale: sceneScale(),
        outfit: Object.assign({}, currentOutfit()),
      };
    }

    function setReduced() {
      if (reduced.matches) {
        if (raf) cancelAnimationFrame(raf);
        raf = 0;
        jumpT = -1;
        draw();
      } else if (running && !raf) {
        lastTick = 0;
        raf = requestAnimationFrame(tick);
      }
    }

    const onResize = function () { resize(); draw(); };
    if (window.ResizeObserver) {
      ro = new ResizeObserver(onResize);
      ro.observe(canvas);
    } else {
      window.addEventListener("resize", onResize);
    }
    if (reduced.addEventListener) reduced.addEventListener("change", setReduced);

    const api = {
      start: start,
      stop: stop,
      hop: hop,
      resize: resize,
      refresh: function () { resize(); draw(); return api; },
      setOutfit: setOutfit,
      snapshot: snapshot,
      destroy: function () {
        stop();
        if (ro) ro.disconnect(); else window.removeEventListener("resize", onResize);
        ro = null;
        if (reduced.removeEventListener) reduced.removeEventListener("change", setReduced);
      },
    };
    return api;
  }

  window.CalmPond = {
    create: create,
    constants: { bobPeriodSec: BOB_PERIOD_SEC, jumpSec: JUMP_SEC, breathPeriodSec: BREATH_PERIOD_SEC },
  };
})();
