/**
 * Corridor — connecting hallway between rooms (PixiJS 7).
 * Short 2-tile wide corridors with LED strips and arrows.
 */

import { TILE_W, TILE_H, tileToScreen } from '../viz-scene.js';

const FLOOR_A = 0x121224;
const FLOOR_B = 0x16162c;
const GRID_CLR = 0x1e1e3a;

function diamond(g, x, y, color) {
    g.beginFill(color);
    g.moveTo(x, y - TILE_H / 2);
    g.lineTo(x + TILE_W / 2, y);
    g.lineTo(x, y + TILE_H / 2);
    g.lineTo(x - TILE_W / 2, y);
    g.closePath();
    g.endFill();
    g.lineStyle(0.5, GRID_CLR, 0.3);
    g.moveTo(x, y - TILE_H / 2);
    g.lineTo(x + TILE_W / 2, y);
    g.lineTo(x, y + TILE_H / 2);
    g.lineTo(x - TILE_W / 2, y);
    g.closePath();
    g.lineStyle(0);
}

export function buildCorridor(parent, corridor, accentFrom, accentTo) {
    const container = new PIXI.Container();
    container.zIndex = 0;
    const { x1, y1, x2, y2 } = corridor.tiles;

    // Floor tiles
    const fg = new PIXI.Graphics();
    for (let tx = x1; tx <= x2; tx++) {
        for (let ty = y1; ty <= y2; ty++) {
            const { x, y } = tileToScreen(tx, ty);
            diamond(fg, x, y, (tx + ty) % 2 === 0 ? FLOOR_A : FLOOR_B);
        }
    }
    container.addChild(fg);

    // Direction arrow
    const midTx = (x1 + x2) / 2;
    const midTy = (y1 + y2) / 2;
    const mid = tileToScreen(midTx, midTy);
    const arrow = new PIXI.Graphics();
    // Gradient colored arrow
    arrow.beginFill(accentFrom, 0.3);
    arrow.moveTo(mid.x - 10, mid.y - 5);
    arrow.lineTo(mid.x + 6, mid.y);
    arrow.lineTo(mid.x - 10, mid.y + 5);
    arrow.closePath();
    arrow.endFill();
    arrow.beginFill(accentTo, 0.2);
    arrow.moveTo(mid.x - 2, mid.y - 3);
    arrow.lineTo(mid.x + 6, mid.y);
    arrow.lineTo(mid.x - 2, mid.y + 3);
    arrow.closePath();
    arrow.endFill();
    container.addChild(arrow);

    // Light strip (LED dots along edges, hidden by default)
    const lightStrip = new PIXI.Graphics();
    for (let tx = x1; tx <= x2; tx++) {
        for (let ty = y1; ty <= y2; ty++) {
            const { x, y } = tileToScreen(tx, ty);
            lightStrip.beginFill(accentFrom, 0.6);
            lightStrip.drawCircle(x - TILE_W / 4, y - TILE_H / 4, 2);
            lightStrip.endFill();
            lightStrip.beginFill(accentTo, 0.6);
            lightStrip.drawCircle(x + TILE_W / 4, y + TILE_H / 4, 2);
            lightStrip.endFill();
        }
    }
    lightStrip.alpha = 0;
    container.addChild(lightStrip);

    parent.addChild(container);
    return { container, lightStrip };
}
