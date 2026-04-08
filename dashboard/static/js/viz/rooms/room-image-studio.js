/**
 * Image Studio — Room 4 decorations: easels, gallery frames, paint palette, spotlight.
 */

import { TILE_W, TILE_H, tileToScreen } from '../viz-scene.js';

export function decorateImageStudio(container, origin) {
    const g = new PIXI.Graphics();

    // Easels with canvases (2 along the back)
    const easelPositions = [[3, 1], [6, 1]];
    for (const [ex, ey] of easelPositions) {
        const { x, y } = tileToScreen(origin[0] + ex, origin[1] + ey);
        // Easel legs
        g.lineStyle(1.5, 0x8B6914);
        g.moveTo(x - 5, y);
        g.lineTo(x, y - 22);
        g.moveTo(x + 5, y);
        g.lineTo(x, y - 22);
        g.moveTo(x, y + 3);
        g.lineTo(x, y - 16);
        g.lineStyle(0);
        // Canvas
        g.beginFill(0xf5f0e0);
        g.drawRect(x - 8, y - 24, 16, 14);
        g.endFill();
        g.beginFill(0xe8e0c8);
        g.drawRect(x - 7, y - 23, 14, 12);
        g.endFill();
        // Colorful paint strokes
        g.beginFill(0xfb923c, 0.6);
        g.drawRect(x - 5, y - 20, 6, 3);
        g.endFill();
        g.beginFill(0x60a5fa, 0.5);
        g.drawRect(x - 2, y - 16, 8, 4);
        g.endFill();
        g.beginFill(0xa78bfa, 0.4);
        g.drawRect(x + 1, y - 20, 4, 5);
        g.endFill();
    }

    // Gallery frames on top wall
    const galleryColors = [0xf87171, 0xfbbf24, 0x4ade80, 0x60a5fa];
    for (let i = 0; i < 4; i++) {
        const { x, y } = tileToScreen(origin[0] + 1 + i * 2, origin[1]);
        const fx = x + TILE_W / 4;
        const fy = y - TILE_H / 2 - 50;
        // Frame
        g.beginFill(0x444458);
        g.drawRect(fx - 6, fy - 5, 12, 10);
        g.endFill();
        // Artwork (colored rectangle)
        g.beginFill(galleryColors[i], 0.6);
        g.drawRect(fx - 5, fy - 4, 10, 8);
        g.endFill();
    }

    // Paint palette on floor
    const pp = tileToScreen(origin[0] + 2, origin[1] + 5);
    g.beginFill(0x8B6914);
    g.drawEllipse(pp.x, pp.y - 2, 10, 5);
    g.endFill();
    // Paint dots
    const paintColors = [0xf87171, 0xfbbf24, 0x4ade80, 0x60a5fa, 0xa78bfa, 0xffffff];
    for (let i = 0; i < paintColors.length; i++) {
        const angle = (i / paintColors.length) * Math.PI * 2;
        g.beginFill(paintColors[i]);
        g.drawCircle(pp.x + Math.cos(angle) * 6, pp.y - 2 + Math.sin(angle) * 3, 2);
        g.endFill();
    }

    // Spotlight/studio lamp (top right area)
    const sl = tileToScreen(origin[0] + 8, origin[1] + 1);
    // Stand
    g.beginFill(0x333340);
    g.drawRect(sl.x - 1, sl.y - 20, 2, 18);
    g.endFill();
    // Lamp head
    g.beginFill(0x444458);
    g.moveTo(sl.x - 6, sl.y - 22);
    g.lineTo(sl.x + 6, sl.y - 22);
    g.lineTo(sl.x + 4, sl.y - 16);
    g.lineTo(sl.x - 4, sl.y - 16);
    g.closePath();
    g.endFill();
    // Light cone
    g.beginFill(0xfb923c, 0.04);
    g.moveTo(sl.x - 4, sl.y - 16);
    g.lineTo(sl.x + 4, sl.y - 16);
    g.lineTo(sl.x + 20, sl.y + 20);
    g.lineTo(sl.x - 20, sl.y + 20);
    g.closePath();
    g.endFill();

    // Pen tablet on side table
    const tb = tileToScreen(origin[0] + 8, origin[1] + 5);
    g.beginFill(0x2a2a3e);
    g.drawRect(tb.x - 7, tb.y - 6, 14, 8);
    g.endFill();
    g.beginFill(0x1a1a2e);
    g.drawRect(tb.x - 6, tb.y - 5, 12, 6);
    g.endFill();
    // Pen
    g.lineStyle(1, 0x888898);
    g.moveTo(tb.x + 4, tb.y - 4);
    g.lineTo(tb.x + 8, tb.y - 8);
    g.lineStyle(0);

    container.addChild(g);
}
