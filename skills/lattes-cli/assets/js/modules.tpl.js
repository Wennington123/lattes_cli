(() => {
  const form = [...document.querySelectorAll("form")].find((item) =>
    item.querySelector('input[name="f_chkp"]')
  );
  if (!form) {
    throw new Error("Form do passo 2 não encontrado (f_chkp). O upload foi aceito?");
  }
  const boxes = [...form.querySelectorAll('input[name="f_chkp"]')];
  boxes.forEach((box) => {
    box.checked = true;
  });

  const year = form.querySelector('[name="f_ano_prod"]');
  let selectedYear = null;
  if (year) {
    const options = [...year.options]
      .filter((option) => /^\d{4}$/.test(option.value))
      .sort((a, b) => Number(a.value) - Number(b.value));
    if (options.length) {
      year.value = options[0].value;
      selectedYear = options[0].value;
    }
  }

  const button = [...form.querySelectorAll('input[type="submit"], button')].find((item) =>
    /continuar|enviar|ok|próximo/i.test(item.value || item.innerText || "")
  );
  if (button) button.click();
  else form.submit();

  return JSON.stringify({ modules: boxes.length, firstYear: selectedYear });
})()
