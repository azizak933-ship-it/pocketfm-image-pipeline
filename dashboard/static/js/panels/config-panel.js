/**
 * Config Panel — read-only project config summary.
 */

const DISPLAY_KEYS = [
    ['project_name', 'Project'],
    ['sheet_url', 'Sheet'],
    ['sheet_tab_name', 'Tab'],
    ['prompt_gen_method', 'Prompt Gen'],
    ['image_model', 'Image Model'],
    ['aspect_ratio', 'Aspect Ratio'],
    ['prompts_per_row', 'Prompts/Row'],
    ['max_concurrent_images', 'Concurrency'],
];

export function initConfigPanel(config) {
    const content = document.getElementById('config-content');
    if (!config || Object.keys(config).length === 0) {
        content.innerHTML = '<div style="color: var(--text-dim)">No config loaded</div>';
        return;
    }

    content.innerHTML = DISPLAY_KEYS
        .filter(([key]) => config[key] != null && config[key] !== '')
        .map(([key, label]) => {
            let val = config[key];
            if (key === 'sheet_url' && typeof val === 'string') {
                val = val.length > 50 ? val.slice(0, 50) + '...' : val;
            }
            return `<div class="config-row">
                <span class="config-key">${label}</span>
                <span class="config-val">${val}</span>
            </div>`;
        }).join('');
}
