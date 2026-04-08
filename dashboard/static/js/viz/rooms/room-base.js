/**
 * Room Base — isometric room with floor, walls, carpet, label (PixiJS 7).
 * Stronger accent colors, compact 8x6 rooms.
 */

import { TILE_W, TILE_H, tileToScreen } from '../viz-scene.js';

const WALL_H = 70;
const TILE_A = 0x181830;
const TILE_B = 0x1c1c38;
const GRID_CLR = 0x282850;
const WALL_L = 0x1a2a40;
const WALL_T = 0x253850;
const WALL_HL = 0x3a6080;
const BASEBOARD = 0x141e2e;

function diamond(g, x, y, color, line, lineA) {
    g.beginFill(color);
    g.moveTo(x, y - TILE_H / 2);
    g.lineTo(x + TILE_W / 2, y);
    g.lineTo(x, y + TILE_H / 2);
    g.lineTo(x - TILE_W / 2, y);
    g.closePath();
    g.endFill();
    if (line) {
        g.lineStyle(0.5, line, lineA);
        g.moveTo(x, y - TILE_H / 2);
        g.lineTo(x + TILE_W / 2, y);
        g.lineTo(x, y + TILE_H / 2);
        g.lineTo(x - TILE_W / 2, y);
        g.closePath();
        g.lineStyle(0);
    }
}

function blend(a, b, t) {
    const r = (((a >> 16) & 0xff) * (1 - t) + ((b >> 16) & 0xff) * t) | 0;
    const g2 = (((a >> 8) & 0xff) * (1 - t) + ((b >> 8) & 0xff) * t) | 0;
    const bl = ((a & 0xff) * (1 - t) + (b & 0xff) * t) | 0;
    return (r << 16) | (g2 << 8) | bl;
}

