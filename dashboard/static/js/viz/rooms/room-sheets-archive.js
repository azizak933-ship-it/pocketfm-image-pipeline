/**
 * Sheets Archive — Room 1: filing cabinets, paper stacks, Sheets icon (PixiJS 7).
 */

import { TILE_W, TILE_H, tileToScreen } from '../viz-scene.js';

export function decorateSheetsArchive(container, origin) {
    const g = new PIXI.Graphics();

    // Filing cabinets along left wall (2)
    for (let i = 0; i < 2; i++) {
        const { x, y } = tileToScreen(origin[0], origin[1] + 1 + i * 2);
        const cx = x - TILE_W / 2 + 5;
        const cy = y - 38;
        g.beginFill(0x3a6a4a);
        g.drawRect(cx, cy, 18, 34);
        g.endFill();
        g.beginFill(0x2a5a3a);
        g.drawRect(cx, cy, 5, 34);
        g.endFill();
        for (let d = 0; d < 3; d++) {
            g.beginFill(0x1a4a2a);
            g.drawRect(cx + 2, cy + 3 + d * 10, 14, 1);
            g.endFill();
            g.beginFill(0x7aba8a);
            g.drawRect(cx + 6, cy + 5 + d * 10, 6, 2);
            g.endFill();
        }
    }

    // Google Sheets icon on top wall
    const wi = tileToScreen(origin[0] + 3, origin[1]);
    const wx = wi.x + TILE_W / 4;
    const wy = wi.y - TILE_H / 2 - 48;
    g.beginFill(0x4ade80);
    g.drawRect(wx - 10, wy - 12, 20, 24);
    g.endFill();
    g.beginFill(0x22c55e);
    for (let r = 0; r < 5; r++) {
        g.drawRect(wx - 7, wy - 8 + r * 4, 14, 1);
    }
    g.drawRect(wx, wy - 10, 1, 20);
    g.endFill();

    // Paper stack on floor
    const ps = tileToScreen(origin[0] + 6, origin[1] + 4);
    for (let s = 0; s < 4; s++) {
        g.beginFill(0xe0ddd0);
        g.drawRect(ps.x - 6 + s * 2, ps.y - 2 - s * 2, 10, 3);
        g.endFill();
    }

    container.addChild(g);
}
