(() => {
  const rows = [...document.querySelectorAll("table.int tr")].filter((row) =>
    row.querySelector('input[name="f_sq"]')
  );
  const out = rows.map((row, index) => {
    const box = row.querySelector('input[name="f_sq"]');
    const text = (row.innerText || "").replace(/\s+/g, " ").trim();
    return {
      index: index,
      id: box.value,
      green: !!row.querySelector("b.quadrado.verde"),
      red: !!row.querySelector("b.quadrado.vermelho"),
      text: text.slice(0, 300),
    };
  });
  return JSON.stringify({
    rows: out,
    green: out.filter((row) => row.green).length,
    red: out.filter((row) => row.red).length,
  });
})()
