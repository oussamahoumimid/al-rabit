<!-- Shown over the round screens while too few players are connected. -->
<script>
  import BigButton from "./BigButton.svelte";
  import { t } from "../i18n/ar.js";
  import { game, endGame } from "../lib/game.svelte.js";

  const room = $derived(game.room);
  const online = $derived(room.players.filter((p) => p.connected).length);
  const isHost = $derived(room.hostId === game.playerId);
</script>

<div class="paused card stack">
  <h2>{t.paused.title}</h2>
  <p>{t.paused.waiting(online, room.minPlayers)}</p>
  <p class="muted">{t.paused.timerKept}</p>
  {#if isHost}
    <BigButton color="ghost" disabled={game.busy} onclick={endGame}>{t.paused.endGame}</BigButton>
  {/if}
</div>

<style>
  .paused {
    border: 3px solid var(--orange);
    text-align: center;
    margin-bottom: 14px;
    animation: pop-in 0.3s ease-out;
  }
  h2 {
    color: var(--orange);
  }
  p {
    margin: 0;
    font-weight: 700;
  }
  .muted {
    color: var(--muted);
    font-size: 0.9rem;
  }
</style>
