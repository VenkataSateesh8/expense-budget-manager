"use strict";

// Client-side validation (the server validates everything again).
document.querySelectorAll("form.needs-validation").forEach((form) => {
  form.addEventListener("submit", (event) => {
    if (!form.checkValidity()) {
      event.preventDefault();
      event.stopPropagation();
    }
    form.classList.add("was-validated");
  });
});

// Ask before any destructive action.
(function setUpConfirm() {
  let pendingForm = null;
  const element = document.getElementById("confirmModal");
  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!form.dataset.confirm || form.dataset.confirmed) return;
    event.preventDefault();
    if (!window.bootstrap) {
      if (window.confirm(form.dataset.confirm)) {
        form.dataset.confirmed = "1";
        form.submit();
      }
      return;
    }
    pendingForm = form;
    document.getElementById("confirmMessage").textContent = form.dataset.confirm;
    window.bootstrap.Modal.getOrCreateInstance(element).show();
  });
  document.getElementById("confirmAccept").addEventListener("click", (event) => {
    if (!pendingForm) return;
    event.currentTarget.disabled = true; // prevent double submission
    pendingForm.submit();
  });
})();

// Progress bar widths (kept out of inline style attributes).
document.querySelectorAll(".progress-bar[data-width]").forEach((bar) => {
  bar.style.width = `${bar.dataset.width}%`;
});

// On the history page, only offer categories matching the chosen type.
(function linkTypeAndCategory() {
  const type = document.querySelector("select#type[name=type]");
  const category = document.querySelector("select#category_id");
  if (!type || !category || !category.querySelector("option[data-type]")) return;
  const sync = () => {
    category.querySelectorAll("option[data-type]").forEach((option) => {
      const hide = Boolean(type.value) && option.dataset.type !== type.value;
      option.hidden = hide;
      option.disabled = hide;
      if (hide && option.selected) category.value = "";
    });
  };
  type.addEventListener("change", sync);
  sync();
})();
