(() => {
  const frame = [...document.querySelectorAll("iframe")].find((item) =>
    (item.getAttribute("src") || "").includes("pkg_impcv")
  );
  if (!frame) {
    throw new Error("Iframe do Exportar não encontrado. Abra Menu secundário > Exportar.");
  }
  const form = frame.contentDocument.PKG_IMP;
  if (!form) {
    throw new Error("Formulário PKG_IMP não encontrado no iframe.");
  }
  form.f_tpo_arq[1].checked = true; // [0]=RTF, [1]=XML
  form.f_ctr.value = "G";
  form.submit();
  return "exportação XML disparada; o ZIP cai no diretório de download";
})()
