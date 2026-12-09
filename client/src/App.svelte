<!-- Root component: picks the screen from the current game state. -->
<script>
  import { t, errorText } from "./i18n/ar.js";
  import { game, clearError } from "./lib/game.svelte.js";
  import Home from "./screens/Home.svelte";
  import Lobby from "./screens/Lobby.svelte";
  import Playing from "./screens/Playing.svelte";

  const inRoom = $derived(game.room && game.playerId);
</script>

{#if !game.connected}
  <div class="offline-banner">{t.connection.offline}</div>
{/if}

{#if game.error}
  <button class="error toast" onclick={clearError}>{errorText(game.error)}</button>
{/if}

{#if !inRoom}
  <Home />
{:else if game.room.phase === "lobby"}
  <Lobby />
{:else}
  <Playing />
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
