<!-- Solo mode: the bot suggests links for two words; pick the best one.
     Each link has a hidden closeness score (0-100), shown after picking. -->
<script>
  import BigButton from "../components/BigButton.svelte";
  import Confetti from "../components/Confetti.svelte";
  import ScoreBar from "../components/ScoreBar.svelte";
  import { t } from "../i18n/ar.js";
  import { quitSolo } from "../lib/solo.svelte.js";
  import { play, vibrate } from "../lib/sounds.svelte.js";

  let rounds = $state([]);
  let index = $state(0);
  let selected = $state(null); // index of the selected option
  let picked = $state(null); // index of the confirmed option
  let total = $state(0);
  let status = $state("loading"); // loading | error | playing | done

  const round = $derived(rounds[index]);
  const maxScore = $derived(rounds.length * 10);
  const sorted = $derived(round ? round.options.map((o, i) => ({ ...o, i })).sort((a, b) => b.score - a.score) : []);
  const gained = $derived(picked == null ? 0 : Math.round(round.options[picked].score / 10));
  const pct = $derived(maxScore ? Math.round((total / maxScore) * 100) : 0);

  async function load() {
    status = "loading";
    try {
      const res = await fetch("/api/solo");
      if (!res.ok) throw new Error();
      const data = await res.json();
      if (!data.rounds?.length) throw new Error();
      rounds = data.rounds;
      index = 0;
      total = 0;
      selected = picked = null;
      status = "playing";
    } catch {
      status = "error";
    }
  }
  load();

  function confirm() {
    if (selected == null) return;
    picked = selected;
    const score = round.options[picked].score;
    total += Math.round(score / 10);
    if (score === 100) {
      play("truth");
      vibrate(60);
    } else play("send");
  }

  function next() {
    if (index + 1 >= rounds.length) {
      status = "done";
      play("win");
      vibrate([100, 60, 100, 60, 200]);
      return;
    }
    index += 1;
    selected = picked = null;
    play("phase");
  }

  async function share() {
    const text = t.solo.shareText(total, maxScore);
    const url = location.origin;
    try {
      if (navigator.share) return await navigator.share({ title: t.appName, text, url });
    } catch {
      return;
    }
    await navigator.clipboard?.writeText(`${text} ${url}`);
  }
</script>

