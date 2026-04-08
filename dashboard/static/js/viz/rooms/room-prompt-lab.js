/**
 * Prompt Lab — Room 2: wall screens, whiteboard, AI brain, coffee (PixiJS 7).
 */

import { TILE_W, TILE_H, tileToScreen } from '../viz-scene.js';

export function decoratePromptLab(container, origin) {
    const g = new PIXI.Graphics();

    // Wall screens (2 on top wall)
    for (let i = 0; i < 2; i++) {
        const { x, y } = tileToScreen(origin[0] + 2 + i * 3, origin[1]);
        const sx = x + TILE_W / 4;
        const sy = y - TILE_H / 2 - 48;
        g.beginFill(0x151528);
        g.drawRect(sx - 12, sy - 10, 24, 20);
        g.endFill();
        g.beginFill(0x0a1528);
        g.drawRect(sx - 11, sy - 9, 22, 18);
        g.endFill();
        g.beginFill(0x60a5fa, 0.25);
        g.drawRect(sx - 11, sy - 9, 22, 18);
        g.endFill();
        g.beginFill(0x60a5fa, 0.5);
        g.drawRect(sx - 8, sy - 5, 12, 1);
        g.drawRect(sx - 8, sy - 2, 16, 1);
        g.drawRect(sx - 8, sy + 1, 10, 1);
        g.drawRect(sx - 8, sy + 4, 14, 1);
        g.endFill();
    }

    // Whiteboard on left wall
    const wb = tileToScreen(origin[0], origin[1] + 2);
    const wbx = wb.x - TILE_W / 2 + 5;
    const wby = wb.y - 48;
    g.beginFill(0xeeeeee);
    g.drawRect(wbx - 1, wby - 1, 20, 24);
    g.endFill();
    g.beginFill(0xf8f8f8);
    g.drawRect(wbx, wby, 18, 22);
    g.endFill();
    g.lineStyle(1.5, 0x60a5fa, 0.5);
    g.moveTo(wbx + 3, wby + 5);
    g.lineTo(wbx + 14, wby + 5);
    g.moveTo(wbx + 3, wby + 10);
    g.lineTo(wbx + 12, wby + 10);
    g.moveTo(wbx + 3, wby + 15);
    g.lineTo(wbx + 15, wby + 15);
    g.lineStyle(0);
    // Markers
    g.beginFill(0x3b82f6);
    g.drawRect(wbx + 3, wby + 19, 4, 2);
    g.endFill();
    g.beginFill(0xf87171);
    g.drawRect(wbx + 9, wby + 19, 4, 2);
    g.endFill();

    // AI brain icon on left wall lower
    const ai = tileToScreen(origin[0], origin[1] + 4);
    const aix = ai.x - TILE_W / 2 + 8;
    const aiy = ai.y - 44;
    g.beginFill(0x60a5fa, 0.25);
    g.drawCircle(aix + 6, aiy + 6, 10);
    g.endFill();
    g.beginFill(0x60a5fa, 0.5);
    g.drawCircle(aix + 6, aiy + 6, 6);
    g.endFill();
    g.beginFill(0xaaccff);
    g.drawCircle(aix + 4, aiy + 4, 2);
    g.drawCircle(aix + 9, aiy + 4, 2);
    g.drawCircle(aix + 6, aiy + 9, 2);
    g.endFill();
    g.lineStyle(0.8, 0xaaccff, 0.4);
    g.moveTo(aix + 4, aiy + 4);
    g.lineTo(aix + 9, aiy + 4);
    g.moveTo(aix + 6, aiy + 9);
    g.lineTo(aix + 4, aiy + 4);
    g.lineStyle(0);

    container.addChild(g);
}
