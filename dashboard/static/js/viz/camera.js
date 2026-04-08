/**
 * Camera — pan/zoom/auto-follow for the viz world container (PixiJS 7).
 */

import { tileToScreen } from './viz-scene.js';
import { ROOMS } from './map-layout.js';
import { tween } from '../iso/animation.js';

export class Camera {
    constructor(app, world) {
        this.app = app;
        this.world = world;
        this.dragging = false;
        this.dragStart = { x: 0, y: 0 };
        this.worldStart = { x: 0, y: 0 };
        this._autoFollowing = false;

        const canvas = app.view;

        canvas.addEventListener('pointerdown', (e) => {
            this.dragging = true;
            this._autoFollowing = false;
            this.dragStart = { x: e.clientX, y: e.clientY };
            this.worldStart = { x: world.x, y: world.y };
        });

        canvas.addEventListener('pointermove', (e) => {
            if (!this.dragging) return;
            world.x = this.worldStart.x + (e.clientX - this.dragStart.x);
            world.y = this.worldStart.y + (e.clientY - this.dragStart.y);
        });

        canvas.addEventListener('pointerup', () => { this.dragging = false; });
        canvas.addEventListener('pointerleave', () => { this.dragging = false; });

        canvas.addEventListener('wheel', (e) => {
            e.preventDefault();
            const factor = e.deltaY > 0 ? 0.92 : 1.08;
            const newScale = Math.max(0.25, Math.min(2.0, world.scale.x * factor));
            world.scale.set(newScale);
        }, { passive: false });
    }

    /** Smoothly pan to center a room on screen. */
    async focusOnRoom(roomIdx, duration = 0.8) {
        if (this.dragging) return;
        const room = ROOMS[roomIdx];
        const center = tileToScreen(
            room.origin[0] + room.cols / 2,
            room.origin[1] + room.rows / 2
        );
        const targetX = this.app.screen.width / 2 - center.x * this.world.scale.x;
        const targetY = this.app.screen.height / 2 - center.y * this.world.scale.y;

        await Promise.all([
            tween(this.world, 'x', this.world.x, targetX, duration),
            tween(this.world, 'y', this.world.y, targetY, duration),
        ]);
    }

    /** Zoom to fit all rooms. */
    fitAll() {
        const first = tileToScreen(0, 0);
        const lastRoom = ROOMS[ROOMS.length - 1];
        const last = tileToScreen(
            lastRoom.origin[0] + lastRoom.cols,
            lastRoom.origin[1] + lastRoom.rows
        );
        const mapW = last.x - first.x + 200;
        const mapH = last.y - first.y + 200;
        const scaleX = this.app.screen.width / mapW;
        const scaleY = this.app.screen.height / mapH;
        const scale = Math.min(scaleX, scaleY, 1.0);
        this.world.scale.set(scale);
        const cx = (first.x + last.x) / 2;
        const cy = (first.y + last.y) / 2;
        this.world.x = this.app.screen.width / 2 - cx * scale;
        this.world.y = this.app.screen.height / 2 - cy * scale;
    }
}
