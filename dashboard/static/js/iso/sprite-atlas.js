/**
 * Sprite Atlas — Habbo-style pixel-art characters (PixiJS 7).
 * Black outlines, 2-tone shading, unique hair per agent, accessories.
 */

const CHAR_W = 32;
const CHAR_H = 48;
const OL = 0x111122; // outline color

const AGENT_PALETTE = {
    sheets_reader: {
        shirt: 0x4ade80, shirtDk: 0x22c55e,
        pants: 0x475569, pantsDk: 0x334155,
        hair: 0x92702a, hairDk: 0x6d5420,
        skin: 0xf5d0a9, skinDk: 0xd4a878,
        shoe: 0x4a3728, hairType: 'short', acc: 'glasses',
    },
    prompt_generator: {
        shirt: 0x60a5fa, shirtDk: 0x3b82f6,
        pants: 0x334155, pantsDk: 0x1e293b,
        hair: 0x1e1e2e, hairDk: 0x121220,
        skin: 0xf5d0a9, skinDk: 0xd4a878,
        shoe: 0x2a2018, hairType: 'spiky', acc: null,
    },
    prompt_verifier: {
        shirt: 0xa78bfa, shirtDk: 0x8b5cf6,
        pants: 0x475569, pantsDk: 0x334155,
        hair: 0xe8c84a, hairDk: 0xc9a832,
        skin: 0xf5d0a9, skinDk: 0xd4a878,
        shoe: 0x4a3728, hairType: 'long', acc: null,
    },
    image_generator: {
        shirt: 0xfb923c, shirtDk: 0xf97316,
        pants: 0x3a2f28, pantsDk: 0x271f18,
        hair: 0xb83c3c, hairDk: 0x8b2c2c,
        skin: 0xeaba88, skinDk: 0xcc9c6c,
        shoe: 0x1e1810, hairType: 'curly', acc: 'headphones',
    },
    sheets_writer: {
        shirt: 0x34d399, shirtDk: 0x10b981,
        pants: 0x334155, pantsDk: 0x1e293b,
        hair: 0x7a4f18, hairDk: 0x5a3a10,
        skin: 0xf5d0a9, skinDk: 0xd4a878,
        shoe: 0x2a2018, hairType: 'neat', acc: 'bowtie',
    },
};

/** Outlined rectangle: 1px dark border then fill */
function oR(g, x, y, w, h, c) {
    g.beginFill(OL); g.drawRect(x - 1, y - 1, w + 2, h + 2); g.endFill();
    g.beginFill(c);  g.drawRect(x, y, w, h);                   g.endFill();
}

/** Shaded outlined rectangle: left portion darker */
function sR(g, x, y, w, h, c, dk) {
    oR(g, x, y, w, h, c);
    g.beginFill(dk); g.drawRect(x, y, Math.max(1, (w * 0.35) | 0), h); g.endFill();
}

function drawHair(g, p, bob) {
    const cx = 16;
    const hy = 3 + bob;

    switch (p.hairType) {
        case 'short':
            oR(g, cx - 6, hy, 12, 5, p.hair);
            g.beginFill(p.hairDk);
            g.drawRect(cx - 6, hy + 2, 3, 3);
            g.drawRect(cx + 3, hy + 2, 3, 3);
            g.endFill();
            break;
        case 'spiky':
            oR(g, cx - 6, hy, 12, 5, p.hair);
            oR(g, cx - 4, hy - 5, 3, 6, p.hair);
            oR(g, cx, hy - 7, 3, 8, p.hair);
            oR(g, cx + 4, hy - 4, 2, 5, p.hair);
            g.beginFill(p.hairDk);
            g.drawRect(cx - 1, hy - 3, 2, 4);
            g.endFill();
            break;
        case 'long':
            oR(g, cx - 7, hy - 1, 14, 6, p.hair);
            oR(g, cx - 7, hy + 5, 3, 12, p.hair);
            oR(g, cx + 4, hy + 5, 3, 12, p.hair);
            g.beginFill(p.hairDk);
            g.drawRect(cx - 7, hy + 8, 2, 9);
            g.drawRect(cx + 5, hy + 8, 2, 9);
            g.endFill();
            break;
        case 'curly':
            oR(g, cx - 7, hy - 4, 14, 9, p.hair);
            oR(g, cx - 8, hy - 2, 16, 6, p.hair);
            g.beginFill(p.hairDk);
            g.drawRect(cx - 6, hy - 3, 2, 2);
            g.drawRect(cx - 2, hy - 2, 2, 2);
            g.drawRect(cx + 3, hy - 3, 2, 2);
            g.drawRect(cx - 5, hy + 1, 2, 2);
            g.drawRect(cx + 4, hy + 1, 2, 2);
            g.endFill();
            break;
        case 'neat':
            oR(g, cx - 6, hy - 1, 12, 6, p.hair);
            g.beginFill(p.hairDk);
            g.drawRect(cx - 1, hy - 1, 1, 5);
            g.drawRect(cx - 6, hy + 2, 2, 3);
            g.drawRect(cx + 4, hy + 2, 2, 3);
            g.endFill();
            break;
    }
}

