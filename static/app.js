const $ = id => document.getElementById(id);
let tokens, shop, items = [], cart = new Map(), prices = new Map(), pending = null, busy = false;

async function api(path, body, retry = true, method) {
  const headers = {"Content-Type": "application/json"};
  if (tokens) headers.Authorization = "Bearer " + tokens.access_token;
  const res = await fetch(path, {method: method || (body ? "POST" : "GET"), headers,
                                 body: body && JSON.stringify(body)});
  if (res.status === 401 && tokens && retry) {
    const r = await fetch("/auth/refresh", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({refresh_token: tokens.refresh_token})});
    if (r.ok) { tokens = await r.json(); return api(path, body, false, method); }
  }
  const data = res.status === 204 ? null : await res.json();
  if (!res.ok) {
    const e = new Error(typeof data.detail === "string" ? data.detail
      : typeof data.detail?.[0] === "string" ? data.detail.join("; ") : "Check what you entered");
    e.status = res.status;
    throw e;
  }
  return data;
}

function row(text, ...buttons) {
  const div = document.createElement("div");
  div.className = "row";
  const span = document.createElement("span");
  span.textContent = text;
  div.append(span, ...buttons);
  return div;
}

function button(label, action) {
  const b = document.createElement("button");
  b.textContent = label;
  b.disabled = busy || !!pending;
  b.onclick = action;
  return b;
}

function change(item, step) {
  const n = Math.min(item.quantity, (cart.get(item.product_id) || 0) + step);
  n > 0 ? cart.set(item.product_id, n) : cart.delete(item.product_id);
  draw();
}

function setPrice(item) {
  const value = Number(prompt(`Price per unit (at least ${item.price})`, item.price));
  if (!value) return;
  if (!Number.isInteger(value) || value < item.price) {
    $("msg").textContent = `${item.name} can't be sold below KES ${item.price}`;
    return;
  }
  $("msg").textContent = "";
  prices.set(item.product_id, value);
  draw();
}

function draw() {
  const word = $("search").value.toLowerCase();
  $("products").replaceChildren(...items.filter(i => i.name.toLowerCase().includes(word) && (!$("catPick").value || categoryOf[i.product_id] === $("catPick").value))
    .map(i => row(`${i.name} · KES ${i.price} (${i.quantity} left)`, button("+", () => change(i, 1)))));
  let total = 0;
  $("cart").replaceChildren(...[...cart].map(([id, n]) => {
    const i = items.find(x => x.product_id === id);
    const p = prices.get(id) || i.price;
    total += p * n;
    return row(`${i.name} × ${n} @ ${p} = ${p * n}`, button("Price", () => setPrice(i)), button("−", () => change(i, -1)));
  }));
  $("total").textContent = `Total: KES ${total}`;
  $("pay").disabled = !!pending;
  $("sellBtn").disabled = busy || !cart.size;
  $("sellBtn").textContent = pending ? "Retry sale" : "Complete sale";
}

async function load() {
  items = await api(`/shops/${shop.id}/stock`);
  draw();
}

$("loginBtn").onclick = async () => {
  $("msg").textContent = "";
  try {
    tokens = null;
    tokens = await api("/auth/login", {username: $("user").value.trim(), password: $("pass").value, code: $("code").value.trim() || null});
    $("pass").value = "";
    const me = await api("/me");
    if (me.role === "boss") { $("login").hidden = true; await showBoss(); return; }
    shop = (await api("/shops"))[0];
    if (!shop) throw new Error("You are not assigned to a shop yet");
    $("shopName").textContent = shop.name;
    $("login").hidden = true;
    if (me.role === "manager") await showManager();
    else { await load(); await show("home"); }
  } catch (e) { $("msg").textContent = e.message; if (e.message.includes("authenticator")) $("code").hidden = false; }
};

$("sellBtn").onclick = async () => {
  if (busy) return;
  busy = true;
  $("msg").textContent = "";
  $("receipt").replaceChildren();
  pending = pending || {client_ref: crypto.randomUUID(), payment: $("pay").value, splits: splits(),
    items: [...cart].map(([product_id, quantity]) => ({product_id, quantity, price: prices.get(product_id)}))};
  draw();
  try {
    const sale = await api("/sales", pending);
    pending = null;
    cart.clear();
    prices.clear();
    METHODS.forEach(m => $("split-" + m).value = "");
    $("receipt").replaceChildren(row(`Sold ✔ Receipt ${sale.id.slice(0, 8).toUpperCase()} · KES ${sale.total} · ${sale.payment}`));
    await load();
  } catch (e) {
    if (e.status && e.status < 500) pending = null;
    $("msg").textContent = pending ? "No reply from server. Tap Retry sale." : e.message;
  }
  busy = false;
  draw();
};

$("search").oninput = draw;
$("out").onclick = async () => {
  try { await api("/auth/logout", {refresh_token: tokens.refresh_token}); } catch (e) {}
  location.reload();
};

async function show(page) {
  try {
    $("msg").textContent = "";
    for (const id of ["home", "pos", "list"]) $(id).hidden = true;
    $("nav").hidden = false;
    $(page === "home" || page === "pos" ? page : "list").hidden = false;
    await load();
    if (page === "pos") return;
    if (page === "stock") {
      $("listTitle").textContent = "📦 My Stock";
      $("rows").replaceChildren(...items.map(i => row(`${i.name}: ${i.quantity} left`, button("Request", () => askStock(i)))));
      return;
    }
    const sales = await api(`/shops/${shop.id}/sales`);
    const mine = sales.filter(x => new Date(x.created_at).toDateString() === new Date().toDateString());
    $("today").textContent = "KES " + mine.reduce((sum, x) => sum + x.total, 0);
    $("count").textContent = mine.length + " transactions";
    if (page === "history") {
      $("listTitle").textContent = "📜 History";
      $("rows").replaceChildren(...sales.map(x => row(
        `${x.id.slice(0, 8).toUpperCase()} · KES ${x.total} · ${x.payment} · ${new Date(x.created_at).toLocaleString()}`)));
    }
  } catch (e) { $("msg").textContent = e.message; if (e.message.includes("authenticator")) $("code").hidden = false; }
}
document.querySelectorAll("[data-go]").forEach(b => b.onclick = () => show(b.dataset.go));
$("theme").onclick = () => document.body.classList.toggle("dark");
