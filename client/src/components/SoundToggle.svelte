<!-- Small floating mute/unmute button, always visible. -->
<script>
  import { t } from "../i18n/ar.js";
  import { sound, toggleSound } from "../lib/sounds.svelte.js";
</script>

<button class="toggle" onclick={toggleSound} aria-label={sound.enabled ? t.sound.off : t.sound.on}>
  {sound.enabled ? "🔊" : "🔇"}
</button>

<style>
  .toggle {
    position: absolute;
    top: max(10px, env(safe-area-inset-top));
    left: 10px;
    z-index: 50;
    width: 44px;
    height: 44px;
    border-radius: 50%;
    border: none;
    background: rgba(0, 0, 0, 0.3);
    font-size: 1.3rem;
    cursor: pointer;
  }
</style>
