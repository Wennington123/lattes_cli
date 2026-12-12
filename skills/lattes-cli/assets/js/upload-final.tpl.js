(async () => {
  const parts = window.__LATTES_GZ || [];
  if (!parts.length) {
    throw new Error("Nenhum chunk na memória. Rode os 10-upload-*.js em ordem, sem reload no meio.");
  }
  if (parts.length !== __TOTAL__) {
    throw new Error(
      "Esperava __TOTAL__ chunk(s), encontrei " +
        parts.length +
        ". Houve reload ou faltou arquivo: recomece do 10-upload-000.js."
    );
  }
  const binary = atob(parts.join(""));
  const bytes = Uint8Array.from(binary, (char) => char.charCodeAt(0));
  if (typeof DecompressionStream === "undefined") {
    throw new Error("Firefox sem DecompressionStream. Atualize o Firefox.");
  }
  const xml = await new Response(
    new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))
  ).arrayBuffer();

  const frame = [...document.querySelectorAll("iframe")].find((item) =>
    (item.getAttribute("src") || "").includes("pkg_importa")
  );
  if (!frame) {
    throw new Error("Iframe do Importar não encontrado. Abra Menu secundário > Importar.");
  }
  const doc = frame.contentDocument;
  const win = frame.contentWindow;
  win.alert = () => {};
  win.confirm = () => true;
  if (doc.defaultView) {
    doc.defaultView.alert = () => {};
    doc.defaultView.confirm = () => true;
  }

  const input = doc.querySelector('input[type="file"]');
  const button =
    doc.querySelector('input[name="bt"]') ||
    doc.querySelector('input[type="submit"]') ||
    doc.querySelector("button");
  if (!input) {
    throw new Error("input[type=file] não encontrado no iframe do Importar.");
  }

  const transfer = new DataTransfer();
  transfer.items.add(new File([xml], "curriculo.xml", { type: "text/xml" }));
  input.files = transfer.files;
  await new Promise((resolve) => setTimeout(resolve, 80));
  if (button) button.click();

  window.__LATTES_GZ = [];
  return "upload disparado (" + xml.byteLength + " bytes). Confira o passo 2.";
})()
