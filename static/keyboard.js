const keyboardActions = {
    ArrowUp: "up",
    ArrowDown: "down",
};

const enterDoublePressWindowMs = 500;
let enterPressTimer = null;

function submitQueueAction(action) {
    const form = document.querySelector("#keyboard-action-form");
    const actionInput = form?.querySelector('input[name="action"]');
    if (form && actionInput) {
        actionInput.value = action;
        form.requestSubmit();
    }
}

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

    if (event.key === "Enter") {
        event.preventDefault();
        const activeList = document.querySelector(".queue-app")?.dataset.activeList;
        if (activeList !== "queue") {
            if (enterPressTimer !== null) {
                window.clearTimeout(enterPressTimer);
                enterPressTimer = null;
            }
            submitQueueAction("return_to_queue");
            return;
        }

        if (enterPressTimer !== null) {
            window.clearTimeout(enterPressTimer);
            enterPressTimer = null;
            submitQueueAction("move_to_other");
        } else {
            enterPressTimer = window.setTimeout(() => {
                enterPressTimer = null;
                submitQueueAction("dequeue");
            }, enterDoublePressWindowMs);
        }
        return;
    }

    const action =
        keyboardActions[event.key] ||
        keyboardActions[event.key.toLowerCase()] ||
        (event.key.toLowerCase() === "q" ? "undo" : null);
    if (!action) {
        return;
    }

    event.preventDefault();
    submitQueueAction(action);
});
