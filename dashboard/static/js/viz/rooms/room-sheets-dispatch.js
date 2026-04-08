/**
 * Sheets Dispatch — Room 5 decorations: outbox, upload arrow, printer, conveyor.
 */

import { TILE_W, TILE_H, tileToScreen } from '../viz-scene.js';

export function decorateSheetsDispatch(container, origin) {
    const g = new PIXI.Graphics();

    // Large spreadsheet screen on top wall
    const scr = tileToScreen(origin[0] + 4, origin[1]);
    const sx = scr.x + TILE_W / 4;
    const sy = scr.y - TILE_H / 2 - 55;
    g.beginFill(0x1a1a2e);
    g.drawRect(sx - 14, sy - 10, 28, 20);
    g.endFill();
    g.beginFill(0x0a1a20);
    g.drawRect(sx - 13, sy - 9, 26, 18);
    g.endFill();
    // Spreadsheet grid
    g.beginFill(0x34d399, 0.15);
    g.drawRect(sx - 13, sy - 9, 26, 18);
    g.endFill();
    for (let r = 0; r < 4; r++) {
        g.beginFill(0x34d399, 0.3);
        g.drawRect(sx - 11, sy - 7 + r * 4, 22, 1);
        g.endFill();
    }
    for (let c = 0; c < 3; c++) {
        g.beginFill(0x34d399, 0.3);
        g.drawRect(sx - 4 + c * 8, sy - 9, 1, 18);
        g.endFill();
    }
    // Green checkmarks in cells
    g.lineStyle(1, 0x4ade80, 0.6);
    g.moveTo(sx - 9, sy - 4);
    g.lineTo(sx - 7, sy - 2);
    g.lineTo(sx - 4, sy - 6);
    g.moveTo(sx - 1, sy - 4);
    g.lineTo(sx + 1, sy - 2);
    g.lineTo(sx + 4, sy - 6);
    g.lineStyle(0);

    // Upload arrow icon on left wall
    const ua = tileToScreen(origin[0], origin[1] + 3);
    const uax = ua.x - TILE_W / 2 + 8;
    const uay = ua.y - 50;
    // Circle background
    g.beginFill(0x34d399, 0.3);
    g.drawCircle(uax, uay, 8);
    g.endFill();
    // Arrow pointing up
    g.beginFill(0x34d399, 0.7);
    g.moveTo(uax, uay - 5);
    g.lineTo(uax + 4, uay - 1);
    g.lineTo(uax + 1, uay - 1);
    g.lineTo(uax + 1, uay + 4);
    g.lineTo(uax - 1, uay + 4);
    g.lineTo(uax - 1, uay - 1);
    g.lineTo(uax - 4, uay - 1);
    g.closePath();
    g.endFill();

    // Printer/plotter near back wall
    const pr = tileToScreen(origin[0] + 8, origin[1] + 1);
    g.beginFill(0xcccccc);
    g.drawRect(pr.x - 8, pr.y - 8, 16, 10);
    g.endFill();
    g.beginFill(0xbbbbbb);
    g.drawRect(pr.x - 8, pr.y - 8, 16, 2);
    g.endFill();
    g.beginFill(0xaaaaaa);
    g.drawRect(pr.x - 6, pr.y - 6, 12, 3);
    g.endFill();
    // Paper coming out
    g.beginFill(0xf0f0e8);
    g.drawRect(pr.x - 4, pr.y - 2, 8, 6);
    g.endFill();
    g.beginFill(0x34d399, 0.3);
    g.drawRect(pr.x - 2, pr.y, 4, 1);
    g.drawRect(pr.x - 3, pr.y + 2, 6, 1);
    g.endFill();

    // Outbox trays (stacked)
    const ob = tileToScreen(origin[0] + 2, origin[1] + 5);
    for (let t = 0; t < 3; t++) {
        g.beginFill(0x444458);
        g.drawRect(ob.x - 7, ob.y - 4 - t * 6, 14, 5);
        g.endFill();
        g.beginFill(0x555570);
        g.drawRect(ob.x - 7, ob.y - 4 - t * 6, 14, 1);
        g.endFill();
        // Papers in tray
        if (t < 2) {
            g.beginFill(0xd8d8c8, 0.7);
            g.drawRect(ob.x - 5, ob.y - 3 - t * 6, 10, 3);
            g.endFill();
        }
    }

    // Conveyor belt decoration on floor
    const cb = tileToScreen(origin[0] + 5, origin[1] + 7);
    g.beginFill(0x333340);
    for (let s = 0; s < 5; s++) {
        g.drawRect(cb.x - 15 + s * 7, cb.y - 2, 5, 3);
    }
    g.endFill();
    g.beginFill(0x444458);
    g.drawRect(cb.x - 16, cb.y - 3, 32, 1);
    g.drawRect(cb.x - 16, cb.y + 1, 32, 1);
    g.endFill();

    container.addChild(g);
}
