<!-- A number that counts up from `from` to `to` after `delay` ms. -->
<script>
  let { from = 0, to, delay = 0, duration = 800 } = $props();
  let shown = $state(from);

  $effect(() => {
    let frame;
    const start = performance.now() + delay;
    const step = (now) => {
      const k = Math.min(1, Math.max(0, (now - start) / duration));
      shown = Math.round(from + (to - from) * k);
      if (k < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  });
</script>

{shown}
