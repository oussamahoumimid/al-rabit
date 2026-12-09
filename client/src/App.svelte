<!-- Root component: picks the screen from the current game phase. -->
<script>
  import { t, errorText } from "./i18n/ar.js";
  import { game, clearError } from "./lib/game.svelte.js";
  import Final from "./screens/Final.svelte";
  import Home from "./screens/Home.svelte";
  import PausedBanner from "./components/PausedBanner.svelte";
  import SoundToggle from "./components/SoundToggle.svelte";
  import { play, vibrate } from "./lib/sounds.svelte.js";
  import Lobby from "./screens/Lobby.svelte";
  import Reveal from "./screens/Reveal.svelte";
  import Solo from "./screens/Solo.svelte";
  import { solo } from "./lib/solo.svelte.js";
  import Voting from "./screens/Voting.svelte";
  import Writing from "./screens/Writing.svelte";

  const inRoom = $derived(game.room && game.playerId);
  const phase = $derived(game.room?.phase);
  // Changes when a new round starts (or a round restarts with new words),
  // so each round's screen starts fresh.
  const roundKey = $derived(game.room?.round ? `${game.room.round.number}-${game.room.round.words.join("|")}` : "");

  // Sound + vibration cues when the phase changes or someone joins the lobby.
  let lastPhase = null;
  let lastCount = 0;
  $effect(() => {
    const p = inRoom ? phase : null;
    if (p !== lastPhase && lastPhase !== null) {
      if (p === "writing" || p === "voting") {
        play("phase");
        vibrate(80);
      } else if (p === "reveal") play("drumroll");
      else if (p === "final") {
        play("win");
        vibrate([100, 60, 100, 60, 200]);
      }
    }
    lastPhase = p;
  });
  $effect(() => {
    const n = inRoom && phase === "lobby" ? game.room.players.length : 0;
    if (n > lastCount && lastCount > 0) play("join");
    lastCount = n;
  });
</script>

<SoundToggle />

{#if !game.connected}
  <div class="offline-banner">{t.connection.offline}</div>
{/if}

{#if game.error}
  <button class="error toast" onclick={clearError}>{errorText(game.error)}</button>
{/if}

{#if !inRoom && solo.active}
  <Solo />
{:else if !inRoom}
  <Home />
{:else if phase === "lobby"}
  <Lobby />
{:else if phase === "final"}
  <Final />
{:else}
  {#if game.room.paused}
    <PausedBanner />
  {/if}
  {#key roundKey}
    {#if phase === "writing"}
      <Writing />
    {:else if phase === "voting"}
      <Voting />
    {:else if phase === "reveal"}
      <Reveal />
    {/if}
  {/key}
{/if}

<style>
  .offline-banner {
    background: var(--orange);
    color: #2b1b4a;
    font-weight: 800;
    text-align: center;
    border-radius: 14px;
    padding: 8px;
    margin-bottom: 10px;
  }
  .toast {
    font: inherit;
    font-weight: 700;
    width: 100%;
    margin-bottom: 10px;
    cursor: pointer;
    text-align: center;
  }
</style>
