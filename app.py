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


def get_started_at(list_name, items):
    now = time.time()
    started_at = session.setdefault(list_name, [now] * len(items))
    if len(started_at) < len(items):
        started_at.extend([now] * (len(items) - len(started_at)))
    elif len(started_at) > len(items):
        started_at = started_at[: len(items)]
    session[list_name] = started_at
    return started_at


def get_waiting_started_at(waiting_list):
    return get_started_at("waiting_started_at", waiting_list)


def get_other_started_at(other_list):
    return get_started_at("other_started_at", other_list)


@app.get("/")
def index():
    session.setdefault("queue", DEFAULT_QUEUE.copy())
    session.setdefault("waiting_list", [])
    session.setdefault("other_list", [])
    session.setdefault("selected_waiting_index", -1)
    session.setdefault("selected_other_index", -1)
    session.setdefault("active_list", "waiting")
    waiting_started_at = get_waiting_started_at(session["waiting_list"])
    other_started_at = get_other_started_at(session["other_list"])
    return render_template(
        "index.html",
        queue=session.get("queue", []),
        waiting_list=session.get("waiting_list", []),
        other_list=session.get("other_list", []),
        waiting_started_at=waiting_started_at,
        other_started_at=other_started_at,
        selected_waiting_index=session.get("selected_waiting_index", -1),
        selected_other_index=session.get("selected_other_index", -1),
        active_list=session.get("active_list", "waiting"),
    )


@app.post("/queue")
def update_queue():
    queue = session.setdefault("queue", DEFAULT_QUEUE.copy())
    waiting_list = session.setdefault("waiting_list", [])
    other_list = session.setdefault("other_list", [])
    waiting_started_at = get_waiting_started_at(waiting_list)
    other_started_at = get_other_started_at(other_list)
    selected_waiting = session.setdefault("selected_waiting_index", -1)
    selected_other = session.setdefault("selected_other_index", -1)
    active_list = session.setdefault("active_list", "waiting")
    action = request.form.get("action")

    if action == "undo":
        previous_state = session.pop("undo_state", None)
        if previous_state is not None:
            queue = previous_state["queue"]
            waiting_list = previous_state["waiting_list"]
            other_list = previous_state["other_list"]
            waiting_started_at = previous_state["waiting_started_at"]
            other_started_at = previous_state["other_started_at"]
            selected_waiting = previous_state["selected_waiting_index"]
            selected_other = previous_state["selected_other_index"]
            active_list = previous_state["active_list"]
    else:
        previous_state = {
            "queue": queue.copy(),
            "waiting_list": waiting_list.copy(),
            "other_list": other_list.copy(),
            "waiting_started_at": waiting_started_at.copy(),
            "other_started_at": other_started_at.copy(),
            "selected_waiting_index": selected_waiting,
            "selected_other_index": selected_other,
            "active_list": active_list,
        }

    if action == "dequeue":
        if queue:
            waiting_list.append(queue.pop(0))
            waiting_started_at.append(time.time())
            active_list = "waiting"
            selected_waiting = len(waiting_list) - 1
    elif action in {"up", "down"}:
        if active_list == "waiting":
            if waiting_list:
                current = 0 if selected_waiting == -1 else selected_waiting
                if action == "down":
                    if current < len(waiting_list) - 1:
                        selected_waiting = current + 1
                    elif queue:
                        active_list = "queue"
                    elif other_list:
                        active_list = "other"
                        selected_other = 0 if selected_other == -1 else min(selected_other, len(other_list) - 1)
                else:
                    selected_waiting = max(0, current - 1)
            elif action == "down" and queue:
                active_list = "queue"
            elif other_list:
                active_list = "other"
                selected_other = 0
        elif active_list == "queue":
            if action == "up" and waiting_list:
                active_list = "waiting"
                selected_waiting = len(waiting_list) - 1
            elif action == "down" and other_list:
                active_list = "other"
                selected_other = 0 if selected_other == -1 else min(selected_other, len(other_list) - 1)
        elif active_list == "other":
            if other_list:
                current = 0 if selected_other == -1 else selected_other
                if action == "up":
                    if current > 0:
                        selected_other = current - 1
                    elif queue:
                        active_list = "queue"
                    elif waiting_list:
                        active_list = "waiting"
                        selected_waiting = len(waiting_list) - 1
                else:
                    selected_other = min(len(other_list) - 1, current + 1)
            elif action == "up" and queue:
                active_list = "queue"
            elif waiting_list:
                active_list = "waiting"
                selected_waiting = 0
    elif action in {"return_to_queue", "requeue"} and active_list == "other":
        if 0 <= selected_other < len(other_list):
            queue.append(other_list.pop(selected_other))
            other_started_at.pop(selected_other)
            selected_other = -1 if not other_list else min(selected_other, len(other_list) - 1)
            active_list = "queue"
    elif action in {"return_to_queue", "requeue"} and active_list == "waiting":
        if 0 <= selected_waiting < len(waiting_list):
            queue.append(waiting_list.pop(selected_waiting))
            waiting_started_at.pop(selected_waiting)
            selected_waiting = -1 if not waiting_list else min(selected_waiting, len(waiting_list) - 1)
            active_list = "queue"
    elif action == "move_to_other":
        if queue:
            other_list.append(queue.pop(0))
            other_started_at.append(time.time())
            active_list = "other"
            selected_other = len(other_list) - 1
    elif action == "move_to_queue":
        if 0 <= selected_other < len(other_list):
            queue.append(other_list.pop(selected_other))
            other_started_at.pop(selected_other)
            selected_other = -1 if not other_list else min(selected_other, len(other_list) - 1)
            active_list = "other" if other_list else "waiting"
    elif action == "undo":
        pass
    else:
        abort(400, description="Unknown queue action.")

    session["queue"] = queue
    session["waiting_list"] = waiting_list
    session["other_list"] = other_list
    session["waiting_started_at"] = waiting_started_at
    session["other_started_at"] = other_started_at
    session["selected_waiting_index"] = selected_waiting
    session["selected_other_index"] = selected_other
    session["active_list"] = active_list

    if action != "undo":
        changed = (
            queue != previous_state["queue"]
            or waiting_list != previous_state["waiting_list"]
            or other_list != previous_state["other_list"]
            or selected_waiting != previous_state["selected_waiting_index"]
            or selected_other != previous_state["selected_other_index"]
            or active_list != previous_state["active_list"]
        )
        if changed:
            session["undo_state"] = previous_state
    return redirect(url_for("index"))


@app.get("/index.css")
def stylesheet():
    return send_from_directory(app.root_path, "index.css")


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
