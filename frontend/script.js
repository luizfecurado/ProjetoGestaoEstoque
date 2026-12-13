const $ = (s) => document.querySelector(s)
const api = location.pathname.startsWith("/painel/") ? "" : "/api"
const money = (n) =>
  n.toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
const esc = (s) =>
  String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
const sum = (rows, fn) => rows.reduce((n, r) => n + fn(r), 0)
const button = (action, id, label, cls = "") =>
  `<button type="button" class="${cls}" data-action="${action}" data-id="${id}">${label}</button>`
const badge = (n) =>
  `<span class="badge ${n === 0 ? "empty" : n < 10 ? "warn" : ""}">${n === 0 ? "Esgotado" : n < 10 ? "Repor" : "Normal"}</span>`
const date = (s) => new Date(/(Z|[+-]\d\d:\d\d)$/.test(s) ? s : s + "Z")
let products = [],
  orders = [],
  filtered = [],
  page = 0,
  sales = false,
  save,
  loaded = false

async function request(url, method = "GET", body) {
  const res = await fetch(api + url, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })
  if (res.status === 204) return
  const data = await res.json()
  if (!res.ok)
    throw Error(
      typeof data.detail === "string"
        ? data.detail
        : "Confira os campos e as quantidades.",
    )
  return data
}
async function all(url) {
  const rows = []
  while (true) {
    const batch = await request(url + "?limit=100&skip=" + rows.length)
    rows.push(...batch)
    if (batch.length < 100) return rows
  }
}
async function load(message = "") {
  try {
    ;[products, orders] = await Promise.all([
      all("/produtos/"),
      all("/pedidos/"),
    ])
    loaded = true
    $("#notice").className = ""
    $("#notice").textContent = message
    render()
  } catch (error) {
    $("#notice").className = "error"
    $("#notice").textContent =
      "Não foi possível carregar os dados. Recarregue a página para tentar novamente."
  }
}
function dashboard() {
  const low = products
    .filter((p) => p.quantidade_estoque < 10)
    .sort((a, b) => a.quantidade_estoque - b.quantidade_estoque)
  const stats = [
    [
      "Valor em estoque",
      money(sum(products, (p) => p.preco * p.quantidade_estoque)),
    ],
    ["Unidades em estoque", sum(products, (p) => p.quantidade_estoque)],
    ["Pedidos registrados", orders.length],
    ["Produtos a repor", low.length],
  ]
  $("#cards").innerHTML = stats
    .map(([label, n]) => `<div class="metric"><p>${label}</p><b>${n}</b></div>`)
    .join("")
  $("#alerts").innerHTML =
    low
      .slice(0, 4)
      .map((p) =>
        button(
          "edit",
          p.id,
          `<span>${esc(p.nome)}</span>${p.quantidade_estoque} un. ${badge(p.quantidade_estoque)}`,
          "stock",
        ),
      )
      .join("") || '<p class="blank">Nenhuma reposição pendente.</p>'
  const n = Number($("#days").value)
  const days = Array.from({ length: n }, (_, i) => {
    const d = new Date()
    d.setDate(d.getDate() - n + 1 + i)
    return { label: d.toLocaleDateString("pt-BR"), value: 0 }
  })
  const groups = new Map(days.map((d) => [d.label, d]))
  for (const order of orders) {
    const group = groups.get(date(order.dataPedido).toLocaleDateString("pt-BR"))
    if (group) group.value += order.valorTotalPedido
  }
  $("#sum").textContent = money(sum(days, (d) => d.value))
  const max = Math.max(0.01, ...days.map((d) => d.value))
  $("#chart").innerHTML = days
    .map(
      ({ label, value }, i) => `
    <div class="bar" tabindex="0" aria-label="${label}, ${money(value)}">
      <i style="height:${value ? Math.max(2, (value / max) * 95) : 0}%"></i>
      <small>${(n - 1 - i) % Math.ceil(n / 7) === 0 ? label.slice(0, 5) : ""}</small>
      <span>${label.slice(0, 5)} · ${money(value)}</span>
    </div>`,
    )
    .join("")
}
function render() {
  const section =
    location.hash === "#pedidos"
      ? "pedidos"
      : location.hash === "#produtos"
        ? "produtos"
        : "inicio"
  sales = section === "pedidos"
  const home = section === "inicio"
  document
    .querySelectorAll("#tabs a")
    .forEach((a) => a.classList.toggle("active", a.hash === "#" + section))
  $("h1").textContent = $("#tabs .active").textContent
  $("#sub").textContent = home
    ? "Acompanhe os saldos e as vendas da operação."
    : sales
      ? "Consulte pedidos ou altere os itens de uma venda."
      : "Atualize preços e quantidades disponíveis."
  $("#title").textContent = sales
    ? "Histórico de pedidos"
    : "Catálogo de produtos"
  $("#overview").hidden = !home
  $("#filter").hidden = sales
  $("#search").placeholder = sales
    ? "Buscar cliente ou pedido"
    : "Nome ou código"
  $("#sell").disabled =
    !loaded || !products.some((p) => p.quantidade_estoque > 0)
  $("#add").disabled = !loaded
  if (home) dashboard()
  table()
}
function table() {
  const term = $("#search").value.trim().toLowerCase()
  const filter = $("#filter").value
  filtered = (sales ? orders : products).filter((r) => {
    const n = r.quantidade_estoque
    const match =
      sales ||
      !filter ||
      (filter === "low" ? n < 10 : filter === "zero" ? n === 0 : n >= 10)
    return (
      match &&
      (
        "#" +
        r.id +
        " " +
        (sales ? r.cliente : r.nome + " " + (r.descricao || ""))
      )
        .toLowerCase()
        .includes(term)
    )
  })
  page = Math.min(page, Math.max(0, Math.ceil(filtered.length / 10) - 1))
  const labels = sales
    ? ["Pedido", "Cliente", "Data", "Unidades", "Total", "Ações"]
    : ["Produto", "Preço", "Unidades", "Situação", "Ações"]
  $("thead").innerHTML =
    "<tr>" + labels.map((t) => "<th>" + t + "</th>").join("") + "</tr>"
  $("tbody").innerHTML =
    filtered
      .slice(page * 10, page * 10 + 10)
      .map((r) => {
        const cells = sales
          ? [
              "#" + r.id,
              esc(r.cliente),
              date(r.dataPedido).toLocaleDateString("pt-BR"),
              sum(r.itens, (i) => i.quantidade),
              money(r.valorTotalPedido),
            ]
          : [
              `<b>${esc(r.nome)}</b><small>#${r.id} ${esc(r.descricao)}</small>`,
              money(r.preco),
              r.quantidade_estoque,
              badge(r.quantidade_estoque),
            ]
        cells.push(
          (sales ? button("view", r.id, "Detalhes") : "") +
            button(sales ? "order" : "edit", r.id, "Editar") +
            button(
              sales ? "cancelOrder" : "remove",
              r.id,
              sales ? "Cancelar" : "Excluir",
              "danger",
            ),
        )
        return (
          "<tr>" + cells.map((c) => "<td>" + c + "</td>").join("") + "</tr>"
        )
      })
      .join("") ||
    `<tr><td colspan="${labels.length}"><div class="blank">${!products.length ? "Cadastre o primeiro produto para começar." : "Nenhum registro encontrado."}</div></td></tr>`
  $("#count").textContent = filtered.length
    ? `${page * 10 + 1}–${Math.min(filtered.length, page * 10 + 10)} de ${filtered.length}`
    : "0 registros"
  $("#next").disabled = (page + 1) * 10 >= filtered.length
  $("#prev").disabled = !page
  $("#csv").disabled = !filtered.length
}
function modal(title, content, fn, label = "Salvar") {
  save = fn
  $("dialog h2").textContent = title
  $("#fields").innerHTML = content
  $(".error[role=alert]").textContent = ""
  $("#save").hidden = !fn
  $("#save").textContent = label
  $("dialog").showModal()
}
function product(p = {}) {
  modal(
    p.id ? "Editar produto" : "Novo produto",
    `
    <label>Nome<input name="nome" maxlength="100" required value="${esc(p.nome)}"></label>
    <label>Descrição<input name="descricao" value="${esc(p.descricao)}"></label>
    <label>Preço unitário (R$)<input type="number" min="0.01" step="0.01" required name="preco" value="${p.preco ?? ""}"></label>
    <label>Unidades em estoque<input name="quantidade_estoque" type="number" min="0" required value="${p.quantidade_estoque ?? 0}"></label>`,
    (form) => {
      const body = Object.fromEntries(form)
      if (p.id && Number(body.quantidade_estoque) === p.quantidade_estoque)
        delete body.quantidade_estoque
      return request("/produtos/" + (p.id || ""), p.id ? "PUT" : "POST", body)
    },
  )
}
function order(o = {}) {
  const old = new Map()
  for (const i of o.itens || [])
    old.set(i.produto_id, (old.get(i.produto_id) || 0) + i.quantidade)
  const stock = (p) => p.quantidade_estoque + (old.get(p.id) || 0)
  const lines = () =>
    Array.from(document.querySelectorAll(".line"), (el) => ({
      produto_id: Number(el.querySelector("select").value),
      quantidade: Number(el.querySelector("input").value),
    }))
  function total() {
    const cents = sum(
      lines(),
      (i) =>
        Math.round(products.find((p) => p.id === i.produto_id).preco * 100) *
        i.quantidade,
    )
    $("#total").textContent = money(cents / 100)
  }
  function add(id, q = 1) {
    const options = products
      .filter((p) => stock(p) > 0)
      .map(
        (p) =>
          `<option value="${p.id}" ${id === p.id ? "selected" : ""}>${esc(p.nome)} · ${money(p.preco)} · ${stock(p)} un.</option>`,
      )
    $("#lines").insertAdjacentHTML(
      "beforeend",
      `<div class="line"><select aria-label="Produto">${options.join("")}</select><input aria-label="Quantidade" type="number" min="1" required value="${q}"><button type="button" aria-label="Remover item">×</button></div>`,
    )
    $("#lines").lastElementChild.querySelector("button").onclick = (e) => {
      if ($("#lines").children.length > 1) {
        e.currentTarget.parentElement.remove()
        total()
      }
    }
    total()
  }
  modal(
    o.id ? "Editar pedido #" + o.id : "Novo pedido",
    `
    <label>Cliente<input name="cliente" required maxlength="100" value="${esc(o.cliente)}"></label>
    <p>Produto e quantidade${o.id ? " · A edição dos itens aplica os preços atuais." : ""}</p>
    <div id="lines"></div><button type="button" id="another">+ Item</button>
    <div class="row"><h3>Total</h3><b id="total"></b></div>`,
    (form) => {
      const body = { cliente: form.get("cliente") }
      if (!o.id || JSON.stringify(lines()) !== initial) body.itens = lines()
      return request("/pedidos/" + (o.id || ""), o.id ? "PUT" : "POST", body)
    },
    o.id ? "Salvar alterações" : "Confirmar pedido",
  )
  if (o.id) old.forEach((q, id) => add(id, q))
  else add()
  const initial = JSON.stringify(lines())
  $("#another").onclick = () => add()
  $("#lines").oninput = total
}
$("#form").onsubmit = async (e) => {
  e.preventDefault()
  if (!save || $("#save").disabled) return
  $("#save").disabled = true
  try {
    await save(new FormData(e.target))
    $("dialog").close()
    await load("Alterações salvas.")
  } catch (err) {
    $(".error[role=alert]").textContent = err.message
  } finally {
    $("#save").disabled = false
  }
}
$("#cancel").onclick = $("#close").onclick = () => $("dialog").close()
$("#add").onclick = () => product()
$("#sell").onclick = () => order()
$("main").onclick = (e) => {
  const b = e.target.closest("[data-action]")
  if (!b) return
  const { action, id } = b.dataset
  const item = products.find((p) => p.id === Number(id)),
    o = orders.find((p) => p.id === Number(id))
  if (action === "edit") product(item)
  if (action === "order") order(o)
  if (action === "view")
    modal(
      "Pedido #" + id,
      `<h3>${esc(o.cliente)}</h3>` +
        o.itens
          .map(
            (i) =>
              `<div class="row"><span>${i.quantidade} × ${esc(i.nome_produto)}</span><b>${money(i.valor_total_item)}</b></div>`,
          )
          .join("") +
        "<h3>Total " +
        money(o.valorTotalPedido) +
        "</h3>",
    )
  if (action === "remove")
    modal(
      "Excluir produto?",
      `<p>${esc(item.nome)} será removido do catálogo.</p>`,
      () => request("/produtos/" + id, "DELETE"),
      "Excluir",
    )
  if (action === "cancelOrder")
    modal(
      "Cancelar pedido?",
      `<p>Os itens do pedido #${id} voltarão ao estoque e o pedido será excluído.</p>`,
      () => request("/pedidos/" + id, "DELETE"),
      "Cancelar pedido",
    )
}
function reset() {
  page = 0
  $("#search").value = ""
  $("#filter").value = ""
  render()
}
window.onhashchange = reset
$("#low").onclick = () => {
  $("#filter").value = "low"
  $("#search").value = ""
  page = 0
  table()
  $(".list").scrollIntoView()
}
$("#days").onchange = dashboard
$("#prev").onclick = () => {
  page--
  table()
}
$("#next").onclick = () => {
  page++
  table()
}
$("#search").oninput = $("#filter").onchange = () => {
  page = 0
  table()
}
$("#csv").onclick = () => {
  const rows = sales
    ? [
        ["Pedido", "Cliente", "Data", "Total"],
        ...filtered.map((o) => [
          o.id,
          o.cliente,
          o.dataPedido,
          o.valorTotalPedido.toFixed(2).replace(".", ","),
        ]),
      ]
    : [
        ["ID", "Nome", "Descrição", "Preço", "Estoque"],
        ...filtered.map((p) => [
          p.id,
          p.nome,
          p.descricao,
          p.preco.toFixed(2).replace(".", ","),
          p.quantidade_estoque,
        ]),
      ]
  const cell = (v) =>
    '"' +
    String(v ?? "")
      .replace(/^\s*[=+@-]/, "'$&")
      .replaceAll('"', '""') +
    '"'
  const csv = rows.map((r) => r.map(cell).join(";")).join("\r\n")
  const a = document.createElement("a")
  a.href = URL.createObjectURL(
    new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" }),
  )
  a.download = sales ? "pedidos.csv" : "produtos.csv"
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}
render()
load()
