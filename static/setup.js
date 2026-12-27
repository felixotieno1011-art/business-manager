(async () => {
  if (!(await api("/setup")).needed) return;
  const add = (tag, props) => Object.assign(document.createElement(tag), props);
  const box = add("dialog", {});
  const code = add("input", {placeholder: "Setup code", type: "password"});
  const name = add("input", {placeholder: "Choose a username"});
  const pass = add("input", {placeholder: "Password (12+ characters)", type: "password"});
  const again = add("input", {placeholder: "Password again", type: "password"});
  const go = add("button", {className: "wide", textContent: "Create my account"});
  go.onclick = async () => {
    if (pass.value !== again.value) return alert("The passwords don't match");
    try {
      const r = await api("/setup", {setup_code: code.value, username: name.value.trim(), password: pass.value});
      const list = add("textarea", {readOnly: true, rows: 9, value: r.codes.join("\n")});
      list.style.width = "100%";
      const done = add("button", {className: "wide", textContent: "I wrote them down"});
      done.onclick = () => location.reload();
      box.replaceChildren(add("h3", {textContent: "Write these recovery codes down"}),
        add("p", {textContent: "They let you back in if you forget your password. Shown only once."}), list, done);
    } catch (e) { alert(e.message); }
  };
  box.append(add("h3", {textContent: "👋 Set up your business"}), code, name, pass, again, go);
  box.oncancel = e => e.preventDefault();
  document.body.append(box);
  box.showModal();
})();
