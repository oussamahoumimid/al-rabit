<!-- Large, candy-like touch button. color: yellow | pink | teal | ghost -->
<script>
  let { color = "yellow", disabled = false, onclick, children } = $props();
</script>

<button class="big {color}" {disabled} {onclick}>
  {@render children()}
</button>

<style>
  .big {
    width: 100%;
    min-height: 60px;
    border: none;
    border-radius: 18px;
    font: inherit;
    font-size: 1.25rem;
    font-weight: 800;
    color: #2b1b4a;
    cursor: pointer;
    box-shadow: 0 6px 0 rgba(0, 0, 0, 0.28);
    transition: transform 0.08s, box-shadow 0.08s, opacity 0.2s;
  }
  .big:active:not(:disabled) {
    transform: translateY(4px);
    box-shadow: 0 2px 0 rgba(0, 0, 0, 0.28);
  }
  .big:disabled {
    opacity: 0.45;
    cursor: not-allowed;
  }
  .yellow { background: var(--yellow); }
  .pink { background: var(--pink); }
  .teal { background: var(--teal); }
  .ghost {
    background: transparent;
    color: var(--muted);
    box-shadow: none;
    border: 2px solid var(--card-2);
    min-height: 52px;
    font-size: 1.05rem;
  }
</style>
