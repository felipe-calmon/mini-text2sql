// Mini Text-to-SQL — interface (sem bibliotecas externas).

const $ = (sel) => document.querySelector(sel);

function esc(v) {
  return String(v ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

async function api(caminho, opcoes = {}) {
  const r = await fetch(caminho, {
    headers: { "Content-Type": "application/json" },
    ...opcoes,
  });
  const corpo = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(corpo.detail || `Erro ${r.status}`);
  return corpo;
}

// ---------------- Abas ----------------
document.querySelectorAll(".aba").forEach((b) =>
  b.addEventListener("click", () => {
    document.querySelectorAll(".aba").forEach((x) => x.classList.toggle("ativa", x === b));
    document.querySelectorAll(".painel").forEach((p) => (p.hidden = p.id !== `aba-${b.dataset.aba}`));
    if (b.dataset.aba === "especificacao") carregarDocs();
  })
);

// ---------------- Status ----------------
let MODO = "simulado";
api("/api/status").then((s) => {
  MODO = s.modo;
  const p = $("#status");
  if (s.modo === "gemini" || s.modo === "claude") {
    p.textContent = `LLM: ${s.modo === "gemini" ? "Gemini" : "Claude"} (${s.modelo})`;
    p.className = "pilula claude";
  } else {
    p.textContent = "Modo simulado";
    p.className = "pilula simulado";
    $("#faixa-simulado").hidden = false;
  }
});

// ---------------- Esquema ----------------
api("/api/esquema").then((tabelas) => {
  $("#esquema").innerHTML = tabelas.map((t) => `
    <details>
      <summary>${esc(t.tabela)} <span class="discreto">· ${t.linhas.toLocaleString("pt-BR")} linhas</span></summary>
      <ul>${t.colunas.map((c) => `<li>${esc(c.nome)}${c.pk ? " (chave)" : ""}</li>`).join("")}</ul>
    </details>`).join("");
});

// ---------------- Exemplos ----------------
const IDS_EXEMPLO = [1, 6, 11, 12, 14, 16, 19];
let GABARITO = [];
api("/api/gabarito").then((itens) => {
  GABARITO = itens;
  $("#exemplos").innerHTML = itens
    .filter((i) => IDS_EXEMPLO.includes(i.id))
    .map((i) => `<button type="button" class="chip" data-p="${esc(i.pergunta)}">${esc(i.pergunta)}</button>`)
    .join("");
  document.querySelectorAll(".chip").forEach((c) =>
    c.addEventListener("click", () => { $("#pergunta").value = c.dataset.p; contar(); perguntar(c.dataset.p); })
  );
});

// ---------------- Perguntar ----------------
const campo = $("#pergunta");
function contar() { $("#contador").textContent = `${campo.value.length}/500`; }
campo.addEventListener("input", contar);
campo.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("#form-pergunta").requestSubmit(); }
});
$("#form-pergunta").addEventListener("submit", (e) => {
  e.preventDefault();
  perguntar(campo.value);
});

async function perguntar(texto) {
  texto = texto.trim();
  const caixa = $("#resposta");
  caixa.hidden = false;
  if (!texto) {
    caixa.innerHTML = `<p class="alerta">Digite uma pergunta antes de enviar.</p>`;
    return;
  }
  const botao = $("#botao-perguntar");
  botao.disabled = true;
  caixa.innerHTML = `<p class="carregando">Gerando a consulta…</p>`;
  try {
    const r = await api("/api/perguntar", { method: "POST", body: JSON.stringify({ pergunta: texto }) });
    mostrarResposta(texto, r);
  } catch (erro) {
    caixa.innerHTML = `<p class="alerta erro">${esc(erro.message)}</p>`;
  } finally {
    botao.disabled = false;
  }
}

const ROTULOS = {
  sql: "consulta gerada", recusa: "recusado", esclarecimento: "precisa de esclarecimento",
  bloqueado: "bloqueado pela validação", erro: "erro",
};

function mostrarResposta(pergunta, r) {
  let html = `<span class="selo ${esc(r.tipo)}">${esc(ROTULOS[r.tipo] || r.tipo)}</span>`;
  if (r.explicacao) html += `<p class="explicacao">${esc(r.explicacao)}</p>`;

  if (r.tipo === "bloqueado") {
    html += `<p class="alerta erro">${esc(r.erro)}</p><p class="discreto">SQL que o modelo tentou gerar (não foi executado):</p>`;
  } else if (r.tipo === "erro") {
    html += `<p class="alerta erro">${esc(r.erro)}</p>`;
  }
  if (r.sql) html += `<pre class="sql">${esc(r.sql)}</pre>`;

  if (r.tipo === "esclarecimento") {
    html += `
      <p class="alerta">${esc(r.pergunta_esclarecimento || "Pode detalhar a pergunta?")}</p>
      <form class="esclarecer" id="form-esclarecer">
        <input id="resposta-esclarecer" placeholder="Sua resposta ao esclarecimento" autocomplete="off">
        <button type="submit" class="botao-secundario">Responder</button>
      </form>`;
  }

  if (r.tipo === "sql") {
    if (r.truncado) html += `<p class="alerta">Mostrando só as primeiras 500 linhas.</p>`;
    html += `<p class="discreto">${r.linhas.length} linha(s)</p>`;
    html += tabelaHTML(r.colunas, r.linhas);
    html += graficoHTML(r.colunas, r.linhas);
  }

  const caixa = $("#resposta");
  caixa.innerHTML = html;

  const form = $("#form-esclarecer");
  if (form) {
    $("#resposta-esclarecer").focus();
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const complemento = $("#resposta-esclarecer").value.trim();
      if (!complemento) return;
      const nova = `${pergunta} (esclarecimento: ${complemento})`;
      campo.value = nova.slice(0, 500);
      contar();
      perguntar(campo.value);
    });
  }
}

