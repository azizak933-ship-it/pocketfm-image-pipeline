/**
 * Map Layout — compact 2-row staggered arrangement with visible corridors.
 *
 * Layout (top view):
 *   [Room 0]  ──  [Room 1]  ──  [Room 2]
 *                  [Room 3]  ──  [Room 4]
 *
 * Rooms are 8x6 tiles, corridors are 2 tiles wide.
 */

/** Room definitions. Origin = top-left tile. */
export const ROOMS = [
    { id: 'sheets_archive',   idx: 0, origin: [0, 0],   cols: 8, rows: 6, color: 0x4ade80, label: 'Sheets Archive',  agentId: 'sheets_reader' },
    { id: 'prompt_lab',       idx: 1, origin: [10, 0],  cols: 8, rows: 6, color: 0x60a5fa, label: 'Prompt Lab',      agentId: 'prompt_generator' },
    { id: 'the_vault',        idx: 2, origin: [20, 0],  cols: 8, rows: 6, color: 0xa78bfa, label: 'The Vault',       agentId: 'prompt_verifier' },
    { id: 'image_studio',     idx: 3, origin: [10, 8],  cols: 8, rows: 6, color: 0xfb923c, label: 'Image Studio',    agentId: 'image_generator' },
    { id: 'sheets_dispatch',  idx: 4, origin: [20, 8],  cols: 8, rows: 6, color: 0x34d399, label: 'Sheets Dispatch', agentId: 'sheets_writer' },
];

/** Agent display names. */
export const AGENTS = {
    sheets_reader:    { name: 'Archie',   roomIdx: 0 },
    prompt_generator: { name: 'Lexie',    roomIdx: 1 },
    prompt_verifier:  { name: 'Vaultie',  roomIdx: 2 },
    image_generator:  { name: 'Pixel',    roomIdx: 3 },
    sheets_writer:    { name: 'Dispatch', roomIdx: 4 },
};

/** Workstation tile (absolute). */
export function deskTile(roomIdx) {
    const r = ROOMS[roomIdx];
    return [r.origin[0] + 4, r.origin[1] + 2];
}

/** Agent home tile (absolute). */
export function homeTile(roomIdx) {
    const r = ROOMS[roomIdx];
    return [r.origin[0] + 4, r.origin[1] + 4];
}

/**
 * Corridors between rooms.
 * Adjacency graph:
 *   0 → 1 (horizontal)
 *   1 → 2 (horizontal)
 *   1 → 3 (vertical, down from room 1 to room 3)
 *   2 → 4 (vertical, down from room 2 to room 4)
 */
export const CORRIDORS = [
    { from: 0, to: 1, tiles: { x1: 8, y1: 2, x2: 9, y2: 3 } },
    { from: 1, to: 2, tiles: { x1: 18, y1: 2, x2: 19, y2: 3 } },
    { from: 1, to: 3, tiles: { x1: 13, y1: 6, x2: 14, y2: 7 } },
    { from: 2, to: 4, tiles: { x1: 23, y1: 6, x2: 24, y2: 7 } },
];

/** Pipeline flow path: 0 → 1 → 2 → (down) 3 → (right) 4
 *  But stages map linearly: READ=0, PROMPT_GEN=1, STORE=2, IMAGE_GEN=3, WRITE_BACK=4
 */

/** Get corridor index connecting two rooms (or -1). */
function findCorridor(fromIdx, toIdx) {
    return CORRIDORS.findIndex(c =>
        (c.from === fromIdx && c.to === toIdx) ||
        (c.from === toIdx && c.to === fromIdx)
    );
}

/**
 * Get waypoint path between two adjacent rooms.
 * Returns array of [tx, ty] tiles.
 */
export function getPath(fromRoomIdx, toRoomIdx) {
    const ci = findCorridor(fromRoomIdx, toRoomIdx);
    if (ci === -1) {
        // Not directly adjacent — find intermediate path
        // Pipeline flow: 0→1→2→3→4 but layout is:
        //   0-1-2
        //     3-4
        // So 2→3 goes: 2→1 corridor, 1→3 corridor
        // And 3→4 is direct
        if (fromRoomIdx === 2 && toRoomIdx === 3) {
            return [...getPath(2, 1), ...getPath(1, 3)];
        }
        if (fromRoomIdx === 3 && toRoomIdx === 2) {
            return [...getPath(3, 1), ...getPath(1, 2)];
        }
        return [deskTile(toRoomIdx)];
    }

    const c = CORRIDORS[ci];
    const midX = (c.tiles.x1 + c.tiles.x2) / 2;
    const midY = (c.tiles.y1 + c.tiles.y2) / 2;
    const forward = c.from === fromRoomIdx;

    const fromRoom = ROOMS[fromRoomIdx];
    const toRoom = ROOMS[toRoomIdx];

    // Exit point from source room
    const exitTile = [midX, midY];
    // Entry point into destination room
    const entryTile = [toRoom.origin[0] + 2, toRoom.origin[1] + 2];

    return forward
        ? [exitTile, entryTile]
        : [exitTile, [fromRoom.origin[0] + 2, fromRoom.origin[1] + 2]]; // walking back
}

/** Pipeline stage to room index. */
export const STAGE_TO_ROOM = {
    READ: 0,
    PROMPT_GEN: 1,
    STORE: 2,
    IMAGE_GEN: 3,
    WRITE_BACK: 4,
};

/** Pipeline stage to agent ID. */
export const STAGE_TO_AGENT = {
    READ:       'sheets_reader',
    PROMPT_GEN: 'prompt_generator',
    STORE:      'prompt_verifier',
    IMAGE_GEN:  'image_generator',
    WRITE_BACK: 'sheets_writer',
};
