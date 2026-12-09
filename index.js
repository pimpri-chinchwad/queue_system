const queue = [];
const waitingList = [];
let selectedWaitingIndex = -1;
const itemInput = document.getElementById("queue-item");
const queueList = document.getElementById("queue-list");
const enqueueButton = document.getElementById("enqueue-btn");
const dequeueButton = document.getElementById("dequeue-btn");
const waitingListElement = document.getElementById("waiting-list");
const waitingUpButton = document.getElementById("waiting-up-btn");
const waitingDownButton = document.getElementById("waiting-down-btn");
const requeueButton = document.getElementById("requeue-btn");

function renderQueue() {
	queueList.replaceChildren(...queue.map((item) => {
		const listItem = document.createElement("li");
		listItem.textContent = item;
		return listItem;
	}));
}

function renderWaitingList() {
	waitingListElement.replaceChildren(...waitingList.map((item, index) => {
		const listItem = document.createElement("li");
		listItem.textContent = item;
		listItem.classList.toggle("selected", index === selectedWaitingIndex);
		return listItem;
	}));
}

function enqueueItem() {
	const item = itemInput.value.trim();
	if (!item) {
		return;
	}

	queue.push(item);
	itemInput.value = "";
	renderQueue();
}

function dequeueItem() {
	if (queue.length === 0) {
		return;
	}

	waitingList.push(queue.shift());
	if (selectedWaitingIndex === -1) {
		selectedWaitingIndex = 0;
	}
	renderQueue();
	renderWaitingList();
}

function selectWaitingItem(direction) {
	if (waitingList.length === 0) {
		return;
	}

	const currentIndex = selectedWaitingIndex === -1 ? 0 : selectedWaitingIndex;
	selectedWaitingIndex = Math.max(0, Math.min(waitingList.length - 1, currentIndex + direction));
	renderWaitingList();
}

function requeueSelectedItem() {
	if (selectedWaitingIndex === -1) {
		return;
	}

	queue.push(waitingList.splice(selectedWaitingIndex, 1)[0]);
	selectedWaitingIndex = waitingList.length === 0
		? -1
		: Math.min(selectedWaitingIndex, waitingList.length - 1);
	renderQueue();
	renderWaitingList();
}

enqueueButton.addEventListener("click", enqueueItem);
dequeueButton.addEventListener("click", dequeueItem);
waitingUpButton.addEventListener("click", () => selectWaitingItem(-1));
waitingDownButton.addEventListener("click", () => selectWaitingItem(1));
requeueButton.addEventListener("click", requeueSelectedItem);
