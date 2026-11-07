const sharp = require("sharp");
const FONT = "Arial, DejaVu Sans, Helvetica, sans-serif", INK = "#1F2A24", MUTED = "#5C6B63", GRID = "#E3E8E4";
const D = "#1B4332", A = "#2A8C5C", B = "#D98A00", TINT = "#EAF4ED", SK = "#D5DBD6";
const t = (x, y, s, o = {}) => `<text x="${x}" y="${y}" font-family="${FONT}" font-size="${o.size || 26}" font-weight="${o.bold ? "bold" : "normal"}" fill="${o.fill || INK}" text-anchor="${o.anchor || "start"}">${s}</text>`;
const save = (name, w, h, body) => sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><rect width="${w}" height="${h}" fill="#fff"/>${body}</svg>`)).png().toFile(`fig/${name}.png`);
const arrow = (x1, y, x2) => `<line x1="${x1}" y1="${y}" x2="${x2 - 16}" y2="${y}" stroke="${MUTED}" stroke-width="4"/><polygon points="${x2},${y} ${x2 - 18},${y - 10} ${x2 - 18},${y + 10}" fill="${MUTED}"/>`;

// 1. Arquitetura do sistema
(() => {
  const W = 1500, H = 640, bw = 400, bh = 150, xs = [60, 550, 1040], ys = [70, 380];
  const boxes = [
    ["Câmeras da esteira", "já instaladas na cooperativa", "exist"], ["Preparo de imagens", "padronização e inventário", "done"], ["Modelo de ML", "classificação do plástico", "done"],
    ["Worker de ingestão", "Python + Docker Compose", "done"], ["MongoDB + InfluxDB", "detalhe e série temporal", "done"], ["Dashboard", "visão dos gestores", "plan"],
  ];
  let s = "";
  boxes.forEach(([a, b, k], i) => {
    const x = xs[i % 3], y = ys[Math.floor(i / 3)], cx = x + bw / 2;
    if (k === "done") s += `<rect x="${x}" y="${y}" width="${bw}" height="${bh}" rx="16" fill="${D}"/>`;
    if (k === "exist") s += `<rect x="${x}" y="${y}" width="${bw}" height="${bh}" rx="16" fill="${TINT}" stroke="#74C69D" stroke-width="3"/>`;
    if (k === "plan") s += `<rect x="${x}" y="${y}" width="${bw}" height="${bh}" rx="16" fill="#fff" stroke="${D}" stroke-width="3" stroke-dasharray="12 9"/>`;
    s += t(cx, y + 66, a, { bold: true, size: 34, anchor: "middle", fill: k === "done" ? "#fff" : D }) + t(cx, y + 108, b, { size: 24, anchor: "middle", fill: k === "done" ? "#fff" : D });
  });
  [0, 1].forEach((r) => [0, 1].forEach((c) => (s += arrow(xs[c] + bw, ys[r] + bh / 2, xs[c + 1] - 4))));
  const vx = xs[2] + bw / 2, mid = 300;
  s += `<polyline points="${vx},${ys[0] + bh} ${vx},${mid} ${xs[0] + bw / 2},${mid} ${xs[0] + bw / 2},${ys[1] - 22}" fill="none" stroke="${MUTED}" stroke-width="4"/><polygon points="${xs[0] + bw / 2},${ys[1] - 4} ${xs[0] + bw / 2 - 10},${ys[1] - 22} ${xs[0] + bw / 2 + 10},${ys[1] - 22}" fill="${MUTED}"/>`;
  const lg = [["done", "Concluído"], ["plan", "Previsto"], ["exist", "Já existente"]];
  lg.forEach(([k, l], i) => {
    const x = 60 + i * 340, y = 580;
    s += k === "done" ? `<rect x="${x}" y="${y}" width="36" height="36" rx="7" fill="${D}"/>` : k === "plan" ? `<rect x="${x}" y="${y}" width="36" height="36" rx="7" fill="#fff" stroke="${D}" stroke-width="3" stroke-dasharray="6 4"/>` : `<rect x="${x}" y="${y}" width="36" height="36" rx="7" fill="${TINT}" stroke="#74C69D" stroke-width="3"/>`;
    s += t(x + 50, y + 27, l, { size: 25 });
  });
  return save("arquitetura", W, H, s);
})();

// 2. Preparo das imagens
(() => {
  const W = 1500, H = 420, bw = 260, bh = 190, y = 70, gap = (W - 120 - 5 * bw) / 4;
  const steps = [["Imagem original", "tamanhos variados", "#fff"], ["Redimensionar", "224 x 224 pixels", TINT], ["Normalizar", "cores ÷ 255 → 0 a 1", TINT], ["X.npy", "(544, 224, 224, 3)", D], ["y.npy + CSV", "rótulos e inventário", D]];
  let s = "";
  steps.forEach(([a, b, c], i) => {
    const x = 60 + i * (bw + gap), dark = c === D;
    s += `<rect x="${x}" y="${y}" width="${bw}" height="${bh}" rx="16" fill="${c}" stroke="${dark ? D : "#74C69D"}" stroke-width="3"/>`;
    s += t(x + bw / 2, y + 85, a, { bold: true, size: 25, anchor: "middle", fill: dark ? "#fff" : D });
    s += t(x + bw / 2, y + 128, b, { size: 22, anchor: "middle", fill: dark ? "#fff" : MUTED });
    if (i < 4) s += arrow(x + bw + 6, y + bh / 2, x + bw + gap - 6);
  });
  s += t(60, 340, "544 imagens  ·  float32  ·  ordem de X e y casada pelo inventário (inventario.csv)", { size: 24, fill: MUTED });
  return save("preparo", W, H, s);
})();

