<!-- Top of every round screen: round number, timer, the two words, Truth Teller. -->
<script>
  import Timer from "./Timer.svelte";
  import { t } from "../i18n/ar.js";
  import { game } from "../lib/game.svelte.js";

  let { showTeller = true } = $props();

  const room = $derived(game.room);
  const r = $derived(room.round);
  const teller = $derived(room.players.find((p) => p.id === r.tellerId));
  const isTeller = $derived(r.tellerId === game.playerId);
</script>

<header class="stack">
  <div class="top">
    <span class="round">{t.round.label(r.number, r.total)} · <span class="level {r.level}">{t.round.levels[r.level]}</span></span>
    {#if showTeller}
      <span class="teller" style="--c: {teller?.color ?? '#fff'}">
        {isTeller ? t.round.tellerYou : t.round.tellerIs(teller?.name ?? "؟")}
      </span>
    {/if}
  </div>
  <Timer />
  <div class="words">
    <span class="word a">{r.words[0]}</span>
    <span class="link">🔗</span>
    <span class="word b">{r.words[1]}</span>
  </div>
  {#if r.notice === "teller_timeout" && room.phase === "writing"}
    <p class="notice">{t.round.tellerTimeout}</p>
  {:else if r.notice === "swapped" && room.phase === "writing" && !isTeller}
    <p class="notice">{t.round.swapped}</p>
  {/if}
</header>

<style>
  .top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    font-weight: 800;
    flex-wrap: wrap;
    padding-inline-end: 52px; /* room for the sound button */
    min-height: 44px;
  }
  .round {
    color: var(--muted);
  }
  .level.easy { color: var(--teal); }
  .level.medium { color: var(--yellow); }
  .level.hard { color: var(--danger); }
  .teller {
    background: var(--c);
    color: #2b1b4a;
    border-radius: 999px;
    padding: 2px 12px;
    font-size: 0.9rem;
  }
  .words {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
    flex-wrap: wrap;
    margin: 6px 0;
  }
  .word {
    font-family: var(--font-display);
    font-size: 2rem;
    font-weight: 800;
    padding: 6px 18px;
    border-radius: 18px;
    color: #2b1b4a;
    box-shadow: 0 5px 0 rgba(0, 0, 0, 0.25);
    animation: pop-in 0.4s ease-out both;
  }
  .a { background: var(--yellow); transform: rotate(-2deg); }
  .b { background: var(--pink); transform: rotate(2deg); animation-delay: 0.1s; }
  .link { font-size: 1.6rem; }
  .notice {
    margin: 0;
    background: rgba(255, 159, 67, 0.18);
    border: 2px solid var(--orange);
    border-radius: 14px;
    padding: 8px 12px;
    font-weight: 700;
    font-size: 0.95rem;
  }
</style>
