/**
 * Errors Panel — shows failed rows.
 */

export function initErrorsPanel(state) {
    updateErrorsPanel(state);
}

export function updateErrorsPanel(state) {
    const content = document.getElementById('errors-content');
    const badge = document.getElementById('errors-count');
    const panel = document.getElementById('errors-panel');

    const rows = state.rows || {};
    const failed = Object.entries(rows).filter(([_, r]) => r.status === 'failed');

    badge.textContent = failed.length || '';
    badge.style.display = failed.length ? '' : 'none';

    if (failed.length === 0) {
        content.innerHTML = '<div style="color: var(--text-dim)">No errors</div>';
        return;
    }

    // Auto-open when errors appear
    panel.classList.add('open');

    content.innerHTML = failed.map(([id, r]) => `
        <div class="error-row">
            <span class="error-row-id">${id}</span>
            <div class="error-msg">${r.error || 'Unknown error'}</div>
        </div>
    `).join('');
}
