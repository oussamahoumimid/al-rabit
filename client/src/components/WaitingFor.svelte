<!-- Small row of colored names: who we are still waiting for. -->
<script>
  import { t } from "../i18n/ar.js";
  import { game } from "../lib/game.svelte.js";

  let { ids = [], label = "" } = $props();
  const players = $derived(game.room.players.filter((p) => ids.includes(p.id)));
</script>

<div class="waiting">
  <span class="label">{label}</span>
  {#if players.length}
    <span class="muted">{t.round.waitingFor}</span>
    {#each players as p (p.id)}
      <span class="name" class:offline={!p.connected} style="--c: {p.color}">{p.name}</span>
    {/each}
  {/if}
</div>

<style>
  .waiting {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
    font-size: 0.9rem;
    font-weight: 700;
  }
  .label {
    margin-inline-end: 6px;
  }
  .muted {
    color: var(--muted);
  }
  .name {
    border: 2px solid var(--c);
    color: var(--c);
    border-radius: 999px;
    padding: 0 10px;
  }
  .offline {
    opacity: 0.45;
  }
</style>
