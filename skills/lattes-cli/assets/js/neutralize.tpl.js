(() => {
  const kill = (win) => {
    try {
      win.alert = () => {};
      win.confirm = () => true;
      win.prompt = () => null;
    } catch (error) {}
  };
  kill(window);
  for (const frame of document.querySelectorAll("iframe")) {
    try {
      kill(frame.contentWindow);
    } catch (error) {}
  }
  return "alert/confirm neutralizados (top + iframes)";
})()
