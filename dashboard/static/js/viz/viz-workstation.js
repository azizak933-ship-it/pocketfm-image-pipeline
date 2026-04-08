/**
 * Viz Workstations — one themed desk per room (PixiJS 7).
 */

import { TILE_W, TILE_H, tileToScreen } from './viz-scene.js';
import { ROOMS, deskTile } from './map-layout.js';

function darken(c, f) {
    return ((((c >> 16) & 0xff) * f) << 16) |
           ((((c >> 8) & 0xff) * f) << 8) |
           (((c & 0xff) * f));
}

function buildDesk(container, roomDef) {
    const tile = deskTile(roomDef.idx);
    const { x, y } = tileToScreen(tile[0], tile[1]);
    const g = new PIXI.Graphics();
    const color = roomDef.color;
    const dW = TILE_W * 0.85;
    const dH = TILE_H * 0.85;
    const dkH = 14;

    // Chair
    const seatW = TILE_W * 0.45;
    const seatH = TILE_H * 0.45;
    const cy = y + TILE_H * 0.65;
    g.beginFill(0x333340);
    g.drawRect(x - 2, cy + seatH / 2, 2, 5);
    g.drawRect(x + 1, cy + seatH / 2, 2, 5);
    g.endFill();
    g.beginFill(darken(color, 0.4));
    g.moveTo(x, cy - seatH / 2);
    g.lineTo(x + seatW / 2, cy);
    g.lineTo(x, cy + seatH / 2);
    g.lineTo(x - seatW / 2, cy);
    g.closePath();
    g.endFill();
    g.beginFill(darken(color, 0.35));
    g.drawRect(x - seatW / 2, cy - seatH / 2 - 12, seatW * 0.28, 12);
    g.endFill();

    // Desk top
    g.beginFill(0x3a3a50);
    g.moveTo(x, y - dH / 2 - dkH);
    g.lineTo(x + dW / 2, y - dkH);
    g.lineTo(x, y + dH / 2 - dkH);
    g.lineTo(x - dW / 2, y - dkH);
    g.closePath();
    g.endFill();
    // Right face
    g.beginFill(0x2a2a3a);
    g.moveTo(x, y + dH / 2 - dkH);
    g.lineTo(x + dW / 2, y - dkH);
    g.lineTo(x + dW / 2, y);
    g.lineTo(x, y + dH / 2);
    g.closePath();
    g.endFill();
    // Left face
    g.beginFill(0x222233);
    g.moveTo(x, y + dH / 2 - dkH);
    g.lineTo(x - dW / 2, y - dkH);
    g.lineTo(x - dW / 2, y);
    g.lineTo(x, y + dH / 2);
    g.closePath();
    g.endFill();

    // Monitor
    const mW = 16, mH = 12;
    const mY = y - dkH - mH - 4;
    g.beginFill(0x333340);
    g.drawRect(x - 1, y - dkH - 4, 2, 4);
    g.drawRect(x - 3, y - dkH - 2, 6, 2);
    g.endFill();
    g.beginFill(0x1a1a28);
    g.drawRoundedRect(x - mW / 2 - 1, mY - 1, mW + 2, mH + 2, 1);
    g.endFill();
    g.beginFill(0x0a0a18);
    g.drawRect(x - mW / 2, mY, mW, mH);
    g.endFill();
    g.beginFill(color, 0.15);
    g.drawRect(x - mW / 2, mY, mW, mH);
    g.endFill();
    g.beginFill(color, 0.3);
    g.drawRect(x - mW / 2 + 2, mY + 2, 8, 1);
    g.drawRect(x - mW / 2 + 2, mY + 4, 10, 1);
    g.drawRect(x - mW / 2 + 2, mY + 6, 6, 1);
    g.endFill();

    // Keyboard
    g.beginFill(0x2a2a38);
    g.moveTo(x, y - dkH - 2);
    g.lineTo(x + 6, y - dkH + 1);
    g.lineTo(x, y - dkH + 4);
    g.lineTo(x - 6, y - dkH + 1);
    g.closePath();
    g.endFill();

    container.addChild(g);

    // Active indicator (monitor glow ring)
    const indicator = new PIXI.Graphics();
    indicator.lineStyle(2, color, 0.6);
    indicator.drawRoundedRect(x - mW / 2 - 3, mY - 3, mW + 6, mH + 6, 2);
    indicator.lineStyle(0);
    indicator.alpha = 0;
    container.addChild(indicator);

    return { id: roomDef.agentId, tile, screenPos: { x, y }, color, indicator };
}

export function createVizWorkstations(container) {
    const ws = {};
    for (const room of ROOMS) {
        ws[room.agentId] = buildDesk(container, room);
    }
    return ws;
}
