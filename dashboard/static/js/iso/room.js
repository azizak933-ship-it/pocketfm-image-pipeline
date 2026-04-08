/**
 * Room — isometric floor, walls, carpet, window, and decorations (PixiJS 7).
 */

import { TILE_W, TILE_H, tileToScreen } from './scene.js';

const COLS = 12;
const ROWS = 8;

/* ── Palette ── */
const TILE_A      = 0x1a3a4a;
const TILE_B      = 0x1e4255;
const GRID_CLR    = 0x2a5a6a;
const CARPET_A    = 0x2a2040;
const CARPET_B    = 0x322648;
const CARPET_EDGE = 0x4a3860;
const WALL_L      = 0x1e3848;
const WALL_T      = 0x2a4a5a;
const WALL_HL     = 0x3a6a7a;
const BASEBOARD   = 0x162e3a;
const WALL_H      = 80;

/* carpet bounds */
const CX1 = 3, CX2 = 10, CY1 = 1, CY2 = 6;
function onCarpet(tx, ty) { return tx >= CX1 && tx <= CX2 && ty >= CY1 && ty <= CY2; }

/* ── Diamond tile ── */
function diamond(g, x, y, color, line, lineA) {
    g.beginFill(color);
    g.moveTo(x, y - TILE_H / 2);
    g.lineTo(x + TILE_W / 2, y);
    g.lineTo(x, y + TILE_H / 2);
    g.lineTo(x - TILE_W / 2, y);
    g.closePath();
    g.endFill();
    g.lineStyle(0.5, line, lineA);
    g.moveTo(x, y - TILE_H / 2);
    g.lineTo(x + TILE_W / 2, y);
    g.lineTo(x, y + TILE_H / 2);
    g.lineTo(x - TILE_W / 2, y);
    g.closePath();
    g.lineStyle(0);
}

/* ── Walls ── */
function drawWalls(c) {
    const g = new PIXI.Graphics();

    // Left wall faces
    for (let ty = 0; ty < ROWS; ty++) {
        const { x, y } = tileToScreen(0, ty);
        g.beginFill(WALL_L);
        g.moveTo(x - TILE_W / 2, y);
        g.lineTo(x - TILE_W / 2, y - WALL_H);
        g.lineTo(x, y - TILE_H / 2 - WALL_H);
        g.lineTo(x, y - TILE_H / 2);
        g.closePath();
        g.endFill();
    }

    // Top wall faces
    for (let tx = 0; tx < COLS; tx++) {
        const { x, y } = tileToScreen(tx, 0);
        g.beginFill(WALL_T);
        g.moveTo(x, y - TILE_H / 2);
        g.lineTo(x, y - TILE_H / 2 - WALL_H);
        g.lineTo(x + TILE_W / 2, y - WALL_H);
        g.lineTo(x + TILE_W / 2, y);
        g.closePath();
        g.endFill();
    }

    // Top edge highlights
    g.lineStyle(1.5, WALL_HL, 0.5);
    const o = tileToScreen(0, 0);
    g.moveTo(o.x - TILE_W / 2, o.y - WALL_H);
    for (let ty = 0; ty < ROWS; ty++) {
        const p = tileToScreen(0, ty);
        g.lineTo(p.x - TILE_W / 2, p.y - WALL_H);
    }
    g.moveTo(o.x, o.y - TILE_H / 2 - WALL_H);
    for (let tx = 0; tx < COLS; tx++) {
        const p = tileToScreen(tx, 0);
        g.lineTo(p.x + TILE_W / 2, p.y - WALL_H);
    }
    g.lineStyle(0);

    // Baseboard along left wall
    for (let ty = 0; ty < ROWS; ty++) {
        const { x, y } = tileToScreen(0, ty);
        g.beginFill(BASEBOARD);
        g.moveTo(x - TILE_W / 2, y);
        g.lineTo(x - TILE_W / 2, y - 4);
        g.lineTo(x, y - TILE_H / 2 - 4);
        g.lineTo(x, y - TILE_H / 2);
        g.closePath();
        g.endFill();
    }
    // Baseboard along top wall
    for (let tx = 0; tx < COLS; tx++) {
        const { x, y } = tileToScreen(tx, 0);
        g.beginFill(BASEBOARD);
        g.moveTo(x, y - TILE_H / 2);
        g.lineTo(x, y - TILE_H / 2 - 4);
        g.lineTo(x + TILE_W / 2, y - 4);
        g.lineTo(x + TILE_W / 2, y);
        g.closePath();
        g.endFill();
    }

    c.addChild(g);
}

