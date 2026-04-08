/**
 * Viz App — entry point. Builds the full multi-room scene, connects WebSocket.
 */

import { initVizScene, getApp, getWorld } from './viz-scene.js';
import { ROOMS, CORRIDORS } from './map-layout.js';
import { buildRoomBase } from './rooms/room-base.js';
import { buildCorridor } from './rooms/corridor.js';
import { decorateSheetsArchive } from './rooms/room-sheets-archive.js';
import { decoratePromptLab } from './rooms/room-prompt-lab.js';
import { decorateVault } from './rooms/room-vault.js';
import { decorateImageStudio } from './rooms/room-image-studio.js';
import { decorateSheetsDispatch } from './rooms/room-sheets-dispatch.js';
import { createVizWorkstations } from './viz-workstation.js';
import { createVizAgents } from './viz-agent.js';
import { Camera } from './camera.js';
import { VizEventMapper } from './viz-event-mapper.js';

const DECORATORS = [
    decorateSheetsArchive,
    decoratePromptLab,
    decorateVault,
    decorateImageStudio,
    decorateSheetsDispatch,
];

let mapper = null;

async function boot() {
    const { app, world } = initVizScene();

    // Build rooms
    const roomContainers = [];
    for (const room of ROOMS) {
        const rc = buildRoomBase(world, room, { doorSide: 'both' });
        DECORATORS[room.idx](rc, room.origin);
        roomContainers.push(rc);
    }

    // Build corridors
    const corridorData = [];
    for (const corr of CORRIDORS) {
        const fromColor = ROOMS[corr.from].color;
        const toColor = ROOMS[corr.to].color;
        corridorData.push(buildCorridor(world, corr, fromColor, toColor));
    }

    // Build workstations
    const workstations = createVizWorkstations(world);

    // Build agents
    const agents = createVizAgents(world, workstations);

    // Camera
    const camera = new Camera(app, world);
    camera.fitAll();

    // Event mapper
    mapper = new VizEventMapper({
        agents,
        workstations,
        camera,
        roomContainers,
        corridors: corridorData,
        world,
        app,
    });

    // Connect WebSocket
    connectWS();

    // HUD update
    updateHUD('connected');
}

// ─── WebSocket ───

let ws = null;
let retryDelay = 1000;

function connectWS() {
    const proto = location.protocol === 'https:' ? 'wss' : 'ws';
    ws = new WebSocket(`${proto}://${location.host}/ws`);

    ws.onopen = () => {
        retryDelay = 1000;
        updateHUD('connected');
    };

    ws.onclose = () => {
        updateHUD('disconnected');
        setTimeout(connectWS, retryDelay);
        retryDelay = Math.min(retryDelay * 1.5, 30000);
    };

    ws.onerror = () => ws.close();

    ws.onmessage = (e) => {
        const msg = JSON.parse(e.data);
        if (!mapper) return;

        switch (msg.type) {
            case 'snapshot': {
                const { state, audit } = msg.data;
                if (state) mapper.handleStateUpdate(state);
                // Replay last few audit events for visual sync
                if (audit && audit.length > 0) {
                    // Only replay the most recent events
                    const recent = audit.slice(-3);
                    for (const entry of recent) {
                        mapper.handleAuditEvent(entry);
                    }
                }
                break;
            }
            case 'state_update':
                mapper.handleStateUpdate(msg.data);
                break;
            case 'audit_event':
                mapper.handleAuditEvent(msg.data);
                updateHUDStage(msg.data);
                break;
            case 'ping':
                break;
        }
    };
}

// ─── HUD ───

function updateHUD(status) {
    const dot = document.getElementById('hud-dot');
    const label = document.getElementById('hud-label');
    if (status === 'connected') {
        dot.classList.add('connected');
        label.textContent = 'Connected';
    } else {
        dot.classList.remove('connected');
        label.textContent = 'Disconnected';
    }
}

function updateHUDStage(entry) {
    const el = document.getElementById('hud-stage');
    const prog = document.getElementById('hud-progress');
    if (entry.action === 'stage_started') {
        el.textContent = entry.stage.replace(/_/g, ' ');
        prog.textContent = 'Running...';
    } else if (entry.action === 'stage_completed') {
        prog.textContent = 'Complete';
    } else if (entry.action === 'pipeline_completed') {
        el.textContent = 'PIPELINE COMPLETE';
        prog.textContent = '';
    } else if (entry.row_id && entry.row_id !== '-') {
        prog.textContent = `Processing ${entry.row_id}`;
    }
}

// ─── Boot ───

boot().catch(console.error);
