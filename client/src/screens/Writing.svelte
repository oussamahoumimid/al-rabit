<!-- Writing phase: the Truth Teller writes the real link, others write fakes. -->
<script>
  import BigButton from "../components/BigButton.svelte";
  import RoundHeader from "../components/RoundHeader.svelte";
  import WaitingFor from "../components/WaitingFor.svelte";
  import { t } from "../i18n/ar.js";
  import { game, submitLink, swapWords } from "../lib/game.svelte.js";

  const room = $derived(game.room);
  const r = $derived(room.round);
  const isTeller = $derived(r.tellerId === game.playerId);
  const inRound = $derived(r.participants.includes(game.playerId));
  const mySubmission = $derived(r.me?.submission);
  const waiting = $derived(r.participants.filter((id) => !r.submittedIds.includes(id)));

  let text = $state("");
  let editing = $state(false);

  const length = $derived(text.trim().length);
  const valid = $derived(length >= room.linkMinLen && length <= room.linkMaxLen);
  const showForm = $derived(!mySubmission || editing);

  async function send() {
    const res = await submitLink(text);
    if (res.ok) editing = false;
  }

  function edit() {
    text = mySubmission;
    editing = true;
  }
</script>

<RoundHeader />

<main class="stack section">
  {#if !inRound}
    <p class="card hint">{t.round.spectator}</p>
  {:else if showForm}
    <div class="card stack" class:truth={isTeller}>
      <p class="hint">{isTeller ? t.writing.tellerHint : t.writing.fakerHint}</p>
      {#if isTeller && r.number === 1}
        <p class="tip">{t.writing.firstRoundTip}</p>
      {/if}
      <textarea
        rows="3"
        maxlength={room.linkMaxLen}
        placeholder={t.writing.placeholder}
        bind:value={text}
      ></textarea>
      <div class="counter" class:bad={length > 0 && !valid}>{length}/{room.linkMaxLen}</div>
      <BigButton color={isTeller ? "yellow" : "pink"} disabled={!valid || game.busy || room.paused} onclick={send}>
        {t.writing.send}
      </BigButton>
      {#if isTeller && !r.swapped}
        <BigButton color="ghost" disabled={game.busy || room.paused} onclick={swapWords}>{t.writing.swap}</BigButton>
      {/if}
    </div>
  {:else}
    <div class="card stack sent">
      <strong>{t.writing.sent}</strong>
      <p class="my-link">«{mySubmission}»</p>
      <BigButton color="ghost" onclick={edit}>{t.writing.edit}</BigButton>
    </div>
  {/if}

  <WaitingFor ids={waiting} label={t.writing.progress(r.submittedIds.length, r.participants.length)} />
</main>

<style>
  .section {
    margin-top: 16px;
  }
  .hint {
    margin: 0;
    font-weight: 700;
  }
  .tip {
    margin: 0;
    font-size: 0.95rem;
    color: var(--muted);
    background: var(--bg-deep);
    border-radius: 12px;
    padding: 8px 12px;
  }
  .truth {
    border: 3px solid var(--yellow);
  }
  textarea {
    width: 100%;
    font: inherit;
    font-size: 1.15rem;
    color: var(--text);
    background: var(--bg-deep);
    border: 3px solid var(--card-2);
    border-radius: 16px;
    padding: 12px 14px;
    outline: none;
    resize: none;
  }
  textarea:focus {
    border-color: var(--yellow);
  }
  .counter {
    text-align: left;
    font-size: 0.85rem;
    color: var(--muted);
    margin-top: -8px;
  }
  .counter.bad {
    color: var(--danger);
  }
  .sent {
    text-align: center;
    border: 3px solid var(--teal);
  }
  .sent strong {
    color: var(--teal);
    font-size: 1.3rem;
  }
  .my-link {
    margin: 0;
    font-size: 1.15rem;
  }
</style>
