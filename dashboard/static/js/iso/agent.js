/**
 * Agent — sprite character with walk, idle, working states + speech (PixiJS 7 API).
 */

import { tileToScreen, getApp } from './scene.js';
import { generateSpriteTextures, CHAR_W, CHAR_H } from './sprite-atlas.js';
import { tween, startTweenLoop } from './animation.js';

const AGENT_DEFS = [
    { id: 'sheets_reader',    homeTile: [1, 4], workstationId: 'sheets_reader' },
    { id: 'prompt_generator', homeTile: [3, 4], workstationId: 'prompt_generator' },
    { id: 'prompt_verifier',  homeTile: [5, 4], workstationId: 'prompt_verifier' },
    { id: 'image_generator',  homeTile: [7, 4], workstationId: 'image_generator' },
    { id: 'sheets_writer',    homeTile: [9, 4], workstationId: 'sheets_writer' },
];

const CENTER_TILE = [5, 3.5];

class Agent {
    constructor(app, container, def, workstations) {
        this.id = def.id;
        this.workstationId = def.workstationId;
        this.homeTile = def.homeTile;
        this.currentTile = [...def.homeTile];
        this.state = 'idle';
        this.workstations = workstations;

        this.textures = generateSpriteTextures(app, this.id);
        this.animFrame = 0;
        this.animTimer = 0;

        const startPos = tileToScreen(def.homeTile[0], def.homeTile[1]);
        this.sprite = new PIXI.Sprite(this.textures.idle[0]);
        this.sprite.anchor.set(0.5, 1);
        this.sprite.x = startPos.x;
        this.sprite.y = startPos.y + 6;
        this.sprite.scale.set(1.4);
        container.addChild(this.sprite);

        this.speechContainer = new PIXI.Container();
        this.speechContainer.visible = false;
        container.addChild(this.speechContainer);

        this._speechTimeout = null;

        app.ticker.add((dt) => this._animate(dt / 60));
    }

    _animate(dt) {
        const frameDuration = this.state === 'walking' ? 0.15 :
                              this.state === 'working' ? 0.3 : 0.5;
        this.animTimer += dt;
        if (this.animTimer >= frameDuration) {
            this.animTimer = 0;
            const frames = this.textures[this.state];
            this.animFrame = (this.animFrame + 1) % frames.length;
            this.sprite.texture = frames[this.animFrame];
        }

        if (this.speechContainer.visible) {
            this.speechContainer.x = this.sprite.x;
            this.speechContainer.y = this.sprite.y - CHAR_H * 1.4 - 12;
        }
    }

    async walkTo(tile) {
        this.state = 'walking';
        this.animFrame = 0;

        const from = tileToScreen(this.currentTile[0], this.currentTile[1]);
        const to = tileToScreen(tile[0], tile[1]);
        const dx = Math.abs(tile[0] - this.currentTile[0]);
        const dy = Math.abs(tile[1] - this.currentTile[1]);
        const dist = Math.sqrt(dx * dx + dy * dy);
        const duration = Math.max(0.4, dist * 0.3);

        await Promise.all([
            tween(this.sprite, 'x', from.x, to.x, duration),
            tween(this.sprite, 'y', from.y + 6, to.y + 6, duration),
        ]);

        this.currentTile = [...tile];
    }

    async walkToWorkstation() {
        const ws = this.workstations[this.workstationId];
        if (!ws) return;
        await this.walkTo([ws.tile[0], ws.tile[1] + 1]);
    }

    async walkToCenter() { await this.walkTo(CENTER_TILE); }
    async walkHome() { await this.walkTo(this.homeTile); }

    setWorking() {
        this.state = 'working';
        this.animFrame = 0;
        const ws = this.workstations[this.workstationId];
        if (ws) ws.indicator.alpha = 1;
    }

    setIdle() {
        this.state = 'idle';
        this.animFrame = 0;
        const ws = this.workstations[this.workstationId];
        if (ws) ws.indicator.alpha = 0.3;
    }

    showSpeech(text, duration = 4000) {
        if (this._speechTimeout) clearTimeout(this._speechTimeout);
        this.speechContainer.removeChildren();

        const padding = 6;
        const textObj = new PIXI.Text(text, {
            fontSize: 9,
            fill: 0x1a1a2e,
            fontFamily: 'monospace',
            wordWrap: true,
            wordWrapWidth: 120,
        });
        textObj.anchor.set(0.5, 0.5);

        const bw = Math.min(textObj.width + padding * 2, 140);
        const bh = textObj.height + padding * 2;

        const bg = new PIXI.Graphics();
        bg.beginFill(0xffffff);
        bg.drawRoundedRect(-bw / 2, -bh / 2, bw, bh, 4);
        bg.endFill();

        // Tail
        bg.beginFill(0xffffff);
        bg.moveTo(-4, bh / 2);
        bg.lineTo(0, bh / 2 + 6);
        bg.lineTo(4, bh / 2);
        bg.closePath();
        bg.endFill();

        this.speechContainer.addChild(bg);
        this.speechContainer.addChild(textObj);
        this.speechContainer.alpha = 0;
        this.speechContainer.visible = true;

        // Fade in
        let fadeIn = 0;
        const fadeInTick = (dt) => {
            fadeIn += dt / 60 * 5;
            this.speechContainer.alpha = Math.min(fadeIn, 1);
            if (fadeIn >= 1) getApp().ticker.remove(fadeInTick);
        };
        getApp().ticker.add(fadeInTick);

        this._speechTimeout = setTimeout(() => {
            let fadeOut = 1;
            const fadeOutTick = (dt) => {
                fadeOut -= dt / 60 * 2;
                this.speechContainer.alpha = Math.max(fadeOut, 0);
                if (fadeOut <= 0) {
                    getApp().ticker.remove(fadeOutTick);
                    this.speechContainer.visible = false;
                }
            };
            getApp().ticker.add(fadeOutTick);
        }, duration);
    }
}

export function createAgents(container, workstations) {
    const app = getApp();
    startTweenLoop(app);

    const agents = {};
    for (const def of AGENT_DEFS) {
        agents[def.id] = new Agent(app, container, def, workstations);
    }
    return agents;
}
