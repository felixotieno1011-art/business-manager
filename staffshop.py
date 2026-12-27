from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

edit("static/index.html",
     '<button class="wide" id="sAdd">Add staff</button><p>Shop to assign:</p><select id="aShop"></select>',
     '<p>Shop:</p><select id="aShop"></select><button class="wide" id="sAdd">Add staff</button>')
edit("static/boss.js", '''$("sAdd").onclick = () => act(() => api("/staff",
  {username: $("sName").value.trim(), password: $("sPass").value, role: $("sRole").value}));''',
'''$("sAdd").onclick = () => act(async () => {
  const shopId = $("aShop").value;
  if (!shopId) throw new Error("Add a shop first");
  const user = await api("/staff",
    {username: $("sName").value.trim(), password: $("sPass").value, role: $("sRole").value});
  await api(`/shops/${shopId}/staff/${user.id}`, null, true, "PUT");
  $("sName").value = $("sPass").value = "";
});''')
print("Updated")
