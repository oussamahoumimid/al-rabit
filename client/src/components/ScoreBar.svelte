<!-- Closeness of a link to the best answer: a filled bar + percentage. -->
<script>
  let { score, delay = 0 } = $props();
  const color = $derived(score >= 80 ? "var(--teal)" : score >= 60 ? "var(--yellow)" : score >= 40 ? "var(--orange)" : "var(--pink)");
</script>

<div class="score" style="--w: {score}%; --c: {color}; --d: {delay}s">
  <div class="track"><div class="fill"></div></div>
  <b dir="ltr">{score}%</b>
</div>

<style>
  .score {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .track {
    flex: 1;
    height: 10px;
    border-radius: 999px;
    background: var(--bg-deep);
    overflow: hidden;
  }
  .fill {
    height: 100%;
    width: var(--w);
    background: var(--c);
    border-radius: 999px;
    animation: grow 0.8s ease-out var(--d) both;
  }
  b {
    min-width: 3.2em;
    text-align: left;
    color: var(--c);
    font-size: 0.95rem;
  }
  @keyframes grow {
    from { width: 0; }
  }
</style>
