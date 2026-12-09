<!-- Waiting room: room code, invite, live player list, host settings, start. -->
<script>
  import BigButton from "../components/BigButton.svelte";
  import PlayerChip from "../components/PlayerChip.svelte";
  import { t } from "../i18n/ar.js";
  import { game, leaveRoom, startGame, updateSettings } from "../lib/game.svelte.js";

  const room = $derived(game.room);
  const isHost = $derived(room.hostId === game.playerId);
  const connected = $derived(room.players.filter((p) => p.connected).length);
  const canStart = $derived(isHost && connected >= room.minPlayers && !game.busy);
  const s = $derived(room.settings);

  let copied = $state(false);

  async function invite() {
    const url = `${location.origin}/?room=${room.code}`;
    const text = t.lobby.inviteText(room.code);
    if (navigator.share) {
      try {
        await navigator.share({ title: t.appName, text, url });
        return;
      } catch {
        /* user cancelled: fall back to copying */
      }
    }
    await navigator.clipboard?.writeText(`${text}\n${url}`);
    copied = true;
    setTimeout(() => (copied = false), 2000);
  }

  const changeRounds = (delta) => updateSettings({ roundsDelta: delta });
</script>

<section class="code-box card">
  <span>{t.lobby.roomCode}</span>
  <strong>{room.code}</strong>
  <button class="invite" onclick={invite}>{copied ? t.lobby.copied : `📤 ${t.lobby.invite}`}</button>
</section>

<section class="stack section">
  <h2>{t.lobby.players(room.players.length, room.maxPlayers)}</h2>
  <ul class="players">
    {#each room.players as p (p.id)}
      <PlayerChip player={p} isHost={p.id === room.hostId} isMe={p.id === game.playerId} />
    {/each}
  </ul>
</section>

<section class="card stack section settings" class:readonly={!isHost}>
  <h2>⚙️ {t.lobby.settings}</h2>

  <div class="row">
    <span>{t.lobby.rounds}</span>
    <div class="stepper">
      <button disabled={!isHost || s.roundPerPlayer || s.rounds <= 3} onclick={() => changeRounds(-1)} aria-label="-">−</button>
      <b>{s.roundPerPlayer ? room.players.length : s.rounds}</b>
      <button disabled={!isHost || s.roundPerPlayer || s.rounds >= 10} onclick={() => changeRounds(1)} aria-label="+">+</button>
    </div>
  </div>

  <label class="row toggle">
    <span>{t.lobby.roundPerPlayer}</span>
    <input
      type="checkbox"
      checked={s.roundPerPlayer}
      disabled={!isHost}
      onchange={(e) => updateSettings({ roundPerPlayer: e.target.checked })}
    />
  </label>

  <div class="row stacked">
    <span>{t.lobby.difficulty}</span>
    <div class="segmented">
      {#each ["progressive", "easy", "hard"] as d}
        <button class:active={s.difficulty === d} disabled={!isHost} onclick={() => updateSettings({ difficulty: d })}>
          {t.lobby.difficulties[d]}
        </button>
      {/each}
    </div>
  </div>

  <div class="row stacked">
    <span>{t.lobby.speed}</span>
    <div class="segmented">
      {#each ["fast", "normal", "relaxed"] as sp}
        <button class:active={s.speed === sp} disabled={!isHost} onclick={() => updateSettings({ speed: sp })}>
          {t.lobby.speeds[sp]}
        </button>
      {/each}
    </div>
  </div>
</section>

<footer class="stack section">
  {#if isHost}
    <BigButton color="teal" disabled={!canStart} onclick={startGame}>
      {connected >= room.minPlayers ? t.lobby.start : t.lobby.waitingPlayers(connected, room.minPlayers)}
    </BigButton>
  {:else}
    <p class="waiting">{t.lobby.waitingHost}</p>
  {/if}
  <BigButton color="ghost" onclick={leaveRoom}>{t.lobby.leave}</BigButton>
</footer>

<style>
  .section {
    margin-top: 18px;
  }
  h2 {
    font-size: 1.15rem;
  }
  .code-box {
    text-align: center;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 4px;
  }
  .code-box span {
    color: var(--muted);
    font-weight: 700;
  }
  .code-box strong {
    direction: ltr;
    font-size: 3.2rem;
    letter-spacing: 0.25em;
    color: var(--yellow);
    line-height: 1.1;
  }
  .invite {
    margin-top: 8px;
    font: inherit;
    font-weight: 800;
    background: var(--pink);
    color: #2b1b4a;
    border: none;
    border-radius: 999px;
    padding: 10px 22px;
    min-height: 48px;
    cursor: pointer;
  }
  .players {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin: 0;
    color: var(--text);
    font-weight: 700;
  }
  .stepper {
    display: flex;
    align-items: center;
    gap: 14px;
  }
  .stepper b {
    min-width: 2ch;
    text-align: center;
    font-size: 1.4rem;
  }
  .stepper button,
  .segmented button {
    font: inherit;
    font-weight: 800;
    border: none;
    cursor: pointer;
    color: var(--text);
    background: var(--card-2);
  }
  .stepper button {
    width: 48px;
    height: 48px;
    border-radius: 14px;
    font-size: 1.5rem;
  }
  .row.stacked {
    flex-direction: column;
    align-items: stretch;
    gap: 6px;
  }
  .stacked .segmented button {
    flex: 1;
  }
  .segmented {
    display: flex;
    background: var(--bg-deep);
    border-radius: 14px;
    padding: 4px;
  }
  .segmented button {
    background: transparent;
    white-space: nowrap;
    padding: 8px 10px;
    border-radius: 10px;
    min-height: 44px;
  }
  .segmented button.active {
    background: var(--yellow);
    color: #2b1b4a;
  }
  button:disabled {
    cursor: default;
  }
  .readonly .stepper button:disabled,
  .stepper button:disabled {
    opacity: 0.4;
  }
  .readonly .segmented button.active:disabled {
    opacity: 1;
  }
  .waiting {
    text-align: center;
    color: var(--muted);
    font-weight: 700;
    margin: 0;
  }
</style>
