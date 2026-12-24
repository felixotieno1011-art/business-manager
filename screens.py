from pathlib import Path
p = Path("static/app.js")
s = p.read_text()
old = '$("pos").hidden = false;\n    await load();'
assert old in s, "Already updated or changed"
s = s.replace(old, 'await load();\n    await show("home");')
p.write_text(s + '''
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
      $("rows").replaceChildren(...items.map(i => row(`${i.name}: ${i.quantity} left`)));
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
  } catch (e) { $("msg").textContent = e.message; }
}
document.querySelectorAll("[data-go]").forEach(b => b.onclick = () => show(b.dataset.go));
$("theme").onclick = () => document.body.classList.toggle("dark");
''')
p.with_name("app.js")
print("Screens updated")
