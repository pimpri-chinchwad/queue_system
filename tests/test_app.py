import unittest

from app import app


class QueueAppTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_queue_has_defaults_and_waiting_list_starts_empty(self):
        page = self.client.get("/")

        queue_items = page.data.split(b'<ul id="queue-list"', 1)[1].split(b"</ul>", 1)[0]
        expected_queue_items = (
            '<li class="queue-front">रच्चा</li>'.encode(),
            "<li>चन्दु</li>".encode(),
            "<li>शिवा</li>".encode(),
            "<li>अविनाश</li>".encode(),
            "<li>आकाश</li>".encode(),
            "<li>अजय</li>".encode(),
        )
        self.assertEqual(
            [
                line.strip()
                for line in queue_items.splitlines()
                if line.strip().startswith(b"<li")
            ],
            list(expected_queue_items),
        )
        waiting_items = page.data.split(b'<ul id="waiting-list"', 1)[1].split(b"</ul>", 1)[0]
        self.assertNotIn(b"<li", waiting_items)

    def test_front_of_queue_is_distinguished(self):
        with self.client.session_transaction() as session:
            session["queue"] = ["Alice", "Bob"]
            session["waiting_list"] = []

        page = self.client.get("/")

        self.assertIn(b'<li class="queue-front">Alice</li>', page.data)
        self.assertIn(b"<li>Bob</li>", page.data)

    def test_customer_list_appears_above_waiting_list(self):
        page = self.client.get("/")

        self.assertLess(
            page.data.index(b'<h2 id="waiting-heading">'),
            page.data.index(b'<h2 id="queue-heading">'),
        )

    def test_queue_and_waiting_list_workflow(self):
        with self.client.session_transaction() as session:
            session["queue"] = ["Alice", "Bob"]
            session["waiting_list"] = []
            session["waiting_started_at"] = []
            session["selected_waiting_index"] = -1

        self.client.post("/queue", data={"action": "dequeue"})
        self.client.post("/queue", data={"action": "dequeue"})

        page = self.client.get("/")
        self.assertIn(b'selected">', page.data)
        self.assertIn(b"Alice", page.data)
        self.assertIn(b"Bob", page.data)
        self.assertIn(b'class="customer-timer" data-started-at="', page.data)
        self.assertIn(b">00:00</span>", page.data)

        self.client.post("/queue", data={"action": "down"})
        self.client.post("/queue", data={"action": "requeue"})
        page = self.client.get("/")

        self.assertIn(b'<li class="queue-front selected">Bob</li>', page.data)
        self.assertIn(b'selected">', page.data)
        self.assertIn(b"Alice", page.data)

    def test_customer_timer_starts_on_dequeue_resets_on_return_and_undo_restores_it(self):
        with self.client.session_transaction() as session:
            session["queue"] = ["Alice"]
            session["waiting_list"] = []
            session["waiting_started_at"] = []
            session["selected_waiting_index"] = -1

        self.client.post("/queue", data={"action": "dequeue"})
        with self.client.session_transaction() as session:
            started_at = session["waiting_started_at"][0]
            self.assertGreater(started_at, 0)
            self.assertEqual(session["waiting_list"], ["Alice"])

        self.client.post("/queue", data={"action": "requeue"})
        with self.client.session_transaction() as session:
            self.assertEqual(session["waiting_started_at"], [])

        self.client.post("/queue", data={"action": "undo"})
        with self.client.session_transaction() as session:
            self.assertEqual(session["waiting_started_at"], [started_at])

    def test_up_from_third_list_selects_bottom_of_waiting_list(self):
        with self.client.session_transaction() as session:
            session["waiting_list"] = ["Alice", "Bob"]
            session["queue"] = []
            session["other_list"] = ["Carol"]
            session["selected_waiting_index"] = -1
            session["selected_other_index"] = 0
            session["active_list"] = "other"

        self.client.post("/queue", data={"action": "up"})

        with self.client.session_transaction() as session:
            self.assertEqual(session["active_list"], "waiting")
            self.assertEqual(session["selected_waiting_index"], 1)

    def test_enter_returns_selected_item_to_queue_from_either_list(self):
        with self.client.session_transaction() as session:
            session["queue"] = ["Next"]
            session["waiting_list"] = ["Customer"]
            session["other_list"] = ["Break"]
            session["waiting_started_at"] = [1]
            session["other_started_at"] = [1]
            session["selected_waiting_index"] = 0
            session["selected_other_index"] = 0
            session["active_list"] = "waiting"

        self.client.post("/queue", data={"action": "return_to_queue"})
        with self.client.session_transaction() as session:
            self.assertEqual(session["queue"], ["Next", "Customer"])
            self.assertEqual(session["waiting_list"], [])
            self.assertEqual(session["active_list"], "queue")

            session["active_list"] = "other"

        self.client.post("/queue", data={"action": "return_to_queue"})
        with self.client.session_transaction() as session:
            self.assertEqual(session["queue"], ["Next", "Customer", "Break"])
            self.assertEqual(session["other_list"], [])
            self.assertEqual(session["active_list"], "queue")

    def test_queue_top_is_the_only_selectable_queue_item(self):
        with self.client.session_transaction() as session:
            session["waiting_list"] = ["Alice"]
            session["queue"] = ["Bob", "Carol"]
            session["other_list"] = ["Dave"]
            session["selected_waiting_index"] = 0
            session["active_list"] = "waiting"

        self.client.post("/queue", data={"action": "down"})
        with self.client.session_transaction() as session:
            self.assertEqual(session["active_list"], "queue")

        page = self.client.get("/")
        self.assertIn(b'<li class="queue-front selected">Bob</li>', page.data)
        self.assertIn(b"<li>Carol</li>", page.data)
        self.assertNotIn(b'<li class="selected">Carol</li>', page.data)

        self.client.post("/queue", data={"action": "down"})
        with self.client.session_transaction() as session:
            self.assertEqual(session["active_list"], "other")
            self.assertEqual(session["selected_other_index"], 0)

    def test_enter_moves_queue_front_to_waiting_or_other(self):
        with self.client.session_transaction() as session:
            session["queue"] = ["Alice", "Bob"]
            session["waiting_list"] = []
            session["other_list"] = []
            session["active_list"] = "queue"

        self.client.post("/queue", data={"action": "dequeue"})
        with self.client.session_transaction() as session:
            self.assertEqual(session["queue"], ["Bob"])
            self.assertEqual(session["waiting_list"], ["Alice"])
            self.assertEqual(session["active_list"], "waiting")
            session["queue"] = ["Carol", "Dave"]
            session["active_list"] = "queue"

        self.client.post("/queue", data={"action": "move_to_other"})
        with self.client.session_transaction() as session:
            self.assertEqual(session["queue"], ["Dave"])
            self.assertEqual(session["other_list"], ["Carol"])
            self.assertEqual(session["active_list"], "other")

    def test_enter_key_actions_are_contextual_and_g_is_not_bound(self):
        keyboard_script = self.client.get("/static/keyboard.js")
        self.assertIn(b'dataset.activeList', keyboard_script.data)
        self.assertIn(b'submitQueueAction("return_to_queue")', keyboard_script.data)
        self.assertNotIn(b'g: "return_to_queue"', keyboard_script.data)
        keyboard_script.close()

    def test_third_list_can_still_move_to_queue(self):
        with self.client.session_transaction() as session:
            session["queue"] = ["Alice", "Bob"]
            session["waiting_list"] = []
            session["other_list"] = []

        self.client.post("/queue", data={"action": "move_to_other"})
        with self.client.session_transaction() as session:
            self.assertEqual(session["queue"], ["Bob"])
            self.assertEqual(session["other_list"], ["Alice"])

        page = self.client.get("/")
        self.assertIn("इतर काम/जेवण".encode(), page.data)

        self.client.post("/queue", data={"action": "move_to_queue"})
        with self.client.session_transaction() as session:
            self.assertEqual(session["queue"], ["Bob", "Alice"])
            self.assertEqual(session["other_list"], [])

    def test_moving_queue_items_selects_each_item_in_its_destination_list(self):
        with self.client.session_transaction() as session:
            session["queue"] = ["Alice", "Bob"]
            session["waiting_list"] = ["Carol"]
            session["other_list"] = ["Dave"]
            session["waiting_started_at"] = [1]
            session["other_started_at"] = [1]

        self.client.post("/queue", data={"action": "dequeue"})
        with self.client.session_transaction() as session:
            self.assertEqual(session["active_list"], "waiting")
            self.assertEqual(session["selected_waiting_index"], 1)

        self.client.post("/queue", data={"action": "move_to_other"})
        with self.client.session_transaction() as session:
            self.assertEqual(session["active_list"], "other")
            self.assertEqual(session["selected_other_index"], 1)

        page = self.client.get("/")
        self.assertIn(b'class="selected">', page.data)

    def test_manual_enqueue_is_not_supported(self):
        page = self.client.get("/")
        self.assertNotIn(b"QUEUE MANAGER", page.data)
        self.assertNotIn(b"<h1>Queue</h1>", page.data)
        self.assertNotIn(b"Add an item", page.data)
        self.assertNotIn(b'id="queue-item"', page.data)

        response = self.client.post(
            "/queue",
            data={"action": "enqueue", "item": "Not allowed"},
        )
        self.assertEqual(response.status_code, 400)

    def test_undo_restores_the_previous_queue_and_waiting_list_once(self):
        with self.client.session_transaction() as session:
            session["queue"] = ["Alice"]
            session["waiting_list"] = []
        self.client.post("/queue", data={"action": "dequeue"})

        self.client.post("/queue", data={"action": "undo"})
        with self.client.session_transaction() as session:
            self.assertEqual(session["queue"], ["Alice"])
            self.assertEqual(session["waiting_list"], [])

        self.client.post("/queue", data={"action": "undo"})
        with self.client.session_transaction() as session:
            self.assertEqual(session["queue"], ["Alice"])
            self.assertEqual(session["waiting_list"], [])

    def test_queue_state_is_session_specific(self):
        with self.client.session_transaction() as session:
            session["queue"] = []
            session["waiting_list"] = ["Private"]
            session["selected_waiting_index"] = 0
        self.client.post("/queue", data={"action": "requeue"})
        another_client = app.test_client()

        self.assertIn(
            b'<li class="queue-front selected">Private</li>',
            self.client.get("/").data,
        )
        self.assertNotIn(b"<li>Private</li>", another_client.get("/").data)

    def test_keyboard_controls_are_loaded(self):
        page = self.client.get("/")
        stylesheet = self.client.get("/index.css")
        keyboard_script = self.client.get("/static/keyboard.js")

        for label in (b">Up<", b">Down<", b">Return to Free<", b">Undo<", b">Dequeue front<"):
            self.assertNotIn(label, page.data)
        self.assertIn(b'id="keyboard-action-form"', page.data)
        self.assertEqual(stylesheet.status_code, 200)
        self.assertIn(b"queue-app", stylesheet.data)
        self.assertEqual(keyboard_script.status_code, 200)
        self.assertIn(b'ArrowUp: "up"', keyboard_script.data)
        self.assertIn(b'ArrowDown: "down"', keyboard_script.data)
        self.assertIn(b'event.key === "Enter"', keyboard_script.data)
        self.assertIn(b'submitQueueAction("dequeue")', keyboard_script.data)
        self.assertIn(b'submitQueueAction("move_to_other")', keyboard_script.data)
        self.assertIn(b"enterDoublePressWindowMs = 500", keyboard_script.data)
        self.assertNotIn(b'a: "dequeue"', keyboard_script.data)
        self.assertNotIn(b'j: "move_to_other"', keyboard_script.data)
        self.assertNotIn(b'l: "move_to_queue"', keyboard_script.data)
        self.assertIn(b"keyboardActions[event.key.toLowerCase()]", keyboard_script.data)
        self.assertIn(b'? "undo" : null', keyboard_script.data)
        self.assertIn(b'form.requestSubmit()', keyboard_script.data)
        self.assertIn(b'updateCustomerTimers()', keyboard_script.data)
        self.assertIn(b'keyboard.js', page.data)
        stylesheet.close()
        keyboard_script.close()


if __name__ == "__main__":
    unittest.main()
