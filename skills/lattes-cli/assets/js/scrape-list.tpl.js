(() => {
  const rows = [];
  const seen = new Set();
  for (const table of document.querySelectorAll("table")) {
    for (const row of table.querySelectorAll("tr")) {
      const text = (row.innerText || "").replace(/\s+/g, " ").trim();
      if (text.length < 12 || seen.has(text)) continue;
      if (!/(19|20)\d{2}/.test(text)) continue;
      seen.add(text);
      rows.push({
        text: text.slice(0, 320),
        year: Number((text.match(/(19|20)\d{2}/) || [])[0]),
      });
    }
  }
  return JSON.stringify({ url: location.href, rows: rows });
})()
