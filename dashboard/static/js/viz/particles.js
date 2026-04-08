/**
 * Particles — data transfer sparkles, confetti, ambient effects (PixiJS 7).
 */

import { getApp } from './viz-scene.js';

/** Sparkle burst at a position (e.g., when data packet is absorbed). */
export function spawnSparkle(container, x, y, color, count = 12) {
    const app = getApp();
    const parts = [];
    const c = new PIXI.Container();
    c.x = x;
    c.y = y;

    for (let i = 0; i < count; i++) {
        const p = new PIXI.Graphics();
        p.beginFill(color);
        p.drawRect(-1, -1, 3, 3);
        p.endFill();
        const angle = (i / count) * Math.PI * 2;
        parts.push({
            gfx: p,
            vx: Math.cos(angle) * (1 + Math.random() * 2),
            vy: Math.sin(angle) * (1 + Math.random() * 2),
        });
        c.addChild(p);
    }
    container.addChild(c);

    let life = 0.6;
    const tick = (dt) => {
        const d = dt / 60;
        life -= d;
        for (const p of parts) {
            p.gfx.x += p.vx;
            p.gfx.y += p.vy;
            p.gfx.alpha = Math.max(life / 0.6, 0);
        }
        if (life <= 0) {
            app.ticker.remove(tick);
            c.destroy({ children: true });
        }
    };
    app.ticker.add(tick);
}

/** Celebration confetti. */
export function spawnConfetti(container, cx, cy) {
    const app = getApp();
    const colors = [0x4ade80, 0x60a5fa, 0xa78bfa, 0xfb923c, 0x34d399, 0xf87171, 0xfbbf24];
    const parts = [];
    const c = new PIXI.Container();

    for (let i = 0; i < 60; i++) {
        const p = new PIXI.Graphics();
        const clr = colors[Math.floor(Math.random() * colors.length)];
        p.beginFill(clr);
        p.drawRect(0, 0, 4, 4);
        p.endFill();
        p.x = cx + (Math.random() - 0.5) * 200;
        p.y = cy - 40 - Math.random() * 80;
        c.addChild(p);
        parts.push({
            gfx: p,
            vx: (Math.random() - 0.5) * 2,
            vy: Math.random() * 1.5 + 0.5,
            spin: (Math.random() - 0.5) * 0.1,
        });
    }
    container.addChild(c);

    let life = 5;
    const tick = (dt) => {
        const d = dt / 60;
        life -= d;
        for (const p of parts) {
            p.gfx.x += p.vx;
            p.gfx.y += p.vy;
            p.vy += 0.5 * d;
            p.gfx.rotation += p.spin;
        }
        if (life <= 0) {
            app.ticker.remove(tick);
            c.destroy({ children: true });
        }
    };
    app.ticker.add(tick);
}

/** Room ambient glow pulse. */
export function pulseRoom(roomContainer, color, duration = 0.8) {
    const app = getApp();
    const flash = new PIXI.Graphics();
    flash.beginFill(color, 0.08);
    flash.drawRect(-400, -200, 800, 500);
    flash.endFill();
    roomContainer.addChild(flash);

    let t = 0;
    const tick = (dt) => {
        t += dt / 60;
        flash.alpha = Math.sin((t / duration) * Math.PI);
        if (t >= duration) {
            app.ticker.remove(tick);
            flash.destroy();
        }
    };
    app.ticker.add(tick);
}