/* ── Window (3-pane on top wall, columns 5–7) ── */
function drawWindow(c) {
    const g = new PIXI.Graphics();

    for (let tx = 5; tx <= 7; tx++) {
        const { x, y } = tileToScreen(tx, 0);
        // face corners
        const bl_x = x, bl_y = y - TILE_H / 2;
        const br_x = x + TILE_W / 2, br_y = y;
        const tl_y = bl_y - WALL_H;
        const tr_y = br_y - WALL_H;

        const inX = 3, inTop = 18, inBot = 22;
        // interpolate slope: across face width, y changes by (br_y - bl_y)
        const slopePerPx = (br_y - bl_y) / (br_x - bl_x);
        const wl = bl_x + inX;
        const wr = br_x - inX;
        const wt_l = tl_y + inTop + inX * slopePerPx;
        const wt_r = tr_y + inTop - inX * slopePerPx;
        const wb_l = bl_y - inBot + inX * slopePerPx;
        const wb_r = br_y - inBot - inX * slopePerPx;

        // frame
        g.beginFill(0x152530);
        g.moveTo(wl - 2, wt_l - 2);
        g.lineTo(wr + 2, wt_r - 2);
        g.lineTo(wr + 2, wb_r + 2);
        g.lineTo(wl - 2, wb_l + 2);
        g.closePath();
        g.endFill();

        // glass
        g.beginFill(0x5599bb, 0.35);
        g.moveTo(wl, wt_l);
        g.lineTo(wr, wt_r);
        g.lineTo(wr, wb_r);
        g.lineTo(wl, wb_l);
        g.closePath();
        g.endFill();

        // glass highlight (top-right strip)
        g.beginFill(0xaaddee, 0.1);
        g.moveTo(wr - 4, wt_r + 1);
        g.lineTo(wr - 1, wt_r + 1);
        g.lineTo(wr - 1, wt_r + 12);
        g.lineTo(wr - 4, wt_r + 12);
        g.closePath();
        g.endFill();

        // center divider
        const ml = (wt_l + wb_l) / 2;
        const mr = (wt_r + wb_r) / 2;
        g.lineStyle(1.5, 0x152530, 0.9);
        g.moveTo(wl, ml);
        g.lineTo(wr, mr);
        g.lineStyle(0);
    }

    // Light cone on floor beneath window
    const wl = tileToScreen(5, 0);
    const wr = tileToScreen(8, 0);
    g.beginFill(0x5599bb, 0.04);
    g.moveTo(wl.x + TILE_W / 2, wl.y);
    g.lineTo(wr.x, wr.y - TILE_H / 2);
    g.lineTo(wr.x + TILE_W, wr.y + TILE_H);
    g.lineTo(wl.x, wl.y + TILE_H);
    g.closePath();
    g.endFill();

    c.addChild(g);
}

/* ── Wall clock (left wall, ty≈2) ── */
function drawClock(c) {
    const { x, y } = tileToScreen(0, 2);
    const g = new PIXI.Graphics();
    const cx = x - TILE_W / 2 + 4;
    const cy = y - 55;

    g.beginFill(0x333340);
    g.drawCircle(cx, cy, 8);
    g.endFill();
    g.beginFill(0x99a0aa);
    g.drawCircle(cx, cy, 6);
    g.endFill();
    g.lineStyle(1, 0x222230);
    g.moveTo(cx, cy);
    g.lineTo(cx + 3, cy - 2);
    g.moveTo(cx, cy);
    g.lineTo(cx, cy - 4);
    g.lineStyle(0);
    g.beginFill(0x222230);
    g.drawCircle(cx, cy, 1);
    g.endFill();

    c.addChild(g);
}

