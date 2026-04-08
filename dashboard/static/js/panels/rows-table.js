/**
 * Rows Table — live per-row status display.
 */

const STATUS_LABELS = {
    pending: 'Pending',
    prompts_generated: 'Prompts',
    prompts_stored: 'Verified',
    images_generated: 'Images',
    written_back: 'Done',
    failed: 'Failed',
};

let rows = {};

function render() {
    const tbody = document.getElementById('rows-body');
    const count = document.getElementById('rows-count');

    const entries = Object.entries(rows).sort((a, b) => a[1].row_index - b[1].row_index);
    count.textContent = entries.length ? `${entries.length}` : '';

    tbody.innerHTML = entries.map(([id, r]) => {
        const status = r.status || 'pending';
        const statusLabel = STATUS_LABELS[status] || status;
        const prompts = r.prompt_count != null ? r.prompt_count : '-';
        const images = r.image_paths ? r.image_paths.length : (r.image_urls ? r.image_urls.length : '-');
        return `<tr>
            <td>${id}</td>
            <td><span class="status-badge status-${status}">${statusLabel}</span></td>
            <td>${prompts}</td>
            <td>${images}</td>
        </tr>`;
    }).join('');
}

export function initRowsTable(state) {
    rows = state.rows || {};
    render();
}

export function updateRowsTable(state) {
    if (state.rows) {
        rows = state.rows;
        render();
    }
}