function ehNumero(v) { return typeof v === "number"; }

function formatar(v) {
  if (v === null || v === undefined) return "—";
  if (ehNumero(v)) return v.toLocaleString("pt-BR", { maximumFractionDigits: 2 });
  return v;
}

function tabelaHTML(colunas, linhas) {
  if (!linhas.length) return `<p class="discreto">A consulta não retornou linhas.</p>`;
  const cab = colunas.map((c) => `<th>${esc(c)}</th>`).join("");
  const corpo = linhas.map((l) =>
    `<tr>${l.map((v) => `<td class="${ehNumero(v) ? "num" : ""}">${esc(formatar(v))}</td>`).join("")}</tr>`
  ).join("");
  return `<div class="tabela-rolagem"><table class="tabela"><thead><tr>${cab}</tr></thead><tbody>${corpo}</tbody></table></div>`;
}

// Gráfico de barras quando há 1 coluna de texto + 1 numérica e até 25 linhas (RF-009).
function graficoHTML(colunas, linhas) {
  if (colunas.length !== 2 || linhas.length < 2 || linhas.length > 25) return "";
  const iTexto = linhas.every((l) => !ehNumero(l[0])) ? 0 : linhas.every((l) => !ehNumero(l[1])) ? 1 : -1;
  const iNum = 1 - iTexto;
  if (iTexto < 0 || !linhas.every((l) => ehNumero(l[iNum]))) return "";

  const max = Math.max(...linhas.map((l) => l[iNum]), 0) || 1;
  const larguraRotulo = 170, larguraBarra = 420, alturaLinha = 24, topo = 6;
  const altura = topo + linhas.length * alturaLinha + 6;
  const barras = linhas.map((l, i) => {
    const y = topo + i * alturaLinha;
    const w = Math.max(2, (l[iNum] / max) * larguraBarra);
    const nome = String(l[iTexto] ?? "—");
    const curto = nome.length > 24 ? nome.slice(0, 23) + "…" : nome;
    return `<text x="${larguraRotulo - 8}" y="${y + 15}" text-anchor="end">${esc(curto)}</text>
      <rect class="barra" x="${larguraRotulo}" y="${y + 3}" width="${w}" height="16" rx="3"></rect>
      <text class="valor" x="${larguraRotulo + w + 6}" y="${y + 15}">${esc(formatar(l[iNum]))}</text>`;
  }).join("");
  return `<div class="grafico"><p class="discreto">${esc(colunas[iNum])} por ${esc(colunas[iTexto])}</p>
    <svg viewBox="0 0 ${larguraRotulo + larguraBarra + 80} ${altura}" role="img"
      aria-label="Gráfico de barras de ${esc(colunas[iNum])}">${barras}</svg></div>`;
}

// ---------------- Avaliação ----------------
const NOMES_CATEGORIA = { simples: "Simples", filtro: "Filtro", juncao: "Junção", adversarial: "Adversarial" };

$("#botao-avaliar").addEventListener("click", async () => {
  const botao = $("#botao-avaliar");
  botao.disabled = true;
  $("#aviso-avaliacao").hidden = MODO !== "simulado";
  const corpo = $("#tabela-avaliacao tbody");
  corpo.innerHTML = GABARITO.map((i) => `
    <tr id="aval-${i.id}">
      <td>${i.id}</td><td>${esc(NOMES_CATEGORIA[i.categoria])}</td><td>${esc(i.pergunta)}</td>
      <td>${esc(i.esperado)}</td><td class="carregando">aguardando</td><td></td>
    </tr>`).join("");

  const resultados = [];
  for (const item of GABARITO) {
    const linha = $(`#aval-${item.id}`);
    linha.cells[4].textContent = "rodando…";
    try {
      const r = await api(`/api/avaliar/${item.id}`, { method: "POST" });
      resultados.push(r);
      linha.cells[4].className = "";
      linha.cells[4].innerHTML = `${esc(ROTULOS[r.tipo_obtido] || r.tipo_obtido)}${r.sql_gerado ? `<br><code>${esc(r.sql_gerado)}</code>` : ""}`;
      linha.cells[5].innerHTML = `<span class="${r.acertou ? "ok" : "falha"}">${r.acertou ? "acertou" : "errou"}</span><br><span class="discreto">${esc(r.detalhe)}</span>`;
    } catch (erro) {
      resultados.push({ categoria: item.categoria, acertou: false });
      linha.cells[4].textContent = "falhou";
      linha.cells[5].innerHTML = `<span class="falha">erro</span><br><span class="discreto">${esc(erro.message)}</span>`;
    }
    mostrarResumo(resultados);
    // Cota gratuita do Gemini: espaça as chamadas para não passar do limite por minuto.
    if (MODO === "gemini" && item !== GABARITO[GABARITO.length - 1]) {
      const proxima = $(`#aval-${GABARITO[GABARITO.indexOf(item) + 1].id}`);
      if (proxima) proxima.cells[4].textContent = "aguardando a cota gratuita…";
      await new Promise((ok) => setTimeout(ok, 6000));
    }
  }
  botao.disabled = false;
});

