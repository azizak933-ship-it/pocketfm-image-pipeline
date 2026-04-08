/**
 * Viz Event Mapper — orchestrates multi-room agent choreography.
 * Maps pipeline events to agent walks, speech/thought bubbles, room effects.
 */

import { STAGE_TO_ROOM, STAGE_TO_AGENT, ROOMS, getPath, homeTile, deskTile } from './map-layout.js';
import { spawnSparkle, spawnConfetti, pulseRoom } from './particles.js';
import { tileToScreen } from './viz-scene.js';

const THOUGHT_MESSAGES = {
    READ: [
        'Connecting to Google Sheets...',
        'Scanning columns for data...',
        'Parsing cell values...',
        'Counting active rows...',
    ],
    PROMPT_GEN: [
        'Analyzing row content...',
        'Crafting image descriptions...',
        'Choosing best wording...',
        'Polishing prompt quality...',
    ],
    STORE: [
        'Computing SHA-256 hash...',
        'Verifying data integrity...',
        'Cross-checking prompt hashes...',
        'Writing to secure storage...',
    ],
    IMAGE_GEN: [
        'Connecting to image API...',
        'Sending prompt to model...',
        'Waiting for generation...',
        'Downloading rendered image...',
    ],
    WRITE_BACK: [
        'Opening spreadsheet...',
        'Finding target cells...',
        'Writing image URLs...',
        'Confirming write success...',
    ],
};

export class VizEventMapper {
    constructor(scene) {
        this.agents = scene.agents;
        this.workstations = scene.workstations;
        this.camera = scene.camera;
        this.roomContainers = scene.roomContainers;
        this.corridors = scene.corridors;
        this.world = scene.world;
        this.app = scene.app;

        this._currentStage = null;
        this._prevStage = null;
        this._thoughtInterval = null;
        this._lastRowStatuses = {};
    }

    async handleAuditEvent(entry) {
        const { stage, action, detail, row_id } = entry;
        const agentId = STAGE_TO_AGENT[stage];
        const agent = agentId ? this.agents[agentId] : null;
        const roomIdx = STAGE_TO_ROOM[stage];

        switch (action) {
            case 'stage_started': {
                this._prevStage = this._currentStage;
                this._currentStage = stage;

                // Focus camera on the active room
                if (roomIdx !== undefined) {
                    this.camera.focusOnRoom(roomIdx);
                }

                // Light up the corridor leading to this room
                if (roomIdx > 0) {
                    const corr = this.corridors[roomIdx - 1];
                    if (corr) corr.lightStrip.alpha = 0.8;
                }

                // If previous stage had an agent, make them deliver a data packet
                if (this._prevStage && roomIdx > 0) {
                    const prevAgentId = STAGE_TO_AGENT[this._prevStage];
                    const prevAgent = this.agents[prevAgentId];
                    const prevRoomIdx = STAGE_TO_ROOM[this._prevStage];

                    if (prevAgent && prevRoomIdx !== undefined) {
                        prevAgent.setIdle();
                        prevAgent.createPacket(ROOMS[prevRoomIdx].color);
                        prevAgent.showSpeech('Delivering data!');

                        // Walk through corridor to next room entrance
                        const path = getPath(prevRoomIdx, roomIdx);
                        await prevAgent.walkPath(path);

                        // Deliver the packet
                        const dest = deskTile(roomIdx);
                        const destScreen = tileToScreen(dest[0], dest[1]);
                        spawnSparkle(this.world, destScreen.x, destScreen.y, ROOMS[roomIdx].color);
                        prevAgent.destroyPacket();

                        // Walk back home
                        const returnPath = getPath(roomIdx, prevRoomIdx);
                        prevAgent.walkPath(returnPath).then(() => prevAgent.walkHome());
                    }
                }

                // Set all other agents to idle
                for (const [id, a] of Object.entries(this.agents)) {
                    if (id !== agentId && a.state === 'working') {
                        a.setIdle();
                    }
                }

                // Active agent walks to desk and starts working
                if (agent) {
                    await agent.walkToDesk();
                    agent.setWorking();
                    agent.showSpeech(this._startMsg(stage));

                    // Start thought process cycling
                    this._startThoughts(agent, stage);

                    // Activate workstation indicator
                    const ws = this.workstations[agentId];
                    if (ws) ws.indicator.alpha = 1;
                }
                break;
            }

            case 'stage_completed': {
                this._stopThoughts();
                if (agent) {
                    agent.showSpeech(this._completeMsg(stage));
                    const ws = this.workstations[agentId];
                    if (ws) ws.indicator.alpha = 0;

                    // Room glow pulse
                    if (roomIdx !== undefined && this.roomContainers[roomIdx]) {
                        pulseRoom(this.roomContainers[roomIdx], ROOMS[roomIdx].color);
                    }

                    setTimeout(() => agent.setIdle(), 2000);
                }

                // Dim corridor
                if (roomIdx > 0) {
                    const corr = this.corridors[roomIdx - 1];
                    if (corr) corr.lightStrip.alpha = 0;
                }
                break;
            }

            case 'stage_failed': {
                this._stopThoughts();
                if (agent) {
                    agent.showSpeech('FAILED!', 6000);
                    agent.showThought('Something went wrong...', 5000);
                    agent.setIdle();
                }
                // Red flash
                if (roomIdx !== undefined && this.roomContainers[roomIdx]) {
                    pulseRoom(this.roomContainers[roomIdx], 0xff0000, 1.2);
                }
                break;
            }

            case 'rows_read': {
                if (agent) {
                    const m = detail.match(/total=(\d+)/);
                    const total = m ? m[1] : '?';
                    agent.showSpeech(`Found ${total} rows!`);
                    agent.showThought(`Loaded ${total} rows from sheet`, 3000);
                }
                break;
            }

            case 'prompts_generated': {
                if (agent && row_id !== '-') {
                    const cm = detail.match(/count=(\d+)/);
                    const count = cm ? cm[1] : '?';
                    agent.showSpeech(`Row ${row_id}: ${count} prompts`);
                    agent.showThought(`Crafted ${count} descriptions`, 2500);
                    this._wsFlash(agentId);
                }
                break;
            }

            case 'prompts_verified': {
                if (agent && row_id !== '-') {
                    agent.showSpeech(`Row ${row_id} verified`);
                    agent.showThought('Hash check passed', 2000);
                    this._wsFlash(agentId);
                }
                break;
            }

            case 'integrity_violation': {
                if (agent) {
                    agent.showSpeech('INTEGRITY FAIL!', 8000);
                    agent.showThought('Hash mismatch detected!', 6000);
                }
                break;
            }

            case 'images_generated': {
                if (agent && row_id !== '-') {
                    const sm = detail.match(/success=(\d+)/);
                    const succ = sm ? sm[1] : '?';
                    agent.showSpeech(`Row ${row_id}: ${succ} images`);
                    agent.showThought(`Rendered ${succ} images successfully`, 2500);
                    this._wsFlash(agentId);
                }
                break;
            }

            case 'images_written': {
                if (agent && row_id !== '-') {
                    agent.showSpeech(`Row ${row_id} written!`);
                    agent.showThought('URLs saved to sheet', 2000);
                    this._wsFlash(agentId);
                }
                break;
            }

            case 'pipeline_completed': {
                this._stopThoughts();
                await this._celebrationSequence();
                break;
            }
        }
    }

