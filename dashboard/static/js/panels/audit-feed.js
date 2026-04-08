/**
 * Audit Feed — scrolling event log.
 */

const MAX_ENTRIES = 200;
let entryCount = 0;

function formatTime(ts) {
    if (!ts) return '';
    try {
        const d = new Date(ts);
        return d.toLocaleTimeString('en-US', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' });
    } catch {
        return '';
    }
}

export function initAuditFeed() {
    // Already initialized via DOM
}

export function addAuditEntry(entry, animate = true) {
    const feed = document.getElementById('audit-feed');
    const div = document.createElement('div');
    div.className = 'audit-entry';
    if (!animate) div.style.animation = 'none';

    const time = formatTime(entry.ts);
    const stage = entry.stage || '';
    const action = entry.action || '';
    const detail = entry.detail || '';

    div.innerHTML = `
        <span class="audit-ts">${time}</span>
        <span class="audit-stage">${stage}</span>
        <span class="audit-action">${action}</span>
        <span class="audit-detail">${detail}</span>
    `;

    feed.insertBefore(div, feed.firstChild);
    entryCount++;

    // Trim old entries
    while (entryCount > MAX_ENTRIES && feed.lastChild) {
        feed.removeChild(feed.lastChild);
        entryCount--;
    }
}
