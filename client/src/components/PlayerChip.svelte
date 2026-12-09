<!-- One player row in the lobby: color dot, name, badges. -->
<script>
  import { t } from "../i18n/ar.js";

  let { player, isHost = false, isMe = false } = $props();
</script>

<li class="chip" class:offline={!player.connected} style="--c: {player.color}">
  <span class="dot">{player.name.charAt(0)}</span>
  <span class="name">{player.name}</span>
  {#if isMe}<span class="badge me">{t.lobby.you}</span>{/if}
  {#if isHost}<span class="badge host" title={t.lobby.host}>👑</span>{/if}
  {#if !player.connected}<span class="badge off">{t.lobby.offline}</span>{/if}
</li>

<style>
  .chip {
    display: flex;
    align-items: center;
    gap: 10px;
    background: var(--card-2);
    border-radius: 16px;
    padding: 8px 10px;
    border-inline-start: 6px solid var(--c);
    animation: pop-in 0.3s ease-out;
    transition: opacity 0.3s;
  }
  .offline {
    opacity: 0.5;
  }
  .dot {
    width: 38px;
    height: 38px;
    flex: none;
    border-radius: 50%;
    background: var(--c);
    color: #2b1b4a;
    display: grid;
    place-items: center;
    font-weight: 800;
    font-size: 1.2rem;
  }
  .name {
    font-weight: 700;
    flex: 1;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .badge {
    font-size: 0.8rem;
    font-weight: 700;
    border-radius: 999px;
    padding: 2px 10px;
  }
  .me { background: var(--teal); color: #2b1b4a; }
  .host { font-size: 1.2rem; padding: 0; }
  .off { background: rgba(255, 255, 255, 0.12); color: var(--muted); }
</style>
