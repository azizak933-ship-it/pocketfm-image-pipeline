/**
 * Scene — PixiJS 7 application setup + isometric projection helpers.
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
let worldContainer = null;

export async function initScene() {
    const canvas = document.getElementById('iso-canvas');
    const parent = canvas.parentElement;

    app = new PIXI.Application({
        view: canvas,
        width: parent.clientWidth,
        height: parent.clientHeight,
        backgroundColor: 0x12121f,
        antialias: false,
        resolution: 1,
        autoDensity: true,
    });

    worldContainer = new PIXI.Container();
    worldContainer.x = app.screen.width / 2;
    worldContainer.y = 120;
    app.stage.addChild(worldContainer);

    window.addEventListener('resize', () => {
        app.renderer.resize(parent.clientWidth, parent.clientHeight);
        worldContainer.x = app.screen.width / 2;
    });

    const { buildRoom } = await import('./room.js');
    const { createWorkstations } = await import('./workstation.js');
    const { createAgents } = await import('./agent.js');

    buildRoom(worldContainer);
    const workstations = createWorkstations(worldContainer);
    const agents = createAgents(worldContainer, workstations);

    return { app, worldContainer, workstations, agents };
}

export function getApp() { return app; }
export function getWorld() { return worldContainer; }
