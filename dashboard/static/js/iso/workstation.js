/**
 * Workstations — 5 desks with chairs, monitors, keyboards, accessories (PixiJS 7).
 */

import { TILE_W, TILE_H, tileToScreen } from './scene.js';

export const WORKSTATION_DEFS = [
    { id: 'sheets_reader',    tile: [2, 2], color: 0x4ade80, label: 'Sheets Reader',  mug: true },
    { id: 'prompt_generator', tile: [5, 2], color: 0x60a5fa, label: 'Prompt Gen',     mug: false },
    { id: 'prompt_verifier',  tile: [8, 2], color: 0xa78bfa, label: 'Verifier',       mug: true },
    { id: 'image_generator',  tile: [5, 5], color: 0xfb923c, label: 'Image Gen',      mug: false },
    { id: 'sheets_writer',    tile: [8, 5], color: 0x34d399, label: 'Sheets Writer',  mug: true },
];

function darken(c, f) {
    return ((((c >> 16) & 0xff) * f) << 16) |
           ((((c >> 8) & 0xff) * f) << 8) |
           (((c & 0xff) * f));
}

function lighten(c, f) {
    const r = Math.min(255, ((c >> 16) & 0xff) * f);
    const g = Math.min(255, ((c >> 8) & 0xff) * f);
    const b = Math.min(255, (c & 0xff) * f);
    return (Math.round(r) << 16) | (Math.round(g) << 8) | Math.round(b);
}

/* ── Isometric chair ── */
function drawChair(g, x, y, color) {
    const seatW = TILE_W * 0.5;
    const seatH = TILE_H * 0.5;
    const legH = 6;
    const backH = 16;

    // Chair legs (4 small lines)
    g.beginFill(0x333340);
    g.drawRect(x - seatW / 2, y + seatH / 2, 2, legH);
    g.drawRect(x + seatW / 2 - 2, y + seatH / 2, 2, legH);
    g.drawRect(x - 2, y - seatH / 2 + legH, 2, legH);
    g.drawRect(x, y + seatH / 2, 2, legH - 2);
    g.endFill();

    // Seat cushion (diamond)
    g.beginFill(darken(color, 0.5));
    g.moveTo(x, y - seatH / 2);
    g.lineTo(x + seatW / 2, y);
    g.lineTo(x, y + seatH / 2);
    g.lineTo(x - seatW / 2, y);
    g.closePath();
    g.endFill();
    // cushion highlight
    g.beginFill(darken(color, 0.65));
    g.moveTo(x, y - seatH / 2 + 2);
    g.lineTo(x + seatW / 2 - 3, y);
    g.lineTo(x, y + seatH / 2 - 2);
    g.lineTo(x - seatW / 2 + 3, y);
    g.closePath();
    g.endFill();

    // Chair back (small rectangle behind)
    g.beginFill(darken(color, 0.4));
    g.drawRect(x - seatW / 2, y - seatH / 2 - backH, seatW * 0.3, backH);
    g.endFill();
    g.beginFill(darken(color, 0.55));
    g.drawRect(x - seatW / 2 + 1, y - seatH / 2 - backH + 1, seatW * 0.3 - 2, backH - 2);
    g.endFill();
}