function drawAccessory(g, p, bob) {
    const cx = 16;
    if (p.acc === 'glasses') {
        g.beginFill(0x888899);
        g.drawRect(cx - 5, 9 + bob, 5, 4);
        g.drawRect(cx + 1, 9 + bob, 5, 4);
        g.endFill();
        g.beginFill(0xaaddff, 0.25);
        g.drawRect(cx - 4, 10 + bob, 3, 2);
        g.drawRect(cx + 2, 10 + bob, 3, 2);
        g.endFill();
        g.beginFill(0x888899);
        g.drawRect(cx, 10 + bob, 1, 1);
        g.endFill();
    }
    if (p.acc === 'headphones') {
        g.beginFill(0x555566);
        g.drawRect(cx - 7, 3 + bob, 2, 7);
        g.drawRect(cx + 5, 3 + bob, 2, 7);
        g.endFill();
        g.beginFill(0x555566);
        g.drawRect(cx - 6, 2 + bob, 12, 2);
        g.endFill();
        oR(g, cx - 8, 7 + bob, 3, 4, 0x444455);
        oR(g, cx + 5, 7 + bob, 3, 4, 0x444455);
        g.beginFill(0x666677);
        g.drawRect(cx - 7, 8 + bob, 1, 2);
        g.drawRect(cx + 6, 8 + bob, 1, 2);
        g.endFill();
    }
    if (p.acc === 'bowtie') {
        g.beginFill(0xe04040);
        g.drawRect(cx - 3, 17 + bob, 2, 3);
        g.drawRect(cx + 1, 17 + bob, 2, 3);
        g.endFill();
        g.beginFill(0xc03030);
        g.drawRect(cx - 1, 18 + bob, 2, 1);
        g.endFill();
    }
}