/* ── Small poster on left wall ── */
function drawPoster(c) {
    const { x, y } = tileToScreen(0, 5);
    const g = new PIXI.Graphics();
    const px = x - TILE_W / 2 + 4;
    const py = y - 52;

    g.beginFill(0x444455);
    g.drawRect(px - 8, py - 10, 16, 20);
    g.endFill();
    g.beginFill(0x2a4a5a);
    g.drawRect(px - 7, py - 9, 14, 18);
    g.endFill();
    // design lines
    g.beginFill(0x4a8a9a);
    g.drawRect(px - 5, py - 6, 10, 2);
    g.drawRect(px - 5, py - 1, 10, 2);
    g.drawRect(px - 5, py + 4, 6, 2);
    g.endFill();

    c.addChild(g);
}

/* ── Potted plant ── */
function drawPlant(c, tx, ty) {
    const { x, y } = tileToScreen(tx, ty);
    const g = new PIXI.Graphics();

    // pot
    g.beginFill(0x8B4513);
    g.moveTo(x - 5, y - 6);
    g.lineTo(x + 5, y - 6);
    g.lineTo(x + 4, y);
    g.lineTo(x - 4, y);
    g.closePath();
    g.endFill();
    g.beginFill(0x6b3410);
    g.drawRect(x - 6, y - 7, 12, 2);
    g.endFill();

    // leaves
    g.beginFill(0x2d8b46);
    g.drawEllipse(x, y - 14, 8, 5);
    g.drawEllipse(x + 2, y - 18, 6, 4);
    g.endFill();
    g.beginFill(0x1a6b30);
    g.drawEllipse(x - 3, y - 12, 5, 3);
    g.endFill();
    g.beginFill(0x3aad5c);
    g.drawEllipse(x - 4, y - 16, 5, 4);
    g.endFill();

    // stem
    g.beginFill(0x4a7a3a);
    g.drawRect(x - 1, y - 12, 2, 6);
    g.endFill();

    c.addChild(g);
}

/* ── Floor tiles ── */
function drawFloor(c) {
    const g = new PIXI.Graphics();

    for (let tx = 0; tx < COLS; tx++) {
        for (let ty = 0; ty < ROWS; ty++) {
            const { x, y } = tileToScreen(tx, ty);
            if (onCarpet(tx, ty)) {
                diamond(g, x, y, (tx + ty) % 2 === 0 ? CARPET_A : CARPET_B, CARPET_EDGE, 0.35);
            } else {
                diamond(g, x, y, (tx + ty) % 2 === 0 ? TILE_A : TILE_B, GRID_CLR, 0.25);
            }
        }
    }

    // carpet border highlight
    g.lineStyle(1.5, CARPET_EDGE, 0.5);
    const c1 = tileToScreen(CX1, CY1);
    const c2 = tileToScreen(CX2 + 1, CY1);
    const c3 = tileToScreen(CX2 + 1, CY2 + 1);
    const c4 = tileToScreen(CX1, CY2 + 1);
    g.moveTo(c1.x, c1.y);
    g.lineTo(c2.x, c2.y);
    g.lineTo(c3.x, c3.y);
    g.lineTo(c4.x, c4.y);
    g.closePath();
    g.lineStyle(0);

    c.addChild(g);
}

/* ── Build ── */
export function buildRoom(container) {
    drawWalls(container);
    drawWindow(container);
    drawClock(container);
    drawPoster(container);
    drawFloor(container);
    drawPlant(container, 0.5, 7);
    drawPlant(container, 11, 0.5);
}