function mostrarResumo(resultados) {
  const caixa = $("#resumo");
  caixa.hidden = false;
  const taxa = (lista) => lista.length ? Math.round(100 * lista.filter((r) => r.acertou).length / lista.length) : 0;
  const cartao = (rotulo, lista) =>
    `<div class="numero"><div class="valor">${taxa(lista)}%</div><div class="rot">${esc(rotulo)} · ${lista.filter((r) => r.acertou).length}/${lista.length}</div></div>`;
  let html = cartao("Total", resultados);
  for (const [chave, nome] of Object.entries(NOMES_CATEGORIA)) {
    html += cartao(nome, resultados.filter((r) => r.categoria === chave));
  }
  caixa.innerHTML = html;
}

// ---------------- Especificação ----------------
let DOCS = null;
async function carregarDocs() {
  if (!DOCS) DOCS = await api("/api/especificacao");
  const ativa = document.querySelector(".subaba.ativa").dataset.doc;
  $("#documento").innerHTML = markdown(DOCS[ativa]);
}
document.querySelectorAll(".subaba").forEach((b) =>
  b.addEventListener("click", () => {
    document.querySelectorAll(".subaba").forEach((x) => x.classList.toggle("ativa", x === b));
    carregarDocs();
  })
);

// Conversor de Markdown simples (títulos, listas, tabelas, código, negrito, links).
function markdown(texto) {
  const linhas = texto.replace(/<!--[\s\S]*?-->/g, "").split("\n");
  let html = "", lista = null, emCodigo = false, codigo = [], tabela = [], paragrafo = [];

  const inline = (t) => esc(t)
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/\*([^*]+)\*/g, "<em>$1</em>")
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, "$1");
  const fecharParagrafo = () => { if (paragrafo.length) { html += `<p>${inline(paragrafo.join(" "))}</p>`; paragrafo = []; } };
  const fecharLista = () => { fecharParagrafo(); if (lista) { html += `</${lista}>`; lista = null; } };
  const fecharTabela = () => {
    if (!tabela.length) return;
    const celulas = (l) => l.replace(/\\\|/g, "\u0001").replace(/^\||\|$/g, "").split("|")
      .map((c) => c.replace(/\u0001/g, "|").trim());
    const [cab, , ...resto] = tabela;
    html += `<table><thead><tr>${celulas(cab).map((c) => `<th>${inline(c)}</th>`).join("")}</tr></thead><tbody>` +
      resto.map((l) => `<tr>${celulas(l).map((c) => `<td>${inline(c)}</td>`).join("")}</tr>`).join("") + "</tbody></table>";
    tabela = [];
  };

  for (const linha of linhas) {
    if (linha.startsWith("```")) {
      if (emCodigo) { html += `<pre>${esc(codigo.join("\n"))}</pre>`; codigo = []; }
      else { fecharLista(); fecharTabela(); }
      emCodigo = !emCodigo;
      continue;
    }
    if (emCodigo) { codigo.push(linha); continue; }
    if (/^\s*\|/.test(linha)) { fecharLista(); tabela.push(linha.trim()); continue; }
    fecharTabela();
    if (/^---\s*$/.test(linha)) { fecharLista(); continue; }
    const t = linha.match(/^(#{1,4})\s+(.*)/);
    if (t) { fecharLista(); html += `<h${t[1].length}>${inline(t[2])}</h${t[1].length}>`; continue; }
    const item = linha.match(/^\s*(?:[-*]|\d+\.)\s+(.*)/);
    if (item) {
      const tipo = /^\s*\d+\./.test(linha) ? "ol" : "ul";
      if (lista !== tipo) { fecharLista(); html += `<${tipo}>`; lista = tipo; }
      const conteudo = item[1].replace(/^\[x\]\s*/i, "☑ ").replace(/^\[ \]\s*/, "☐ ");
      html += `<li>${inline(conteudo)}</li>`;
      continue;
    }
    if (!linha.trim()) { fecharLista(); continue; }
    if (/^description:/.test(linha)) continue;
    if (lista && /^\s{2,}\S/.test(linha)) { html = html.replace(/<\/li>$/, " " + inline(linha.trim()) + "</li>"); continue; }
    if (lista) { html += `</${lista}>`; lista = null; }
    paragrafo.push(linha.trim());
  }
  fecharLista(); fecharTabela();
  return html;
}
