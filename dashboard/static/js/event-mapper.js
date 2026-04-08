/**
 * Event Mapper — translates pipeline events into agent visual actions.
 *
 * Maps audit events (stage_started, prompts_generated, etc.) and
 * state updates (row status changes) to agent walk/work/speech actions.
 */

// Which agent handles which pipeline stage
const STAGE_TO_AGENT = {
    READ:       'sheets_reader',
    PROMPT_GEN: 'prompt_generator',
    STORE:      'prompt_verifier',
    IMAGE_GEN:  'image_generator',
    WRITE_BACK: 'sheets_writer',
};

export class EventMapper {
    constructor(scene) {
        this.agents = scene.agents;
        this.workstations = scene.workstations;
        this.app = scene.app;
        this._lastRowStatuses = {};
        this._currentStage = null;
    }

    async handleAuditEvent(entry) {
        const { stage, action, detail, row_id } = entry;
        const agentId = STAGE_TO_AGENT[stage];
        const agent = agentId ? this.agents[agentId] : null;

        switch (action) {
            case 'stage_started':
                this._currentStage = stage;
                if (agent) {
                    // Send all other agents idle first
                    for (const [id, a] of Object.entries(this.agents)) {
                        if (id !== agentId && a.state === 'working') {
                            a.setIdle();
                        }
                    }
                    await agent.walkToWorkstation();
                    agent.setWorking();
                    agent.showSpeech(this._stageStartMessage(stage));
                }
                break;

            case 'stage_completed':
                if (agent) {
                    agent.showSpeech(this._stageCompleteMessage(stage));
                    // Brief pause then idle
                    setTimeout(() => agent.setIdle(), 2000);
                }
                break;

            case 'stage_failed':
                if (agent) {
                    agent.showSpeech('FAILED!', 6000);
                    agent.setIdle();
                }
                this._flashRoom();
                break;

            case 'rows_read':
                if (agent) {
                    const match = detail.match(/total=(\d+)/);
                    const total = match ? match[1] : '?';
                    agent.showSpeech(`Found ${total} rows!`);
                }
                break;

            case 'prompts_generated':
                if (agent && row_id !== '-') {
                    const countMatch = detail.match(/count=(\d+)/);
                    const count = countMatch ? countMatch[1] : '?';
                    agent.showSpeech(`Row ${row_id}: ${count} prompts`);
                }
                break;

            case 'prompts_verified':
                if (agent && row_id !== '-') {
                    agent.showSpeech(`Row ${row_id} verified`);
                }
                break;

            case 'integrity_violation':
                if (agent) {
                    agent.showSpeech('INTEGRITY FAIL!', 8000);
                }
                this._flashRoom();
                break;

            case 'images_generated':
                if (agent && row_id !== '-') {
                    const succMatch = detail.match(/success=(\d+)/);
                    const succ = succMatch ? succMatch[1] : '?';
                    agent.showSpeech(`Row ${row_id}: ${succ} images`);
                }
                break;

            case 'images_written':
                if (agent && row_id !== '-') {
                    agent.showSpeech(`Row ${row_id} written!`);
                }
                break;

            case 'pipeline_completed':
                this._celebrationSequence();
                break;
        }
    }

    handleStateUpdate(state) {
        if (!state || !state.rows) return;

        // Check for row status changes
        for (const [rowId, row] of Object.entries(state.rows)) {
            const prev = this._lastRowStatuses[rowId];
            if (prev !== row.status) {
                this._lastRowStatuses[rowId] = row.status;
                // The audit events handle speech bubbles, so we just track here
            }
        }
    }

    _stageStartMessage(stage) {
        const messages = {
            READ: 'Reading sheet...',
            PROMPT_GEN: 'Generating prompts...',
            STORE: 'Verifying hashes...',
            IMAGE_GEN: 'Creating images...',
            WRITE_BACK: 'Writing to sheet...',
        };
        return messages[stage] || `Starting ${stage}...`;
    }

    _stageCompleteMessage(stage) {
        const messages = {
            READ: 'Sheet loaded!',
            PROMPT_GEN: 'All prompts done!',
            STORE: 'All verified!',
            IMAGE_GEN: 'All images ready!',
            WRITE_BACK: 'All written!',
        };
        return messages[stage] || 'Done!';
    }

    _flashRoom() {
        const flash = new PIXI.Graphics();
        flash.beginFill(0xff0000, 0.15);
        flash.drawRect(
            -this.app.screen.width,
            -this.app.screen.height,
            this.app.screen.width * 3,
            this.app.screen.height * 3,
        );
        flash.endFill();
        this.app.stage.addChild(flash);

        let alpha = 0.15;
        const tick = (dt) => {
            alpha -= dt / 60;
            flash.alpha = Math.max(alpha, 0);
            if (alpha <= 0) {
                this.app.ticker.remove(tick);
                flash.destroy();
            }
        };
        this.app.ticker.add(tick);
    }

    async _celebrationSequence() {
        // All agents walk to center
        const promises = Object.values(this.agents).map(a => a.walkToCenter());
        await Promise.all(promises);

        // All show "Done!" speech
        for (const agent of Object.values(this.agents)) {
            agent.showSpeech('Done!', 8000);
            agent.setIdle();
        }

        // Confetti particles
        this._spawnConfetti();
    }

    _spawnConfetti() {
        const colors = [0x4ade80, 0x60a5fa, 0xa78bfa, 0xfb923c, 0x34d399, 0xf87171, 0xfbbf24];
        const particles = [];
        const container = new PIXI.Container();
        this.app.stage.addChild(container);

        for (let i = 0; i < 60; i++) {
            const p = new PIXI.Graphics();
            const color = colors[Math.floor(Math.random() * colors.length)];
            p.beginFill(color);
            p.drawRect(0, 0, 4, 4);
            p.endFill();
            p.x = this.app.screen.width / 2 + (Math.random() - 0.5) * 300;
            p.y = -20 - Math.random() * 100;
            container.addChild(p);
            particles.push({
                gfx: p,
                vx: (Math.random() - 0.5) * 2,
                vy: Math.random() * 1.5 + 0.5,
                spin: (Math.random() - 0.5) * 0.1,
            });
        }

        let life = 5;
        const tick = (dt) => {
            const delta = dt / 60;
            life -= delta;
            for (const p of particles) {
                p.gfx.x += p.vx;
                p.gfx.y += p.vy;
                p.vy += 0.5 * delta; // gravity
                p.gfx.rotation += p.spin;
            }
            if (life <= 0) {
                this.app.ticker.remove(tick);
                container.destroy({ children: true });
            }
        };
        this.app.ticker.add(tick);
    }
}
