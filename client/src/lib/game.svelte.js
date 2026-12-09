// Shared reactive state + every action the UI can trigger.
// Components read `game.*` and call the exported functions.

import { io } from "socket.io-client";

const SESSION_KEY = "al-rabit-session";
const NAME_KEY = "al-rabit-name";
const ACK_TIMEOUT_MS = 8000;

export const game = $state({
  connected: false,
  room: null, // public room state from the server
  playerId: null, // my player id
  error: null, // error code to show (translated in the UI)
  busy: false, // a request is in flight
});

const socket = io();

// --- persistence (survives page refresh / phone lock) ------------------------

function saveSession(data) {
  localStorage.setItem(SESSION_KEY, JSON.stringify(data));
}
function loadSession() {
  try {
    return JSON.parse(localStorage.getItem(SESSION_KEY));
  } catch {
    return null;
  }
}
function clearSession() {
  localStorage.removeItem(SESSION_KEY);
  game.room = null;
  game.playerId = null;
}

export const savedName = () => localStorage.getItem(NAME_KEY) ?? "";

// --- low-level request helper ----------------------------------------------------

async function request(event, payload = {}) {
  game.busy = true;
  game.error = null;
  try {
    const res = await socket.timeout(ACK_TIMEOUT_MS).emitWithAck(event, payload);
    if (!res?.ok) game.error = res?.error ?? "unknown";
    return res ?? { ok: false };
  } catch {
    game.error = "timeout";
    return { ok: false };
  } finally {
    game.busy = false;
  }
}

function onJoined(res) {
  if (!res.ok) return;
  game.playerId = res.playerId;
  saveSession({ code: res.code, playerId: res.playerId, token: res.token });
}

// --- socket events ---------------------------------------------------------------

socket.on("connect", async () => {
  game.connected = true;
  // Reconnect to my seat after a refresh or a network drop.
  const saved = loadSession();
  if (!saved) return;
  const res = await request("resume", saved);
  if (res.ok) onJoined(res);
  else clearSession();
});

socket.on("disconnect", () => {
  game.connected = false;
});

socket.on("room_state", (room) => {
  game.room = room;
});

// --- actions -------------------------------------------------------------------

export async function createRoom(name) {
  localStorage.setItem(NAME_KEY, name);
  onJoined(await request("create_room", { name }));
}

export async function joinRoom(code, name) {
  localStorage.setItem(NAME_KEY, name);
  onJoined(await request("join_room", { code, name }));
}

export async function leaveRoom() {
  await request("leave_room");
  clearSession();
  game.error = null;
}

export function updateSettings(patch) {
  return request("update_settings", patch);
}

export function startGame() {
  return request("start_game");
}

export function clearError() {
  game.error = null;
}
