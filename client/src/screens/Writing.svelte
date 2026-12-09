<!-- Writing phase: pick a ready-made link (or type one).
     The Truth Teller picks a real link, the others pick fakes to fool everyone.
     The closeness percentages appear only after choosing. -->
<script>
  import BigButton from "../components/BigButton.svelte";
  import RoundHeader from "../components/RoundHeader.svelte";
  import ScoreBar from "../components/ScoreBar.svelte";
  import WaitingFor from "../components/WaitingFor.svelte";
  import { t } from "../i18n/ar.js";
  import { game, chooseLink, submitLink, swapWords } from "../lib/game.svelte.js";

  const room = $derived(game.room);
  const r = $derived(room.round);
  const isTeller = $derived(r.tellerId === game.playerId);
  const inRound = $derived(r.participants.includes(game.playerId));
  const me = $derived(r.me ?? {});
  const options = $derived(me.options ?? []);
  const mySubmission = $derived(me.submission);
  const waiting = $derived(r.participants.filter((id) => !r.submittedIds.includes(id)));

  let selected = $state(null);
  let typing = $state(false);
  let text = $state("");
  let editing = $state(false);

  const length = $derived(text.trim().length);
  const valid = $derived(length >= room.linkMinLen && length <= room.linkMaxLen);
  const writeMode = $derived(typing || options.length === 0);
  const showForm = $derived(!mySubmission || editing);
  const sortedOptions = $derived([...options].sort((a, b) => (b.score ?? 0) - (a.score ?? 0)));

  async function confirmChoice() {
    if (selected) await chooseLink(selected);
  }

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
  {:else if showForm && !writeMode}
    <div class="card stack" class:truth={isTeller}>
      <p class="hint">{isTeller ? t.writing.tellerPick : t.writing.fakerPick}</p>
      <div class="options" role="radiogroup">
        {#each options as o (o.id)}
          <button
            class="option"
            class:selected={selected === o.id}
            role="radio"
            aria-checked={selected === o.id}
            disabled={game.busy || room.paused}
            onclick={() => (selected = o.id)}
          >
            «{o.text}»
          </button>
        {/each}
      </div>
      <BigButton
        color={isTeller ? "yellow" : "pink"}
        disabled={!selected || game.busy || room.paused}
        onclick={confirmChoice}
      >
        {selected ? t.writing.confirm : t.writing.pickHint}
      </BigButton>
      <div class="row">
        <button class="link-btn" onclick={() => (typing = true)}>{t.writing.orWrite}</button>
        {#if isTeller && !r.swapped}
          <button class="link-btn" disabled={game.busy || room.paused} onclick={swapWords}>{t.writing.swap}</button>
        {/if}
      </div>
    </div>
  {:else if showForm}
    <div class="card stack" class:truth={isTeller}>
      <p class="hint">{isTeller ? t.writing.tellerHint : t.writing.fakerHint}</p>
      {#if isTeller && r.number === 1}
        <p class="tip">{t.writing.firstRoundTip}</p>
      {/if}
      <textarea rows="3" maxlength={room.linkMaxLen} placeholder={t.writing.placeholder} bind:value={text}></textarea>
      <div class="counter" class:bad={length > 0 && !valid}>{length}/{room.linkMaxLen}</div>
      <BigButton color={isTeller ? "yellow" : "pink"} disabled={!valid || game.busy || room.paused} onclick={send}>
        {t.writing.send}
      </BigButton>
      {#if options.length && !editing}
        <button class="link-btn" onclick={() => (typing = false)}>{t.writing.backToChoices}</button>
      {/if}
      {#if isTeller && !r.swapped && options.length === 0}
        <BigButton color="ghost" disabled={game.busy || room.paused} onclick={swapWords}>{t.writing.swap}</BigButton>
      {/if}
    </div>
  {:else}
    <div class="card stack sent">
      <strong>{t.writing.sent}</strong>
      <p class="my-link">«{mySubmission}»</p>
      {#if me.chose}
        <p class="close-title">{t.writing.howClose}</p>
        <ul class="scores">
          {#each sortedOptions as o, i (o.id)}
            <li class:mine={o.text === mySubmission}>
              <span>«{o.text}» {#if o.text === mySubmission}<em>← {t.writing.yourChoice}</em>{/if}</span>
              <ScoreBar score={o.score} delay={i * 0.15} />
            </li>
          {/each}
        </ul>
      {:else}
        <BigButton color="ghost" onclick={edit}>{t.writing.edit}</BigButton>
      {/if}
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
  .options {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .option {
    font: inherit;
    font-size: 1.08rem;
    font-weight: 700;
    text-align: start;
    color: var(--text);
    background: var(--bg-deep);
    border: 3px solid var(--card-2);
    border-radius: 16px;
    padding: 12px 14px;
    cursor: pointer;
    transition: transform 0.1s, border-color 0.15s;
  }
  .option:active {
    transform: scale(0.98);
  }
  .option.selected {
    border-color: var(--yellow);
    background: #4a3670;
  }
  .row {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 8px;
  }
  .link-btn {
    font: inherit;
    font-weight: 700;
    font-size: 0.95rem;
    color: var(--muted);
    background: none;
    border: none;
    padding: 6px 0;
    cursor: pointer;
    text-decoration: underline;
  }
  .link-btn:disabled {
    opacity: 0.5;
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
  .close-title {
    margin: 4px 0 0;
    color: var(--muted);
    font-weight: 700;
    text-align: start;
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
    font-size: 0.95rem;
    opacity: 0.8;
  }
  .scores li.mine {
    opacity: 1;
    font-weight: 800;
  }
  em {
    font-style: normal;
    color: var(--yellow);
  }
</style>
