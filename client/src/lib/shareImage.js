// Draws the final leaderboard on a canvas and returns it as a PNG File,
// ready for navigator.share({ files }). Returns null if anything fails.

const W = 1080;
const H = 1350;
const MEDALS = ["🥇", "🥈", "🥉"];

export async function resultImage({ title, winnerLine, ranked, footer, url }) {
  try {
    await Promise.all([
      document.fonts.load('64px "Lalezar"'),
      document.fonts.load('800 40px "Tajawal"'),
    ]);
    const canvas = document.createElement("canvas");
    canvas.width = W;
    canvas.height = H;
    const ctx = canvas.getContext("2d");
    ctx.direction = "rtl";
    ctx.textBaseline = "middle";

    const bg = ctx.createLinearGradient(0, 0, W, H);
    bg.addColorStop(0, "#3A2763");
    bg.addColorStop(1, "#1E1236");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, W, H);

    const logo = await loadImage("/favicon.svg");
    if (logo) ctx.drawImage(logo, W / 2 - 70, 50, 140, 140);

    ctx.textAlign = "center";
    ctx.fillStyle = "#FFD23F";
    ctx.font = '96px "Lalezar"';
    ctx.fillText(title, W / 2, 260);
    ctx.fillStyle = "#FFFFFF";
    ctx.font = '800 44px "Tajawal"';
    ctx.fillText(winnerLine, W / 2, 350);

    const rows = ranked.slice(0, 8);
    const rowH = 100;
    let y = Math.max(430, (430 + H - 160 - rows.length * rowH) / 2);
    for (const p of rows) {
      roundRect(ctx, 90, y, W - 180, rowH - 16, 28);
      ctx.fillStyle = p.rank === 1 ? "rgba(255,210,63,0.22)" : "rgba(255,255,255,0.08)";
      ctx.fill();
      ctx.fillStyle = p.color;
      roundRect(ctx, W - 110, y, 20, rowH - 16, 10);
      ctx.fill();

      const mid = y + (rowH - 16) / 2;
      ctx.textAlign = "right";
      ctx.font = '800 50px "Tajawal"';
      ctx.fillStyle = "#FFFFFF";
      ctx.fillText(`${MEDALS[p.rank - 1] ?? p.rank + "."}  ${p.name}`, W - 140, mid);
      ctx.textAlign = "left";
      ctx.fillStyle = "#3EE6C1";
      ctx.fillText(String(p.score), 140, mid);
      y += rowH;
    }

    ctx.textAlign = "center";
    ctx.fillStyle = "#B9A8E0";
    ctx.font = '700 38px "Tajawal"';
    ctx.fillText(`${footer} ${url.replace(/^https?:\/\//, "")}`, W / 2, H - 70);

    const blob = await new Promise((res) => canvas.toBlob(res, "image/png"));
    return blob ? new File([blob], "al-rabit-result.png", { type: "image/png" }) : null;
  } catch {
    return null;
  }
}

function loadImage(src) {
  return new Promise((resolve) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => resolve(null);
    img.src = src;
  });
}

function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}
