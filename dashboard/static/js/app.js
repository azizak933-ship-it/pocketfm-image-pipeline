/**
 * App — WebSocket connection, event dispatch, reconnection logic.
 */

import { initStatusPanel, updateStatusPanel } from './panels/status-panel.js';
import { initRowsTable, updateRowsTable } from './panels/rows-table.js';
import { initAuditFeed, addAuditEntry } from './panels/audit-feed.js';
import { initErrorsPanel, updateErrorsPanel } from './panels/errors-panel.js';
import { initConfigPanel } from './panels/config-panel.js';
import { initScene } from './iso/scene.js';
import { EventMapper } from './event-mapper.js';

let ws = null;
let reconnectDelay = 1000;
let mapper = null;

function setConnectionStatus(connected) {
    const el = document.getElementById('connection-status');
    el.textContent = connected ? 'Connected' : 'Disconnected';
    el.className = connected ? 'connected' : 'disconnected';
}

function handleSnapshot(data) {
    const { state, config, audit } = data;
    initStatusPanel(state);
    initRowsTable(state);
    initConfigPanel(config);
    initErrorsPanel(state);
    if (audit) {
        audit.forEach(entry => addAuditEntry(entry, false));
    }
    if (mapper) {
        mapper.handleStateUpdate(state);
    }
}

function handleStateUpdate(data) {
    updateStatusPanel(data);
    updateRowsTable(data);
    updateErrorsPanel(data);
    if (mapper) {
        mapper.handleStateUpdate(data);
    }
}

function handleAuditEvent(data) {
    addAuditEntry(data, true);
    if (mapper) {
        mapper.handleAuditEvent(data);
    }
}

function connect() {
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
    ws = new WebSocket(`${protocol}//${location.host}/ws`);

    ws.onopen = () => {
        setConnectionStatus(true);
        reconnectDelay = 1000;
    };

    ws.onclose = () => {
        setConnectionStatus(false);
        setTimeout(connect, reconnectDelay);
        reconnectDelay = Math.min(reconnectDelay * 2, 30000);
    };

    ws.onerror = () => {
        ws.close();
    };

    ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        switch (msg.type) {
            case 'snapshot':
                handleSnapshot(msg.data);
                break;
            case 'state_update':
                handleStateUpdate(msg.data);
                break;
            case 'audit_event':
                handleAuditEvent(msg.data);
                break;
            case 'ping':
                // Heartbeat — no action needed
                break;
        }
    };
}

// Collapsible panels
document.querySelectorAll('.collapsible .panel-toggle').forEach(toggle => {
    toggle.addEventListener('click', () => {
        toggle.closest('.collapsible').classList.toggle('open');
    });
});

// Init
async function init() {
    const scene = await initScene();
    mapper = new EventMapper(scene);
    connect();
}

init();