function drawCharFrame(g, p, frame, state) {
    const cx = 16;
    const bob = (state === 'idle' && frame === 1) ? -1 : 0;

    // Walk offsets
    const wk = state === 'walking';
    const lL = wk ? [0, -3, 0, 3][frame] : 0;
    const rL = wk ? [0, 3, 0, -3][frame] : 0;
    const lA = wk ? [0, 2, 0, -2][frame] : 0;
    const rA = wk ? [0, -2, 0, 2][frame] : 0;

    // Work offsets
    const wA = (state === 'working') ? [0, -3, -1][frame] : 0;

    // === Shadow ===
    g.beginFill(0x000000, 0.3);
    g.drawEllipse(cx, 45, 10, 3);
    g.endFill();

    // === Legs + shoes ===
    sR(g, cx - 5, 30 + bob, 4, 10 + Math.max(lL, 0), p.pants, p.pantsDk);
    oR(g, cx - 5, 39 + bob + lL, 5, 3, p.shoe);
    // shoe highlight
    g.beginFill(0xffffff, 0.08); g.drawRect(cx - 4, 39 + bob + lL, 3, 1); g.endFill();

    sR(g, cx + 1, 30 + bob, 4, 10 + Math.max(rL, 0), p.pants, p.pantsDk);
    oR(g, cx + 1, 39 + bob + rL, 5, 3, p.shoe);
    g.beginFill(0xffffff, 0.08); g.drawRect(cx + 2, 39 + bob + rL, 3, 1); g.endFill();

    // === Body / shirt ===
    sR(g, cx - 5, 18 + bob, 10, 12, p.shirt, p.shirtDk);
    // collar shadow
    g.beginFill(p.shirtDk); g.drawRect(cx - 2, 18 + bob, 4, 2); g.endFill();
    // belt line
    g.beginFill(OL, 0.4); g.drawRect(cx - 5, 29 + bob, 10, 1); g.endFill();
    // shirt highlight
    g.beginFill(0xffffff, 0.06); g.drawRect(cx + 1, 20 + bob, 3, 6); g.endFill();

    // === Arms ===
    sR(g, cx - 8, 19 + bob + lA + wA, 3, 9, p.shirt, p.shirtDk);
    sR(g, cx + 5, 19 + bob + rA + wA, 3, 9, p.shirt, p.shirtDk);
    // hands
    oR(g, cx - 8, 27 + bob + lA + wA, 3, 2, p.skin);
    oR(g, cx + 5, 27 + bob + rA + wA, 3, 2, p.skin);

    // === Neck ===
    g.beginFill(p.skinDk); g.drawRect(cx - 2, 16 + bob, 4, 3); g.endFill();

    // === Head ===
    sR(g, cx - 6, 4 + bob, 12, 13, p.skin, p.skinDk);
    // ear nubs
    g.beginFill(p.skinDk);
    g.drawRect(cx - 7, 8 + bob, 1, 3);
    g.drawRect(cx + 6, 8 + bob, 1, 3);
    g.endFill();

    // === Hair ===
    drawHair(g, p, bob);

    // === Face ===
    // eye whites
    g.beginFill(0xffffff);
    g.drawRect(cx - 4, 9 + bob, 3, 3);
    g.drawRect(cx + 1, 9 + bob, 3, 3);
    g.endFill();
    // pupils
    g.beginFill(0x1a1a2e);
    g.drawRect(cx - 3, 10 + bob, 2, 2);
    g.drawRect(cx + 1, 10 + bob, 2, 2);
    g.endFill();
    // highlights
    g.beginFill(0xffffff);
    g.drawRect(cx - 4, 9 + bob, 1, 1);
    g.drawRect(cx + 1, 9 + bob, 1, 1);
    g.endFill();
    // eyebrows
    g.beginFill(OL, 0.5);
    g.drawRect(cx - 4, 8 + bob, 3, 1);
    g.drawRect(cx + 1, 8 + bob, 3, 1);
    g.endFill();
    // mouth
    g.beginFill(0x994444, 0.5);
    g.drawRect(cx - 1, 14 + bob, 3, 1);
    g.endFill();
    // cheek blush
    g.beginFill(0xff9999, 0.12);
    g.drawRect(cx - 5, 12 + bob, 2, 2);
    g.drawRect(cx + 3, 12 + bob, 2, 2);
    g.endFill();

    // === Accessory ===
    drawAccessory(g, p, bob);
}

export function generateSpriteTextures(app, agentId) {
    const pal = AGENT_PALETTE[agentId] || AGENT_PALETTE.sheets_reader;
    const textures = { idle: [], walking: [], working: [] };

    for (const [state, count] of [['idle', 2], ['walking', 4], ['working', 3]]) {
        for (let f = 0; f < count; f++) {
            const g = new PIXI.Graphics();
            drawCharFrame(g, pal, f, state);
            const rt = PIXI.RenderTexture.create({ width: CHAR_W, height: CHAR_H });
            app.renderer.render(g, { renderTexture: rt });
            textures[state].push(rt);
            g.destroy();
        }
    }
    return textures;
}

export { CHAR_W, CHAR_H };
