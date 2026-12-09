<!-- Countdown bar for the current phase. Turns red in the last 10 seconds. -->
<script>
  import { game } from "../lib/game.svelte.js";
  import { play } from "../lib/sounds.svelte.js";

  let now = $state(Date.now());

  $effect(() => {
    const id = setInterval(() => (now = Date.now()), 250);
    return () => clearInterval(id);
  });

  const left = $derived(game.deadline ? Math.max(0, game.deadline - now) : 0);
  const seconds = $derived(Math.ceil(left / 1000));
  const urgent = $derived(seconds <= 10);

  // Tick once per second during the last 10 seconds (not while paused).
  let lastTick = 0;
  $effect(() => {
    if (game.deadline && !game.room?.paused && seconds > 0 && seconds <= 10 && seconds !== lastTick) play("tick");
    lastTick = seconds;
  });
</script>

{#if game.deadline}
  <div class="timer" class:urgent>
    <div class="bar" style="width: {Math.min(100, (left / game.duration) * 100)}%"></div>
    <span>⏱️ {seconds}</span>
  </div>
{/if}

<style>
  .timer {
    position: relative;
    height: 34px;
    border-radius: 999px;
    background: var(--bg-deep);
    overflow: hidden;
    display: grid;
    place-items: center;
  }
  .bar {
    position: absolute;
    inset-block: 0;
    inset-inline-start: 0;
    background: var(--teal);
    border-radius: 999px;
    transition: width 0.25s linear, background 0.3s;
  }
  .urgent .bar {
    background: var(--danger);
  }
  .urgent span {
    animation: pulse 1s infinite;
  }
  span {
    position: relative;
    font-weight: 800;
    color: #fff;
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.5);
  }
  @keyframes pulse {
    50% { transform: scale(1.15); }
  }
</style>
