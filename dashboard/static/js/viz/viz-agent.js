/**
 * Viz Agent — character with name label, speech & thought bubbles,
 * multi-room corridor walking, data packet carrying (PixiJS 7).
 */

import { tileToScreen, getApp } from './viz-scene.js';
import { generateSpriteTextures, CHAR_W, CHAR_H } from '../iso/sprite-atlas.js';
import { tween, startTweenLoop } from '../iso/animation.js';
import { AGENTS, ROOMS, homeTile, deskTile } from './map-layout.js';

class VizAgent {
    constructor(app, container, agentId, workstations) {
        this.id = agentId;
        this.meta = AGENTS[agentId];
        this.roomIdx = this.meta.roomIdx;
        this.currentTile = homeTile(this.roomIdx);
        this.state = 'idle';
        this.workstations = workstations;

        // Sprites
        this.textures = generateSpriteTextures(app, agentId);
        this.animFrame = 0;
        this.animTimer = 0;

        const startPos = tileToScreen(this.currentTile[0], this.currentTile[1]);

        // Agent container (holds sprite + name + bubbles)
        this.container = new PIXI.Container();
        this.container.zIndex = 100;
        this.container.x = startPos.x;
        this.container.y = startPos.y;

        // Character sprite
        this.sprite = new PIXI.Sprite(this.textures.idle[0]);
        this.sprite.anchor.set(0.5, 1);
        this.sprite.y = 6;
        this.sprite.scale.set(1.4);
        this.container.addChild(this.sprite);

        // Name label (always visible)
        this.nameLabel = new PIXI.Text(this.meta.name, {
            fontSize: 10,
            fill: ROOMS[this.roomIdx].color,
            fontFamily: 'monospace',
            fontWeight: 'bold',
            align: 'center',
            stroke: 0x0a0a14,
            strokeThickness: 3,
        });
        this.nameLabel.anchor.set(0.5, 1);
        this.nameLabel.y = -CHAR_H * 1.4 - 4;
        this.container.addChild(this.nameLabel);

        // Speech bubble container
        this.speechContainer = new PIXI.Container();
        this.speechContainer.visible = false;
        this.speechContainer.y = -CHAR_H * 1.4 - 18;
        this.container.addChild(this.speechContainer);

        // Thought bubble container
        this.thoughtContainer = new PIXI.Container();
        this.thoughtContainer.visible = false;
        this.thoughtContainer.y = -CHAR_H * 1.4 - 20;
        this.thoughtContainer.x = 40;
        this.container.addChild(this.thoughtContainer);

        // Data packet sprite (carried between rooms)
        this.packet = null;

        this._speechTimeout = null;
        this._thoughtTimeout = null;

        container.addChild(this.container);

        app.ticker.add((dt) => this._animate(dt / 60));
    }

    _animate(dt) {
        const dur = this.state === 'walking' ? 0.15 :
                    this.state === 'working' ? 0.3 : 0.5;
        this.animTimer += dt;
        if (this.animTimer >= dur) {
            this.animTimer = 0;
            const frames = this.textures[this.state];
            this.animFrame = (this.animFrame + 1) % frames.length;
            this.sprite.texture = frames[this.animFrame];
        }
    }

    /** Walk to a single tile. */
    async walkTo(tile) {
        this.state = 'walking';
        this.animFrame = 0;

        const from = tileToScreen(this.currentTile[0], this.currentTile[1]);
        const to = tileToScreen(tile[0], tile[1]);
        const dx = Math.abs(tile[0] - this.currentTile[0]);
        const dy = Math.abs(tile[1] - this.currentTile[1]);
        const dist = Math.sqrt(dx * dx + dy * dy);
        const duration = Math.max(0.3, dist * 0.25);

        await Promise.all([
            tween(this.container, 'x', from.x, to.x, duration),
            tween(this.container, 'y', from.y, to.y, duration),
        ]);
        this.currentTile = [...tile];
    }

    /** Walk through an array of waypoints sequentially. */
    async walkPath(waypoints) {
        for (const wp of waypoints) {
            await this.walkTo(wp);
        }
    }

    /** Walk to home tile in own room. */
    async walkHome() {
        await this.walkTo(homeTile(this.roomIdx));
        this.setIdle();
    }

    /** Walk to own workstation. */
    async walkToDesk() {
        await this.walkTo(deskTile(this.roomIdx));
    }

    setWorking() {
        this.state = 'working';
        this.animFrame = 0;
    }

    setIdle() {
        this.state = 'idle';
        this.animFrame = 0;
    }

    /** Create and attach a data packet sprite. */
    createPacket(color) {
        if (this.packet) this.packet.destroy();
        const p = new PIXI.Graphics();
        // Glowing document icon
        p.beginFill(color, 0.8);
        p.drawRoundedRect(-5, -7, 10, 14, 1);
        p.endFill();
        p.beginFill(0xffffff, 0.3);
        p.drawRect(-3, -4, 6, 1);
        p.drawRect(-3, -1, 6, 1);
        p.drawRect(-3, 2, 4, 1);
        p.endFill();
        // Glow
        p.beginFill(color, 0.15);
        p.drawCircle(0, 0, 12);
        p.endFill();
        p.y = -CHAR_H * 1.2;
        p.x = 12;
        this.container.addChild(p);
        this.packet = p;
    }

