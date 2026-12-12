const keyboardActions = {
    ArrowUp: "up",
    ArrowDown: "down",
    g: "return_to_queue",
    a: "dequeue",
    j: "move_to_other",
};

function updateCustomerTimers() {
    const now = Date.now() / 1000;
    document.querySelectorAll(".customer-timer[data-started-at]").forEach((timer) => {
        const startedAt = Number(timer.dataset.startedAt);
        const elapsedMinutes = Math.max(0, Math.floor((now - startedAt) / 60));
        const hours = String(Math.floor(elapsedMinutes / 60)).padStart(2, "0");
        const minutes = String(elapsedMinutes % 60).padStart(2, "0");
        timer.textContent = `${hours}:${minutes}`;
    });
}

updateCustomerTimers();
window.setInterval(updateCustomerTimers, 15000);

document.addEventListener("keydown", (event) => {
    if (event.defaultPrevented || event.isComposing || event.repeat) {
        return;
    }

    const target = event.target;
    if (
        target instanceof Element &&
        target.closest("input, textarea, select, button, a, [contenteditable='true']")
    ) {
        return;
    }

    const action =
        keyboardActions[event.key] ||
        keyboardActions[event.key.toLowerCase()] ||
        (event.key.toLowerCase() === "q" ? "undo" : null);
    if (!action) {
        return;
    }

    const form = document.querySelector("#keyboard-action-form");
    const actionInput = form?.querySelector('input[name="action"]');
    if (form && actionInput) {
        event.preventDefault();
        actionInput.value = action;
        form.requestSubmit();
    }
});
