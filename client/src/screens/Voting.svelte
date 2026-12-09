<!-- Voting phase: pick which anonymous link is the real one. -->
<script>
  import BigButton from "../components/BigButton.svelte";
  import RoundHeader from "../components/RoundHeader.svelte";
  import WaitingFor from "../components/WaitingFor.svelte";
  import { t } from "../i18n/ar.js";
  import { game, castVote } from "../lib/game.svelte.js";

  const r = $derived(game.room.round);
  const canVote = $derived(r.voterIds.includes(game.playerId));
  const isTeller = $derived(r.tellerId === game.playerId);
  const myVote = $derived(r.me?.vote);
  const waiting = $derived(r.voterIds.filter((id) => !r.votedIds.includes(id)));

  let selected = $state(null);
</script>

<RoundHeader />

<main class="stack section">
  <h2>{isTeller ? t.voting.tellerWatch : t.voting.question}</h2>

  <ul class="links">
    {#each r.links as link, i (link.id)}
      {@const mine = link.id === r.me?.linkId}
      <li style="animation-delay: {i * 0.08}s">
        <button
          class="link-card"
          class:mine
          class:selected={(myVote ?? selected) === link.id}
          disabled={!canVote || mine || !!myVote}
          onclick={() => (selected = link.id)}
        >
          {#if mine}<span class="tag">{t.voting.yourLink}</span>{/if}
          {link.text}
        </button>
      </li>
    {/each}
  </ul>

  {#if canVote}
    {#if myVote}
      <p class="voted">{t.voting.voted}</p>
    {:else}
      <BigButton color="teal" disabled={!selected || game.busy || game.room.paused} onclick={() => castVote(selected)}>
        {selected ? t.voting.confirm : t.voting.pick}
      </BigButton>
    {/if}
  {/if}

  <WaitingFor ids={waiting} label={t.voting.progress(r.votedIds.length, r.voterIds.length)} />
</main>

<style>
  .section {
    margin-top: 16px;
  }
  h2 {
    font-size: 1.2rem;
    text-align: center;
  }
  .links {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  li {
    animation: pop-in 0.35s ease-out both;
  }
  .link-card {
    width: 100%;
    text-align: start;
    font: inherit;
    font-size: 1.1rem;
    font-weight: 700;
    color: var(--text);
    background: var(--card);
    border: 3px solid transparent;
    border-radius: 18px;
    padding: 14px 16px;
    min-height: 60px;
    cursor: pointer;
    box-shadow: 0 5px 0 rgba(0, 0, 0, 0.2);
    transition: border-color 0.15s, transform 0.1s;
  }
  .link-card:disabled {
    cursor: default;
  }
  .link-card.selected {
    border-color: var(--teal);
    background: var(--card-2);
    transform: scale(1.02);
  }
  .link-card.mine {
    opacity: 0.6;
    border-style: dashed;
    border-color: var(--muted);
  }
  .tag {
    display: inline-block;
    font-size: 0.8rem;
    background: var(--muted);
    color: #2b1b4a;
    border-radius: 999px;
    padding: 0 10px;
    margin-inline-end: 8px;
  }
  .voted {
    text-align: center;
    font-weight: 800;
    color: var(--teal);
    margin: 0;
  }
</style>