    handleStateUpdate(state) {
        if (!state || !state.rows) return;
        for (const [rowId, row] of Object.entries(state.rows)) {
            this._lastRowStatuses[rowId] = row.status;
        }
    }

    // ─── Private helpers ───

    _startMsg(stage) {
        return {
            READ: 'Opening spreadsheet...',
            PROMPT_GEN: 'Generating prompts...',
            STORE: 'Verifying integrity...',
            IMAGE_GEN: 'Creating images...',
            WRITE_BACK: 'Writing results...',
        }[stage] || `Starting ${stage}...`;
    }

    _completeMsg(stage) {
        return {
            READ: 'Sheet loaded!',
            PROMPT_GEN: 'All prompts done!',
            STORE: 'All verified!',
            IMAGE_GEN: 'All images ready!',
            WRITE_BACK: 'All written back!',
        }[stage] || 'Done!';
    }

    _startThoughts(agent, stage) {
        this._stopThoughts();
        const messages = THOUGHT_MESSAGES[stage] || [];
        if (messages.length === 0) return;
        let idx = 0;
        const show = () => {
            agent.showThought(messages[idx % messages.length], 2500);
            idx++;
        };
        show();
        this._thoughtInterval = setInterval(show, 3000);
    }

    _stopThoughts() {
        if (this._thoughtInterval) {
            clearInterval(this._thoughtInterval);
            this._thoughtInterval = null;
        }
    }

    _wsFlash(agentId) {
        const ws = this.workstations[agentId];
        if (!ws) return;
        spawnSparkle(this.world, ws.screenPos.x, ws.screenPos.y - 20, ws.color, 6);
    }

    async _celebrationSequence() {
        // All corridors light up
        for (const c of this.corridors) {
            if (c) c.lightStrip.alpha = 0.8;
        }

        // Focus on center
        await this.camera.focusOnRoom(2);

        // All agents show celebration
        for (const agent of Object.values(this.agents)) {
            agent.showSpeech('Done!', 8000);
            agent.showThought('Pipeline complete!', 8000);
            agent.setIdle();
        }

        // Confetti from center room
        const center = tileToScreen(33, 4);
        spawnConfetti(this.world, center.x, center.y);

        // Dim corridors after a while
        setTimeout(() => {
            for (const c of this.corridors) {
                if (c) c.lightStrip.alpha = 0;
            }
        }, 8000);
    }
}