/* ── Desk + monitor + keyboard + accessories ── */
function drawDesk(container, def) {
    const { x, y } = tileToScreen(def.tile[0], def.tile[1]);
    const g = new PIXI.Graphics();
    const deskW = TILE_W * 0.85;
    const deskH = TILE_H * 0.85;
    const dkH = 14;

    // Chair behind desk (offset backward)
    drawChair(g, x - 2, y + TILE_H * 0.7, def.color);

    // === Desk top face ===
    g.beginFill(0x3a3a50);
    g.moveTo(x, y - deskH / 2 - dkH);
    g.lineTo(x + deskW / 2, y - dkH);
    g.lineTo(x, y + deskH / 2 - dkH);
    g.lineTo(x - deskW / 2, y - dkH);
    g.closePath();
    g.endFill();
    // top face highlight
    g.beginFill(0x444460, 0.5);
    g.moveTo(x, y - deskH / 2 - dkH + 2);
    g.lineTo(x + deskW / 2 - 3, y - dkH);
    g.lineTo(x, y + deskH / 2 - dkH - 2);
    g.lineTo(x - deskW / 2 + 3, y - dkH);
    g.closePath();
    g.endFill();

    // === Desk right face ===
    g.beginFill(0x2a2a3a);
    g.moveTo(x, y + deskH / 2 - dkH);
    g.lineTo(x + deskW / 2, y - dkH);
    g.lineTo(x + deskW / 2, y);
    g.lineTo(x, y + deskH / 2);
    g.closePath();
    g.endFill();

    // === Desk left face ===
    g.beginFill(0x222233);
    g.moveTo(x, y + deskH / 2 - dkH);
    g.lineTo(x - deskW / 2, y - dkH);
    g.lineTo(x - deskW / 2, y);
    g.lineTo(x, y + deskH / 2);
    g.closePath();
    g.endFill();

    // Drawer handle on right face
    g.beginFill(0x555570);
    const dhx = x + deskW / 4;
    const dhy = y - dkH / 2 + 2;
    g.drawRect(dhx - 3, dhy, 6, 1);
    g.endFill();

    // === Monitor ===
    const monW = 16, monH = 12;
    const monY = y - dkH - monH - 4;
    // stand
    g.beginFill(0x333340);
    g.drawRect(x - 1, y - dkH - 4, 2, 4);
    g.endFill();
    g.beginFill(0x333340);
    g.drawRect(x - 3, y - dkH - 2, 6, 2);
    g.endFill();
    // bezel
    g.beginFill(0x1a1a28);
    g.drawRoundedRect(x - monW / 2 - 1, monY - 1, monW + 2, monH + 2, 1);
    g.endFill();
    // screen
    g.beginFill(0x0a0a18);
    g.drawRect(x - monW / 2, monY, monW, monH);
    g.endFill();
    // screen glow (station color)
    g.beginFill(def.color, 0.15);
    g.drawRect(x - monW / 2, monY, monW, monH);
    g.endFill();
    // screen content lines
    g.beginFill(def.color, 0.3);
    g.drawRect(x - monW / 2 + 2, monY + 2, 8, 1);
    g.drawRect(x - monW / 2 + 2, monY + 4, 10, 1);
    g.drawRect(x - monW / 2 + 2, monY + 6, 6, 1);
    g.drawRect(x - monW / 2 + 2, monY + 8, 9, 1);
    g.endFill();
    // power LED
    g.beginFill(def.color, 0.8);
    g.drawRect(x + monW / 2 - 3, monY + monH - 2, 2, 1);
    g.endFill();

    // === Keyboard ===
    g.beginFill(0x2a2a38);
    // small isometric slab on desk surface
    g.moveTo(x, y - dkH - 2);
    g.lineTo(x + 6, y - dkH + 1);
    g.lineTo(x, y - dkH + 4);
    g.lineTo(x - 6, y - dkH + 1);
    g.closePath();
    g.endFill();
    // key dots
    g.beginFill(0x444458, 0.6);
    g.drawRect(x - 3, y - dkH, 2, 1);
    g.drawRect(x, y - dkH, 2, 1);
    g.drawRect(x - 2, y - dkH + 2, 2, 1);
    g.drawRect(x + 1, y - dkH + 2, 2, 1);
    g.endFill();

    // === Mug (on some desks) ===
    if (def.mug) {
        const mx = x + deskW / 4 - 2;
        const my = y - dkH - 5;
        g.beginFill(0xdddddd);
        g.drawRect(mx - 2, my, 4, 5);
        g.endFill();
        g.beginFill(0xcccccc);
        g.drawRect(mx - 2, my, 4, 1);
        g.endFill();
        // coffee fill
        g.beginFill(0x5a3a1a);
        g.drawRect(mx - 1, my + 1, 2, 2);
        g.endFill();
        // handle
        g.beginFill(0xbbbbbb);
        g.drawRect(mx + 2, my + 1, 1, 3);
        g.drawRect(mx + 3, my + 2, 1, 1);
        g.endFill();
    }

    container.addChild(g);

    // === Activity indicator (separate so we can control alpha) ===
    const indicator = new PIXI.Graphics();
    // Glow ring around monitor
    indicator.lineStyle(2, def.color, 0.6);
    indicator.drawRoundedRect(x - monW / 2 - 3, monY - 3, monW + 6, monH + 6, 2);
    indicator.lineStyle(0);
    indicator.alpha = 0;
    container.addChild(indicator);

    // === Label ===
    const label = new PIXI.Text(def.label, {
        fontSize: 9,
        fill: 0x7a7a98,
        fontFamily: 'monospace',
        align: 'center',
    });
    label.anchor.set(0.5, 0);
    label.x = x;
    label.y = y + deskH / 2 + 18;
    container.addChild(label);

    return { id: def.id, tile: def.tile, screenPos: { x, y }, color: def.color, indicator };
}

export function createWorkstations(container) {
    const ws = {};
    for (const def of WORKSTATION_DEFS) {
        ws[def.id] = drawDesk(container, def);
    }
    return ws;
}
