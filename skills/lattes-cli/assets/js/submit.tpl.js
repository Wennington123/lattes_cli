(() => {
  const checked = [...document.querySelectorAll('input[name="f_sq"]:checked')];
  if (!checked.length) {
    throw new Error("Nenhum item marcado. Rode o 31-select.js antes.");
  }
  const form =
    checked[0].closest("form") ||
    [...document.querySelectorAll("form")].find((item) =>
      item.querySelector('input[name="f_sq"]')
    );
  if (!form) throw new Error("Form do passo 3 não encontrado.");

  const ctr = form.querySelector('input[name="f_ctr"]');
  if (ctr) ctr.value = "I";

  const button = [
    ...form.querySelectorAll('input[type="submit"], button, input[type="button"]'),
  ].find((item) => /enviar|confirmar|importar/i.test(item.value || item.innerText || ""));
  if (button) button.click();
  else form.submit();

  return (
    "confirmação disparada para " +
    checked.length +
    " item(ns). A tela pode travar em alert nativo; confira a LISTA da seção."
  );
})()