export function buildRoomBase(parent, room) {
    const container = new PIXI.Container();
    container.zIndex = room.idx;
    const { origin, cols, rows, color, label } = room;

    // ── Walls ──
    const wg = new PIXI.Graphics();
    // Left wall
    for (let ty = 0; ty < rows; ty++) {
        const { x, y } = tileToScreen(origin[0], origin[1] + ty);
        wg.beginFill(WALL_L);
        wg.moveTo(x - TILE_W / 2, y);
        wg.lineTo(x - TILE_W / 2, y - WALL_H);
        wg.lineTo(x, y - TILE_H / 2 - WALL_H);
        wg.lineTo(x, y - TILE_H / 2);
        wg.closePath();
        wg.endFill();
    }
    // Top wall
    for (let tx = 0; tx < cols; tx++) {
        const { x, y } = tileToScreen(origin[0] + tx, origin[1]);
        wg.beginFill(WALL_T);
        wg.moveTo(x, y - TILE_H / 2);
        wg.lineTo(x, y - TILE_H / 2 - WALL_H);
        wg.lineTo(x + TILE_W / 2, y - WALL_H);
        wg.lineTo(x + TILE_W / 2, y);
        wg.closePath();
        wg.endFill();
    }
    // Wall highlight edges
    wg.lineStyle(1.5, WALL_HL, 0.5);
    const lt = tileToScreen(origin[0], origin[1]);
    wg.moveTo(lt.x - TILE_W / 2, lt.y - WALL_H);
    for (let ty = 0; ty < rows; ty++) {
        const p = tileToScreen(origin[0], origin[1] + ty);
        wg.lineTo(p.x - TILE_W / 2, p.y - WALL_H);
    }
    wg.moveTo(lt.x, lt.y - TILE_H / 2 - WALL_H);
    for (let tx = 0; tx < cols; tx++) {
        const p = tileToScreen(origin[0] + tx, origin[1]);
        wg.lineTo(p.x + TILE_W / 2, p.y - WALL_H);
    }
    wg.lineStyle(0);
    // Baseboards
    for (let ty = 0; ty < rows; ty++) {
        const { x, y } = tileToScreen(origin[0], origin[1] + ty);
        wg.beginFill(BASEBOARD);
        wg.moveTo(x - TILE_W / 2, y);
        wg.lineTo(x - TILE_W / 2, y - 4);
        wg.lineTo(x, y - TILE_H / 2 - 4);
        wg.lineTo(x, y - TILE_H / 2);
        wg.closePath();
        wg.endFill();
    }
    for (let tx = 0; tx < cols; tx++) {
        const { x, y } = tileToScreen(origin[0] + tx, origin[1]);
        wg.beginFill(BASEBOARD);
        wg.moveTo(x, y - TILE_H / 2);
        wg.lineTo(x, y - TILE_H / 2 - 4);
        wg.lineTo(x + TILE_W / 2, y - 4);
        wg.lineTo(x + TILE_W / 2, y);
        wg.closePath();
        wg.endFill();
    }
    // Accent strip on top wall (colored band)
    for (let tx = 0; tx < cols; tx++) {
        const { x, y } = tileToScreen(origin[0] + tx, origin[1]);
        wg.beginFill(color, 0.15);
        wg.moveTo(x, y - TILE_H / 2 - WALL_H);
        wg.lineTo(x + TILE_W / 2, y - WALL_H);
        wg.lineTo(x + TILE_W / 2, y - WALL_H + 6);
        wg.lineTo(x, y - TILE_H / 2 - WALL_H + 6);
        wg.closePath();
        wg.endFill();
    }
    container.addChild(wg);

    // ── Floor ──
    const fg = new PIXI.Graphics();
    for (let tx = 0; tx < cols; tx++) {
        for (let ty = 0; ty < rows; ty++) {
            const { x, y } = tileToScreen(origin[0] + tx, origin[1] + ty);
            // Center carpet zone (1..cols-2, 1..rows-2)
            const onCarpet = tx >= 1 && tx <= cols - 2 && ty >= 1 && ty <= rows - 2;
            if (onCarpet) {
                const base = (tx + ty) % 2 === 0 ? 0x18182e : 0x1e1e36;
                diamond(fg, x, y, blend(base, color, 0.2), color, 0.25);
            } else {
                diamond(fg, x, y, (tx + ty) % 2 === 0 ? TILE_A : TILE_B, GRID_CLR, 0.2);
            }
        }
    }
    // Carpet border highlight
    fg.lineStyle(1, color, 0.35);
    const c1 = tileToScreen(origin[0] + 1, origin[1] + 1);
    const c2 = tileToScreen(origin[0] + cols - 1, origin[1] + 1);
    const c3 = tileToScreen(origin[0] + cols - 1, origin[1] + rows - 1);
    const c4 = tileToScreen(origin[0] + 1, origin[1] + rows - 1);
    fg.moveTo(c1.x, c1.y);
    fg.lineTo(c2.x, c2.y);
    fg.lineTo(c3.x, c3.y);
    fg.lineTo(c4.x, c4.y);
    fg.closePath();
    fg.lineStyle(0);

    container.addChild(fg);

    // ── Ambient glow ──
    const center = tileToScreen(origin[0] + cols / 2, origin[1] + rows / 2);
    const glow = new PIXI.Graphics();
    glow.beginFill(color, 0.04);
    glow.drawEllipse(center.x, center.y, 120, 60);
    glow.endFill();
    container.addChild(glow);

    // ── Room label ──
    const topCenter = tileToScreen(origin[0] + cols / 2, origin[1]);
    const lbl = new PIXI.Text(label, {
        fontSize: 12,
        fill: color,
        fontFamily: 'monospace',
        fontWeight: 'bold',
        align: 'center',
        stroke: 0x0a0a14,
        strokeThickness: 3,
    });
    lbl.anchor.set(0.5, 1);
    lbl.x = topCenter.x + TILE_W / 4;
    lbl.y = topCenter.y - TILE_H / 2 - WALL_H - 6;
    container.addChild(lbl);

    parent.addChild(container);
    return container;
}
