import os
import secrets
import time

from flask import (
    Flask,
    abort,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)


app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)

DEFAULT_QUEUE = ["रच्चा", "चन्दु", "शिवा", "अविनाश", "आकाश", "अजय"]


def get_waiting_started_at(waiting_list):
    now = time.time()
    waiting_started_at = session.setdefault(
        "waiting_started_at",
        [now] * len(waiting_list),
    )
    if len(waiting_started_at) < len(waiting_list):
        waiting_started_at.extend([now] * (len(waiting_list) - len(waiting_started_at)))
    elif len(waiting_started_at) > len(waiting_list):
        waiting_started_at = waiting_started_at[: len(waiting_list)]
    session["waiting_started_at"] = waiting_started_at
    return waiting_started_at


@app.get("/")
def index():
    session.setdefault("queue", DEFAULT_QUEUE.copy())
    session.setdefault("waiting_list", [])
    session.setdefault("selected_waiting_index", -1)
    waiting_started_at = get_waiting_started_at(session["waiting_list"])
    return render_template(
        "index.html",
        queue=session.get("queue", []),
        waiting_list=session.get("waiting_list", []),
        waiting_started_at=waiting_started_at,
        selected_waiting_index=session.get("selected_waiting_index", -1),
    )


@app.post("/queue")
def update_queue():
    queue = session.setdefault("queue", DEFAULT_QUEUE.copy())
    waiting_list = session.setdefault("waiting_list", [])
    waiting_started_at = get_waiting_started_at(waiting_list)
    selected_index = session.setdefault("selected_waiting_index", -1)
    action = request.form.get("action")

    if action == "undo":
        previous_state = session.pop("undo_state", None)
        if previous_state is not None:
            queue = previous_state["queue"]
            waiting_list = previous_state["waiting_list"]
            waiting_started_at = previous_state.get(
                "waiting_started_at",
                [time.time()] * len(waiting_list),
            )
            selected_index = previous_state["selected_waiting_index"]
    else:
        previous_state = {
            "queue": queue.copy(),
            "waiting_list": waiting_list.copy(),
            "waiting_started_at": waiting_started_at.copy(),
            "selected_waiting_index": selected_index,
        }

    if action == "dequeue":
        if queue:
            waiting_list.append(queue.pop(0))
            waiting_started_at.append(time.time())
            if selected_index == -1:
                selected_index = 0
    elif action in {"up", "down"}:
        if waiting_list:
            current_index = 0 if selected_index == -1 else selected_index
            direction = -1 if action == "up" else 1
            selected_index = max(0, min(len(waiting_list) - 1, current_index + direction))
    elif action == "requeue":
        if 0 <= selected_index < len(waiting_list):
            queue.append(waiting_list.pop(selected_index))
            waiting_started_at.pop(selected_index)
            selected_index = (
                -1 if not waiting_list else min(selected_index, len(waiting_list) - 1)
            )
    elif action == "undo":
        pass
    else:
        abort(400, description="Unknown queue action.")

    session["queue"] = queue
    session["waiting_list"] = waiting_list
    session["waiting_started_at"] = waiting_started_at
    session["selected_waiting_index"] = selected_index
    if action != "undo" and (
        queue != previous_state["queue"]
        or waiting_list != previous_state["waiting_list"]
        or selected_index != previous_state["selected_waiting_index"]
    ):
        session["undo_state"] = previous_state
    return redirect(url_for("index"))


@app.get("/index.css")
def stylesheet():
    return send_from_directory(app.root_path, "index.css")


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
