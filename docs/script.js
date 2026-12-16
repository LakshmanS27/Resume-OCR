document.addEventListener("DOMContentLoaded", () => {
  const tabGroups = document.querySelectorAll("[data-tab-group]");

  tabGroups.forEach((group) => {
    const buttons = group.querySelectorAll("[data-tab]");
    const panes = group.querySelectorAll("[data-pane]");

    buttons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.getAttribute("data-tab");

        buttons.forEach((b) => b.classList.toggle("active", b === btn));
        panes.forEach((pane) => {
          const isMatch = pane.getAttribute("data-pane") === target;
          pane.classList.toggle("code-hidden", !isMatch);
        });
      });
    });
  });

  const copyButtons = document.querySelectorAll("[data-copy-target]");
  copyButtons.forEach((btn) => {
    btn.addEventListener("click", async () => {
      const groupId = btn.getAttribute("data-copy-target");
      const container = document.getElementById(groupId || "");
      if (!container) return;

      const activePane = container.querySelector("[data-pane]:not(.code-hidden)");
      const text = activePane ? activePane.textContent.trim() : "";
      if (!text) return;

      try {
        await navigator.clipboard.writeText(text);
        const original = btn.textContent;
        btn.textContent = "Copied!";
        setTimeout(() => {
          btn.textContent = original;
        }, 1600);
      } catch {
        btn.textContent = "Select & Copy";
      }
    });
  });
});
