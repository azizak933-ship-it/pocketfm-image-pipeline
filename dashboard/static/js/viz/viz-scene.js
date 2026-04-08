/**
 * Viz Scene — full-screen PixiJS 7 application for multi-room visualization.
 */

export const TILE_W = 54;
export const TILE_H = 27;

export function tileToScreen(tx, ty) {
    return {
        x: (tx - ty) * (TILE_W / 2),
        y: (tx + ty) * (TILE_H / 2),
    };
}

let app = null;
let world = null;

export function initVizScene() {
    const canvas = document.getElementById('viz-canvas');

    app = new PIXI.Application({
        view: canvas,
        width: window.innerWidth,
        height: window.innerHeight,
        backgroundColor: 0x0a0a14,
        antialias: false,
        resolution: 1,
        autoDensity: true,
    });

    world = new PIXI.Container();
    world.sortableChildren = true;
    // Start centered on first room area
    world.x = window.innerWidth * 0.35;
    world.y = 160;
    app.stage.addChild(world);

    window.addEventListener('resize', () => {
        app.renderer.resize(window.innerWidth, window.innerHeight);
    });

    return { app, world };
}

export function getApp() { return app; }
export function getWorld() { return world; }