{#if status === "loading"}
  <p class="center muted">{t.solo.loading}</p>
{:else if status === "error"}
  <main class="stack">
    <p class="error">{t.solo.loadError}</p>
    <BigButton color="yellow" onclick={load}>{t.solo.retry}</BigButton>
    <BigButton color="ghost" onclick={quitSolo}>{t.solo.home}</BigButton>
  </main>
{:else if status === "playing"}
  {#key index}
    <header class="stack">
      <div class="top">
        <span class="muted">{t.solo.round(index + 1, rounds.length)} · <span class="level {round.level}">{t.round.levels[round.level]}</span></span>
        <b class="total" dir="ltr">⭐ {total}</b>
      </div>
      <div class="words">
        <span class="word a">{round.words[0]}</span>
        <span class="link">🔗</span>
        <span class="word b">{round.words[1]}</span>
      </div>
    </header>

    <main class="stack section">
      {#if picked == null}
        <div class="card stack">
          <p class="hint">{t.solo.botSays}</p>
          <div class="options" role="radiogroup">
            {#each round.options as o, i (o.text)}
              <button class="option" class:selected={selected === i} role="radio" aria-checked={selected === i} onclick={() => (selected = i)}>
                «{o.text}»
              </button>
            {/each}
          </div>
          <BigButton color="yellow" disabled={selected == null} onclick={confirm}>
            {selected == null ? t.solo.pick : t.solo.confirm}
          </BigButton>
        </div>
      {:else}
        <div class="card stack result">
          <strong class="verdict">{t.solo.verdict(round.options[picked].score)}</strong>
          <span class="gained">{t.solo.gained(gained)}</span>
          <ul class="scores">
            {#each sorted as o, k (o.text)}
              <li class:mine={o.i === picked} class:best={k === 0}>
                <span>{k === 0 ? "🎯 " : ""}«{o.text}»</span>
                <ScoreBar score={o.score} delay={k * 0.12} />
              </li>
            {/each}
          </ul>
        </div>
        <BigButton color="pink" onclick={next}>{index + 1 >= rounds.length ? t.solo.finish : t.solo.next}</BigButton>
      {/if}
      <button class="quit" onclick={quitSolo}>{t.solo.quit}</button>
    </main>
  {/key}
{:else}
  {#if pct >= 55}<Confetti />{/if}
  <main class="stack done">
    <h1>{t.solo.resultTitle}</h1>
    <div class="card stack center">
      <span class="big" dir="ltr">{total} / {maxScore}</span>
      <ScoreBar score={pct} />
      <strong class="rating">{t.solo.rating(pct)}</strong>
    </div>
    <BigButton color="pink" onclick={share}>{t.final.share}</BigButton>
    <BigButton color="teal" onclick={load}>{t.solo.again}</BigButton>
    <BigButton color="ghost" onclick={quitSolo}>{t.solo.home}</BigButton>
  </main>
{/if}

<style>
  .section {
    margin-top: 16px;
  }
  .center {
    text-align: center;
  }
  .muted {
    color: var(--muted);
    font-weight: 800;
  }
  .top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    padding-inline-end: 52px; /* room for the sound button */
  }
  .total {
    color: var(--yellow);
    font-size: 1.2rem;
  }
  .level.easy { color: var(--teal); }
  .level.medium { color: var(--yellow); }
  .level.hard { color: var(--danger); }
  .words {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
    flex-wrap: wrap;
    margin: 6px 0;
  }
  .word {
    font-family: var(--font-display);
    font-size: 2rem;
    padding: 6px 18px;
    border-radius: 18px;
    color: #2b1b4a;
    box-shadow: 0 5px 0 rgba(0, 0, 0, 0.25);
    animation: pop-in 0.4s ease-out both;
  }
  .a { background: var(--yellow); transform: rotate(-2deg); }
  .b { background: var(--pink); transform: rotate(2deg); animation-delay: 0.1s; }
  .link { font-size: 1.6rem; }
  .hint {
    margin: 0;
    font-weight: 700;
  }
  .options {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .option {
    font: inherit;
    font-size: 1.05rem;
    font-weight: 700;
    text-align: start;
    color: var(--text);
    background: var(--bg-deep);
    border: 3px solid var(--card-2);
    border-radius: 16px;
    padding: 12px 14px;
    cursor: pointer;
  }
  .option.selected {
    border-color: var(--yellow);
    background: #4a3670;
  }
  .result {
    text-align: center;
    animation: pop-in 0.4s ease-out both;
  }
  .verdict {
    font-size: 1.35rem;
    color: var(--yellow);
  }
  .gained {
    color: var(--teal);
    font-weight: 800;
    font-size: 1.1rem;
  }
  .scores {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 10px;
    text-align: start;
  }
  .scores li {
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding: 8px 10px;
    border-radius: 12px;
    font-size: 0.95rem;
  }
  .scores li.mine {
    background: #4a3670;
    border: 2px solid var(--yellow);
    font-weight: 800;
  }
  .scores li.best:not(.mine) {
    border: 2px dashed var(--teal);
  }
  .quit {
    font: inherit;
    color: var(--muted);
    background: none;
    border: none;
    text-decoration: underline;
    cursor: pointer;
    align-self: center;
  }
  h1 {
    text-align: center;
    font-family: var(--font-display);
    color: var(--yellow);
    font-size: 2.2rem;
    margin-top: 12px;
  }
  .big {
    font-family: var(--font-display);
    font-size: 3rem;
    color: var(--yellow);
  }
  .rating {
    font-size: 1.3rem;
  }
  .error {
    text-align: center;
  }
</style>
