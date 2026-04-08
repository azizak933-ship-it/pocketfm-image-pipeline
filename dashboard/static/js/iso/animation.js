/**
 * Animation — tween engine using PixiJS 7 ticker.
 */

const activeTweens = [];

export function easeInOutQuad(t) {
    return t < 0.5 ? 2 * t * t : -1 + (4 - 2 * t) * t;
}

export function tween(target, prop, from, to, duration, easing = easeInOutQuad) {
    return new Promise(resolve => {
        target[prop] = from;
        activeTweens.push({ target, prop, from, to, duration, easing, elapsed: 0, resolve });
    });
}

export function updateTweens(dt) {
    for (let i = activeTweens.length - 1; i >= 0; i--) {
        const t = activeTweens[i];
        t.elapsed += dt;
        const progress = Math.min(t.elapsed / t.duration, 1);
        t.target[t.prop] = t.from + (t.to - t.from) * t.easing(progress);
        if (progress >= 1) {
            t.target[t.prop] = t.to;
            activeTweens.splice(i, 1);
            t.resolve();
        }
    }
}

let started = false;
export function startTweenLoop(app) {
    if (started) return;
    started = true;
    app.ticker.add((dt) => {
        updateTweens(dt / 60); // PixiJS 7 passes delta frames, convert to ~seconds
    });
}
