/**
 * The Vault — Room 3: server rack, vault door, shield icon, security camera (PixiJS 7).
 */

import { TILE_W, TILE_H, tileToScreen } from '../viz-scene.js';

export function decorateVault(container, origin) {
    const g = new PIXI.Graphics();

    // Server rack on left wall
    const { x: rx, y: ry } = tileToScreen(origin[0], origin[1] + 2);
    const sx = rx - TILE_W / 2 + 4;
    const sy = ry - 44;
    g.beginFill(0x2a2a3e);
    g.drawRect(sx, sy, 18, 40);
    g.endFill();
    for (let u = 0; u < 4; u++) {
        g.beginFill(0x1a1a2e);
        g.drawRect(sx + 1, sy + 2 + u * 9, 16, 7);
        g.endFill();
        g.beginFill(0xa78bfa);
        g.drawRect(sx + 3, sy + 4 + u * 9, 2, 2);
        g.endFill();
        g.beginFill(0x4ade80);
        g.drawRect(sx + 6, sy + 4 + u * 9, 2, 2);
        g.endFill();
        g.beginFill(0x3a3a50, 0.4);
        g.drawRect(sx + 10, sy + 4 + u * 9, 5, 1);
        g.drawRect(sx + 10, sy + 6 + u * 9, 5, 1);
        g.endFill();
    }

    // Vault door on top wall
    const vd = tileToScreen(origin[0] + 4, origin[1]);
    const vx = vd.x + TILE_W / 4;
    const vy = vd.y - TILE_H / 2 - 48;
    g.beginFill(0x555570);
    g.drawRoundedRect(vx - 14, vy - 14, 28, 28, 3);
    g.endFill();
    g.beginFill(0x444460);
    g.drawRoundedRect(vx - 12, vy - 12, 24, 24, 2);
    g.endFill();
    g.lineStyle(2.5, 0xa78bfa, 0.6);
    g.drawCircle(vx, vy, 8);
    g.lineStyle(0);
    g.beginFill(0x999aaa);
    g.drawRect(vx - 1, vy - 6, 2, 12);
    g.drawRect(vx - 5, vy - 1, 10, 2);
    g.endFill();

    // Shield icon on left wall
    const si = tileToScreen(origin[0], origin[1] + 4);
    const six = si.x - TILE_W / 2 + 10;
    const siy = si.y - 44;
    g.beginFill(0xa78bfa, 0.4);
    g.moveTo(six, siy - 8);
    g.lineTo(six + 8, siy - 4);
    g.lineTo(six + 8, siy + 4);
    g.lineTo(six, siy + 9);
    g.lineTo(six - 8, siy + 4);
    g.lineTo(six - 8, siy - 4);
    g.closePath();
    g.endFill();
    g.lineStyle(2, 0xffffff, 0.6);
    g.moveTo(six - 3, siy);
    g.lineTo(six, siy + 4);
    g.lineTo(six + 4, siy - 3);
    g.lineStyle(0);

    // Security camera (top right)
    const cam = tileToScreen(origin[0] + 6, origin[1]);
    const cx = cam.x + TILE_W / 4;
    const cy = cam.y - TILE_H / 2 - 60;
    g.beginFill(0x333340);
    g.drawRect(cx - 1, cy, 2, 8);
    g.endFill();
    g.beginFill(0x444458);
    g.drawRect(cx - 5, cy + 5, 10, 6);
    g.endFill();
    g.beginFill(0xf87171, 0.7);
    g.drawCircle(cx + 4, cy + 8, 2);
    g.endFill();

    container.addChild(g);
}