// 3. Modelo de dados
(() => {
  const W = 1500, H = 640;
  let s = "";
  const card = (x, title, sub, rows, note) => {
    let r = `<rect x="${x}" y="40" width="640" height="520" rx="18" fill="#fff" stroke="${D}" stroke-width="3"/>`;
    r += `<rect x="${x}" y="40" width="640" height="100" rx="18" fill="${D}"/><rect x="${x}" y="110" width="640" height="30" fill="${D}"/>`;
    r += t(x + 30, 92, title, { bold: true, size: 34, fill: "#fff" }) + t(x + 30, 127, sub, { size: 22, fill: "#CFE8D9" });
    rows.forEach(([k, v], i) => { const yy = 195 + i * 52; r += t(x + 30, yy, k, { bold: true, size: 25, fill: D }) + t(x + 260, yy, v, { size: 24, fill: INK }); if (i) r += `<line x1="${x + 30}" y1="${yy - 34}" x2="${x + 610}" y2="${yy - 34}" stroke="${GRID}" stroke-width="2"/>`; });
    r += t(x + 30, 535, note, { size: 22, fill: MUTED });
    return r;
  };
  s += card(60, "MongoDB", "um documento por imagem processada", [["arquivo", "nome da imagem (chave)"], ["classe", "tipo de material"], ["rótulo", "código numérico da classe"], ["shape", "formato do array"], ["tamanho", "tamanho do arquivo"], ["data", "momento do processamento"]], "Responde: o que foi processado, e como.");
  s += card(800, "InfluxDB", "série temporal de contagens", [["tempo", "instante do registro"], ["classe", "tipo de material (tag)"], ["contagem", "nº de itens (valor)"]], "Responde: quanto de cada material, e quando.");
  s += `<rect x="845" y="370" width="550" height="110" rx="12" fill="${TINT}"/>` + t(870, 412, "Ex.: itens de PET por hora, por turno", { size: 23, fill: D }) + t(870, 450, "ou por dia, somados direto no banco", { size: 23, fill: D });
  s += arrow(700, 300, 800);
  s += t(750, 280, "worker", { size: 20, fill: MUTED, anchor: "middle" });
  return save("dados", W, H, s);
})();

// 5. Linha do tempo
(() => {
  const W = 1500, H = 520, y = 260, x0 = 120, x1 = W - 120;
  const ev = [["Formação", "da equipe", "done"], ["Preparo", "das imagens", "done"], ["Bancos e", "ingestão", "done"], ["Modelo", "de ML", "done"], ["Visita", "06/10", "done"], ["Relatório", "out/2026", "now"], ["Visita e coleta", "dez/2026", "plan"], ["Modelo com", "imagens reais", "plan"], ["Integração", "às câmeras", "plan"], ["Dashboard", "dos gestores", "plan"]];
  const step = (x1 - x0) / (ev.length - 1);
  const nowX = x0 + step * 5;
  let s = `<line x1="${x0}" y1="${y}" x2="${nowX}" y2="${y}" stroke="${D}" stroke-width="6"/><line x1="${nowX}" y1="${y}" x2="${x1}" y2="${y}" stroke="${D}" stroke-width="4" stroke-dasharray="12 10"/>`;
  ev.forEach(([a, b, k], i) => {
    const x = x0 + step * i, up = i % 2 === 0, ty = up ? y - 110 : y + 70;
    s += `<line x1="${x}" y1="${up ? y - 60 : y + 22}" x2="${x}" y2="${up ? y - 22 : y + 30}" stroke="${GRID}" stroke-width="2"/>`;
    s += k === "plan" ? `<circle cx="${x}" cy="${y}" r="16" fill="#fff" stroke="${D}" stroke-width="4"/>` : k === "now" ? `<circle cx="${x}" cy="${y}" r="20" fill="${B}" stroke="#fff" stroke-width="4"/>` : `<circle cx="${x}" cy="${y}" r="16" fill="${D}" stroke="#fff" stroke-width="3"/>`;
    s += t(x, ty, a, { bold: true, size: 23, anchor: "middle", fill: k === "plan" ? MUTED : INK }) + t(x, ty + 32, b, { size: 21, anchor: "middle", fill: MUTED });
  });
  const lg = [[D, "Concluído", "f"], [B, "Momento atual", "f"], [D, "Próximas etapas", "o"]];
  lg.forEach(([c, l, k], i) => { const x = 90 + i * 330; s += k === "o" ? `<circle cx="${x + 12}" cy="470" r="11" fill="#fff" stroke="${c}" stroke-width="4"/>` : `<circle cx="${x + 12}" cy="470" r="13" fill="${c}"/>`; s += t(x + 36, 478, l, { size: 23 }); });
  return save("timeline", W, H, s);
})();

