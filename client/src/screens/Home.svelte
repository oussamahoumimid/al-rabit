<!-- Start screen: pick a nickname, then create a room or join one by code. -->
<script>
  import BigButton from "../components/BigButton.svelte";
  import { t } from "../i18n/ar.js";
  import { game, createRoom, joinRoom, savedName } from "../lib/game.svelte.js";
  import { startSolo } from "../lib/solo.svelte.js";

  // An invite link looks like https://.../?room=4827
  const invitedCode = new URLSearchParams(location.search).get("room") ?? "";

  let name = $state(savedName());
  let code = $state(invitedCode.replace(/\D/g, "").slice(0, 4));

  const nameOk = $derived(name.trim().length >= 2);
  const codeOk = $derived(/^\d{4}$/.test(code));

  function onCodeInput(e) {
    // Keep digits only (also converts Arabic-Indic digits ٠-٩ to 0-9).
    code = e.target.value
      .replace(/[٠-٩]/g, (d) => "٠١٢٣٤٥٦٧٨٩".indexOf(d))
      .replace(/\D/g, "")
      .slice(0, 4);
    e.target.value = code;
  }
</script>

<header class="hero">
  <img src="/favicon.svg" alt="" class="logo" />
  <h1>{t.appName}</h1>
  <p>{t.tagline}</p>
</header>

<main class="stack">
  <div class="card stack">
    <div>
      <label for="name">{t.home.nameLabel}</label>
      <input id="name" maxlength="15" autocomplete="nickname" placeholder={t.home.namePlaceholder} bind:value={name} />
    </div>

    {#if !invitedCode}
      <BigButton color="yellow" disabled={!nameOk || game.busy || !game.connected} onclick={() => createRoom(name)}>
        {t.home.createRoom}
      </BigButton>
      <div class="or"><span>{t.home.or}</span></div>
    {/if}

    <div>
      <label for="code">{t.home.codeLabel}</label>
      <input
        id="code"
        class="code"
        inputmode="numeric"
        autocomplete="off"
        placeholder={t.home.codePlaceholder}
        value={code}
        oninput={onCodeInput}
      />
    </div>
    <BigButton color="pink" disabled={!nameOk || !codeOk || game.busy || !game.connected} onclick={() => joinRoom(code, name)}>
      {t.home.joinRoom}
    </BigButton>
  </div>
  {#if !invitedCode}
    <BigButton color="teal" onclick={startSolo}>{t.solo.start}</BigButton>
  {/if}
</main>

<style>
  .hero {
    text-align: center;
    margin: 24px 0 28px;
  }
  .logo {
    width: 84px;
    height: 84px;
    animation: pop-in 0.5s ease-out;
  }
  h1 {
    font-family: var(--font-display);
    font-size: 2.6rem;
    color: var(--yellow);
    text-shadow: 0 4px 0 rgba(0, 0, 0, 0.3);
  }
  .hero p {
    margin: 4px 0 0;
    color: var(--muted);
    font-weight: 700;
  }
  .code {
    direction: ltr;
    text-align: center;
    font-size: 1.8rem;
    letter-spacing: 0.4em;
    font-weight: 800;
  }
  .or {
    display: flex;
    align-items: center;
    gap: 12px;
    color: var(--muted);
    font-weight: 700;
  }
  .or::before,
  .or::after {
    content: "";
    flex: 1;
    height: 2px;
    background: var(--card-2);
  }
</style>
