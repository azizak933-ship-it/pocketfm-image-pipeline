/**
 * Status Panel — stage progress bar with 7 segments.
 */

const STAGES = ['CONFIG', 'READ', 'PROMPT_GEN', 'STORE', 'IMAGE_GEN', 'WRITE_BACK', 'DONE'];
const STAGE_LABELS = {
    CONFIG: 'Config',
    READ: 'Read',
    PROMPT_GEN: 'Prompts',
    STORE: 'Verify',
    IMAGE_GEN: 'Images',
    WRITE_BACK: 'Write',
    DONE: 'Done',
};

let currentStage = 'INIT';

function render() {
    const bar = document.getElementById('stage-bar');
    const label = document.getElementById('stage-label');

    const stageIdx = STAGES.indexOf(currentStage);
    const isFailed = currentStage === 'FAILED';

    bar.innerHTML = STAGES.map((s, i) => {
        let cls = 'stage-segment';
        if (isFailed) {
            cls += i <= stageIdx ? ' failed' : '';
        } else if (i < stageIdx) {
            cls += ' completed';
        } else if (i === stageIdx) {
            cls += currentStage === 'DONE' ? ' completed' : ' active';
        }
        return `<div class="${cls}">${STAGE_LABELS[s]}</div>`;
    }).join('');

    if (isFailed) {
        label.textContent = 'Pipeline FAILED';
        label.style.color = '#f87171';
    } else if (currentStage === 'DONE') {
        label.textContent = 'Pipeline completed!';
        label.style.color = '#4ade80';
    } else if (currentStage === 'INIT') {
        label.textContent = 'Waiting for pipeline...';
        label.style.color = '#8888a0';
    } else {
        label.textContent = `Running: ${STAGE_LABELS[currentStage] || currentStage}`;
        label.style.color = '#60a5fa';
    }
}

export function initStatusPanel(state) {
    currentStage = state.stage || 'INIT';
    render();
}

export function updateStatusPanel(state) {
    if (state.stage && state.stage !== currentStage) {
        currentStage = state.stage;
        render();
    }
}
