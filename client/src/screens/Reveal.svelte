<!-- Reveal: the true link, who wrote each link, who voted for what, points. -->
<script>
  import BigButton from "../components/BigButton.svelte";
  import CountUp from "../components/CountUp.svelte";
  import ScoreBar from "../components/ScoreBar.svelte";
  import { play, vibrate } from "../lib/sounds.svelte.js";
  import RoundHeader from "../components/RoundHeader.svelte";
  import { t } from "../i18n/ar.js";
  import { game, nextRound } from "../lib/game.svelte.js";

  const room = $derived(game.room);
  const r = $derived(room.round);
  const isHost = $derived(room.hostId === game.playerId);
  const isLast = $derived(r.number >= r.total);
  const byId = $derived(Object.fromEntries(room.players.map((p) => [p.id, p])));

  // Staged reveal: fakes first (least votes first), the true link last.
  const links = $derived(
    [...r.links].sort((a, b) => a.isTrue - b.isTrue || a.voterIds.length - b.voterIds.length),
  );
  // Timeline (seconds). Starts after the drum roll.
  const START = 1.2;
  const STEP = 0.9;
  const delayOf = (i) => START + i * STEP;
  const truthAt = $derived(delayOf(links.length - 1));
  const pointsAt = $derived(truthAt + 1.2);
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

  $effect(() => {
    if (reduced) return;
    const id = setTimeout(() => {
      play("truth");
      vibrate(60);
    }, truthAt * 1000);
    return () => clearTimeout(id);
  });
  const gains = $derived(
    Object.entries(r.points)
      .filter(([id]) => byId[id])
      .map(([id, pts]) => ({ player: byId[id], pts }))
      .sort((a, b) => b.pts - a.pts),
  );
  const ranking = $derived([...room.players].sort((a, b) => b.score - a.score));
</script>

<RoundHeader showTeller={false} />

<main class="stack section">
  <h2 class="title">{t.reveal.title}</h2>

  <ul class="links">
    {#each links as link, i (link.id)}
      <li class="card link" class:truth={link.isTrue} style="--c: {link.authorColor}; --d: {reduced ? 0 : delayOf(i)}s">
        {#if link.isTrue}<div class="badge">{t.reveal.trueLink}</div>{/if}
        <p class="text">«{link.text}»</p>
        <div class="meta">
          <span class="author">{t.reveal.by(link.authorName)}</span>
          <span class="count">
            {link.isTrue ? t.reveal.found(link.voterIds.length) : t.reveal.fooled(link.voterIds.length)}
          </span>
        </div>
        {#if link.score != null}
          <div class="closeness"><ScoreBar score={link.score} delay={reduced ? 0 : delayOf(i) + 0.3} /></div>
        {/if}
        {#if link.voterIds.length}
          <div class="voters">
            {#each link.voterIds as vid, j (vid)}
              <span class="voter" style="--v: {byId[vid]?.color ?? '#999'}; --vd: {reduced ? 0 : delayOf(i) + 0.4 + j * 0.12}s">{byId[vid]?.name ?? "؟"}</span>
            {/each}
          </div>
        {/if}
      </li>
    {/each}
  </ul>

  <section class="card stack later" style="--d: {reduced ? 0 : pointsAt}s">
    <h3>{t.reveal.roundPoints}</h3>
    <ul class="scores">
      {#each gains as g (g.player.id)}
        <li style="--c: {g.player.color}">
          <span class="dot"></span>
          <span class="name">{g.player.name}</span>
          <b dir="ltr" class:zero={g.pts === 0}>+{g.pts}</b>
        </li>
      {/each}
    </ul>
  </section>

  <section class="card stack later" style="--d: {reduced ? 0 : pointsAt + 0.3}s">
    <h3>{t.reveal.scoreboard}</h3>
    <ul class="scores">
      {#each ranking as p, i (p.id)}
        <li style="--c: {p.color}">
          <span class="rank">{i + 1}</span>
          <span class="dot"></span>
          <span class="name">{p.name}</span>
          <b><CountUp from={p.score - (r.points[p.id] ?? 0)} to={p.score} delay={reduced ? 0 : (pointsAt + 0.6) * 1000} /></b>
        </li>
      {/each}
    </ul>
  </section>

  {#if isHost}
    <BigButton color="yellow" disabled={game.busy || room.paused} onclick={nextRound}>
      {isLast ? t.reveal.final : t.reveal.next}
    </BigButton>
  {:else}
    <p class="waiting">{t.reveal.waitingHost}</p>
  {/if}
</main>

<style>
  .section {
    margin-top: 16px;
  }
  .title {
    text-align: center;
    font-family: var(--font-display);
    color: var(--yellow);
    font-size: 1.8rem;
  }
  h3 {
    font-size: 1.05rem;
    color: var(--muted);
  }
  .links {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .link {
    border-inline-start: 8px solid var(--c);
    animation: flip-in 0.6s ease-out var(--d) both;
  }
  .later {
    animation: pop-in 0.5s ease-out var(--d) both;
  }
  .truth {
    background: linear-gradient(135deg, #5a4210, #3a2763 70%);
    border: 3px solid var(--yellow);
    animation:
      flip-in 0.6s ease-out var(--d) both,
      glow 1.6s ease-in-out calc(var(--d) + 0.6s) infinite alternate;
  }
  @keyframes glow {
    from { box-shadow: 0 0 12px rgba(255, 210, 63, 0.3); }
    to { box-shadow: 0 0 32px rgba(255, 210, 63, 0.7); }
  }
  .badge {
    display: inline-block;
    background: var(--yellow);
    color: #2b1b4a;
    font-weight: 800;
    border-radius: 999px;
    padding: 2px 12px;
    margin-bottom: 6px;
  }
  .text {
    margin: 0 0 8px;
    font-size: 1.15rem;
    font-weight: 700;
  }
  .meta {
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 6px;
    font-size: 0.9rem;
    font-weight: 700;
  }
  .author {
    color: var(--c);
  }
  .count {
    color: var(--muted);
  }
  .closeness {
    margin-top: 8px;
  }
  .voters {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 8px;
  }
  .voter {
    background: var(--v);
    color: #2b1b4a;
    border-radius: 999px;
    padding: 0 10px;
    font-size: 0.85rem;
    font-weight: 800;
    animation: pop-in 0.35s ease-out var(--vd) both;
  }
  .scores {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .scores li {
    display: flex;
    align-items: center;
    gap: 10px;
    font-weight: 700;
  }
  .rank {
    width: 1.5em;
    color: var(--muted);
  }
  .dot {
    width: 14px;
    height: 14px;
    border-radius: 50%;
    background: var(--c);
  }
  .name {
    flex: 1;
  }
  .scores b {
    color: var(--teal);
    font-size: 1.15rem;
  }
  .scores b.zero {
    color: var(--muted);
  }
  .waiting {
    text-align: center;
    color: var(--muted);
    font-weight: 700;
    margin: 0;
  }
  @keyframes flip-in {
    from { transform: scaleY(0.1); opacity: 0; }
    60% { transform: scaleY(1.06); opacity: 1; }
    to { transform: scaleY(1); opacity: 1; }
  }
</style>
