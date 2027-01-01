(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initQuickTaskEntry = function ({ apiRequest, getSnapshot, renderDashboard }) {
  const quickTaskForm = document.getElementById("quick-task-form");
  if (quickTaskForm) {
    const repeatSelect = quickTaskForm.elements.repeat_interval;
    const dueInput = quickTaskForm.elements.due_at;
    const customNextInput = quickTaskForm.elements.custom_next_at;
    const customNextLabel = document.getElementById("quick-task-custom-next-wrap");
    const syncRepeatFields = () => {
      const recurring = repeatSelect?.value !== "once";
      if (dueInput) dueInput.required = recurring;
      const custom = repeatSelect?.value === "custom";
      if (customNextInput) {
        customNextInput.hidden = !custom;
        customNextInput.required = custom;
      }
      if (customNextLabel) customNextLabel.hidden = !custom;
    };
    repeatSelect?.addEventListener("change", syncRepeatFields);
    syncRepeatFields();
    quickTaskForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const form = event.currentTarget;
      const input = form.elements.title;
      const button = form.querySelector('button[type="submit"]');
      const repeatInterval = form.elements.repeat_interval?.value || "once";
      const dueAt = form.elements.due_at.value || null;
      const customNextAt = form.elements.custom_next_at?.value || null;
      if (repeatInterval !== "once" && !dueAt) {
        dueInput.reportValidity();
        document.getElementById("dashboard-note").textContent = "Для повторяющейся дела укажите срок.";
        return;
      }
      if (repeatInterval === "custom" && (!customNextAt || Date.parse(customNextAt) <= Date.parse(dueAt))) {
        customNextInput?.reportValidity();
        document.getElementById("dashboard-note").textContent = "Следующее выполнение должно быть позже текущего срока.";
        return;
      }
      button.disabled = true;
      try {
        const createdTask = await apiRequest("/api/v2/tasks", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            title: input.value,
            due_at: dueAt,
            repeat_interval: repeatInterval,
            custom_next_at: repeatInterval === "custom" ? customNextAt : null,
            assigned_user_ids: Array.from(
              form.querySelectorAll('input[name="assigned_user_ids"]:checked'),
              (checkbox) => Number(checkbox.value)
            )
          })
        });
        form.reset();
        syncRepeatFields();
        // Keep task counters/list fresh from the POST response without refetching all modules.
        if (getSnapshot()?.tasks) {
          getSnapshot().tasks.open = Number(getSnapshot().tasks.open || 0) + 1;
          getSnapshot().tasks.items = [createdTask, ...(getSnapshot().tasks.items || [])].slice(0, 8);
          getSnapshot().priority_items = [
            ...(getSnapshot().priority_items || []),
            ...(createdTask.due_at ? [{ kind: "task", title: createdTask.title, detail: "Дело", starts_at: createdTask.due_at }] : [])
          ];
          renderDashboard(getSnapshot());
        }
      } catch (error) {
        document.getElementById("dashboard-note").textContent = error.message;
      } finally {
        button.disabled = false;
      }
    });
  }

  };
})();
