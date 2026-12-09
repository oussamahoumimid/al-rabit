<!-- Placeholder shown after the host starts. Replaced by the real rounds in M2. -->
<script>
  import BigButton from "../components/BigButton.svelte";
  import { t } from "../i18n/ar.js";
  import { leaveRoom } from "../lib/game.svelte.js";
</script>

<div class="center stack">
  <h1>{t.playing.title}</h1>
  <p>{t.playing.soon}</p>
  <BigButton color="ghost" onclick={leaveRoom}>{t.lobby.leave}</BigButton>
</div>

<style>
  .center {
    margin: auto 0;
    text-align: center;
  }
  h1 {
    font-family: var(--font-display);
    color: var(--yellow);
    font-size: 2.2rem;
  }
  p {
    color: var(--muted);
  }
</style>
