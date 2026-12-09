// Solo mode (play against the bot): only needs a flag to switch screens.
// The game itself lives in screens/Solo.svelte and runs fully in the browser.
export const solo = $state({ active: false });

export const startSolo = () => (solo.active = true);
export const quitSolo = () => (solo.active = false);
