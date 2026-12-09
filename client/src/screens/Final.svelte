<!-- Final leaderboard with shared ranks for ties and a "share result" button. -->
<script>
  import BigButton from "../components/BigButton.svelte";
  import Confetti from "../components/Confetti.svelte";
  import { resultImage } from "../lib/shareImage.js";
  import { t } from "../i18n/ar.js";
  import { game, leaveRoom, playAgain } from "../lib/game.svelte.js";

  const room = $derived(game.room);
  const isHost = $derived(room.hostId === game.playerId);
  const medals = ["🥇", "🥈", "🥉"];

  // Players with the same score share the same rank (1, 1, 3...).
  const ranked = $derived.by(() => {
    const sorted = [...room.players].sort((a, b) => b.score - a.score);
    return sorted.map((p) => ({ ...p, rank: sorted.findIndex((q) => q.score === p.score) + 1 }));
  });
  const winners = $derived(ranked.filter((p) => p.rank === 1).map((p) => p.name).join(" و "));

  let copied = $state(false);

  async function share() {
    const lines = ranked.map((p) => `${medals[p.rank - 1] ?? `${p.rank}.`} ${p.name}: ${p.score}`).join("\n");
    const text = t.final.shareText(lines);
    const url = location.origin;
    // Best: share a picture of the leaderboard (works on most phones).
    const file = await resultImage({
      title: t.appName,
      winnerLine: t.final.winner(winners),
      ranked,
      footer: t.final.imageFooter,
      url,
    });
    if (file && navigator.canShare?.({ files: [file] })) {
      try {
        await navigator.share({ files: [file], text: `${text} ${url}` });
        return;
      } catch (e) {
        if (e?.name === "AbortError") return;
      }
    }
    if (navigator.share) {
      try {
        await navigator.share({ title: t.appName, text, url });
        return;
      } catch {
        /* cancelled: fall back to copying */
      }
    }
    await navigator.clipboard?.writeText(`${text} ${url}`);
    copied = true;
    setTimeout(() => (copied = false), 2000);
  }
</script>

<Confetti />

<main class="stack">
  <h1>{t.final.title}</h1>
  <p class="winner">{t.final.winner(winners)}</p>

  <ol class="board">
    {#each ranked as p, i (p.id)}
      <li class="card" class:first={p.rank === 1} style="--c: {p.color}; animation-delay: {(ranked.length - i) * 0.25}s">
        <span class="medal">{medals[p.rank - 1] ?? p.rank}</span>
        <span class="name">{p.name}</span>
        <b>{t.final.points(p.score)}</b>
      </li>
    {/each}
  </ol>

  <BigButton color="pink" onclick={share}>{copied ? t.final.copied : t.final.share}</BigButton>
  {#if isHost}
    <BigButton color="teal" disabled={game.busy} onclick={playAgain}>{t.final.playAgain}</BigButton>
  {:else}
    <p class="waiting">{t.final.waitingHost}</p>
  {/if}
  <BigButton color="ghost" onclick={leaveRoom}>{t.lobby.leave}</BigButton>
</main>

<style>
  h1 {
    text-align: center;
    font-family: var(--font-display);
    color: var(--yellow);
    font-size: 2.2rem;
    margin-top: 12px;
  }
  .winner {
    text-align: center;
    font-weight: 800;
    font-size: 1.2rem;
    margin: 0;
  }
  .board {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .board li {
    display: flex;
    align-items: center;
    gap: 12px;
    border-inline-start: 8px solid var(--c);
    animation: pop-in 0.5s ease-out both;
  }
  .first {
    border: 3px solid var(--yellow);
    box-shadow: 0 0 24px rgba(255, 210, 63, 0.4);
    transform: scale(1.03);
  }
  .medal {
    font-size: 1.8rem;
    width: 1.6em;
    text-align: center;
    font-weight: 800;
  }
  .name {
    flex: 1;
    font-weight: 800;
    font-size: 1.15rem;
  }
  b {
    color: var(--teal);
  }
  .waiting {
    text-align: center;
    color: var(--muted);
    font-weight: 700;
    margin: 0;
  }
</style>