    /** Remove the data packet with a brief flash. */
    destroyPacket() {
        if (!this.packet) return;
        const p = this.packet;
        this.packet = null;
        let life = 0.3;
        const tick = (dt) => {
            life -= dt / 60;
            p.alpha = Math.max(life / 0.3, 0);
            p.scale.set(1 + (0.3 - life) * 3);
            if (life <= 0) {
                getApp().ticker.remove(tick);
                p.destroy();
            }
        };
        getApp().ticker.add(tick);
    }

    // ─── Speech Bubble (status messages) ───

    showSpeech(text, duration = 4000) {
        if (this._speechTimeout) clearTimeout(this._speechTimeout);
        this.speechContainer.removeChildren();

        const pad = 6;
        const t = new PIXI.Text(text, {
            fontSize: 9, fill: 0x1a1a2e, fontFamily: 'monospace',
            wordWrap: true, wordWrapWidth: 120,
        });
        t.anchor.set(0.5, 0.5);

        const bw = Math.min(t.width + pad * 2, 150);
        const bh = t.height + pad * 2;
        const bg = new PIXI.Graphics();
        bg.beginFill(0xffffff);
        bg.drawRoundedRect(-bw / 2, -bh / 2, bw, bh, 4);
        bg.endFill();
        // Tail pointing down
        bg.beginFill(0xffffff);
        bg.moveTo(-4, bh / 2);
        bg.lineTo(0, bh / 2 + 6);
        bg.lineTo(4, bh / 2);
        bg.closePath();
        bg.endFill();

        this.speechContainer.addChild(bg);
        this.speechContainer.addChild(t);
        this.speechContainer.alpha = 0;
        this.speechContainer.visible = true;

        // Fade in
        let fi = 0;
        const fadeIn = (dt) => {
            fi += dt / 60 * 5;
            this.speechContainer.alpha = Math.min(fi, 1);
            if (fi >= 1) getApp().ticker.remove(fadeIn);
        };
        getApp().ticker.add(fadeIn);

        this._speechTimeout = setTimeout(() => {
            let fo = 1;
            const fadeOut = (dt) => {
                fo -= dt / 60 * 3;
                this.speechContainer.alpha = Math.max(fo, 0);
                if (fo <= 0) {
                    getApp().ticker.remove(fadeOut);
                    this.speechContainer.visible = false;
                }
            };
            getApp().ticker.add(fadeOut);
        }, duration);
    }

    // ─── Thought Bubble (internal process) ───

    showThought(text, duration = 3000) {
        if (this._thoughtTimeout) clearTimeout(this._thoughtTimeout);
        this.thoughtContainer.removeChildren();

        const pad = 5;
        const t = new PIXI.Text(text, {
            fontSize: 8, fill: 0x4a4a68, fontFamily: 'monospace', fontStyle: 'italic',
            wordWrap: true, wordWrapWidth: 110,
        });
        t.anchor.set(0.5, 0.5);

        const bw = Math.min(t.width + pad * 2, 140);
        const bh = t.height + pad * 2;
        const bg = new PIXI.Graphics();
        // Cloud shape
        bg.beginFill(0xe0e0f0, 0.9);
        bg.drawRoundedRect(-bw / 2, -bh / 2, bw, bh, 8);
        bg.endFill();
        // Thought dots (3 circles trailing down-left)
        bg.beginFill(0xe0e0f0, 0.8);
        bg.drawCircle(-bw / 2 + 4, bh / 2 + 4, 4);
        bg.endFill();
        bg.beginFill(0xe0e0f0, 0.6);
        bg.drawCircle(-bw / 2 - 2, bh / 2 + 10, 3);
        bg.endFill();
        bg.beginFill(0xe0e0f0, 0.4);
        bg.drawCircle(-bw / 2 - 6, bh / 2 + 14, 2);
        bg.endFill();

        this.thoughtContainer.addChild(bg);
        this.thoughtContainer.addChild(t);
        this.thoughtContainer.alpha = 0;
        this.thoughtContainer.visible = true;

        let fi = 0;
        const fadeIn = (dt) => {
            fi += dt / 60 * 4;
            this.thoughtContainer.alpha = Math.min(fi, 1);
            if (fi >= 1) getApp().ticker.remove(fadeIn);
        };
        getApp().ticker.add(fadeIn);

        this._thoughtTimeout = setTimeout(() => {
            let fo = 1;
            const fadeOut = (dt) => {
                fo -= dt / 60 * 3;
                this.thoughtContainer.alpha = Math.max(fo, 0);
                if (fo <= 0) {
                    getApp().ticker.remove(fadeOut);
                    this.thoughtContainer.visible = false;
                }
            };
            getApp().ticker.add(fadeOut);
        }, duration);
    }
}

/** Create all 5 agents. */
export function createVizAgents(container, workstations) {
    const app = getApp();
    startTweenLoop(app);

    const agents = {};
    for (const [id] of Object.entries(AGENTS)) {
        agents[id] = new VizAgent(app, container, id, workstations);
    }
    return agents;
}
