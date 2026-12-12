(() => {
  const wanted = new Set(__INDICES__);
  const rows = [...document.querySelectorAll("table.int tr")].filter((row) =>
    row.querySelector('input[name="f_sq"]')
  );
  const selected = [];
  rows.forEach((row, index) => {
    const box = row.querySelector('input[name="f_sq"]');
    box.checked = wanted.has(index);
    if (box.checked) {
      selected.push({
        index: index,
        id: box.value,
        text: (row.innerText || "").replace(/\s+/g, " ").trim().slice(0, 160),
      });
    }
  });
  return JSON.stringify({ selected: selected, total: rows.length });
})()
