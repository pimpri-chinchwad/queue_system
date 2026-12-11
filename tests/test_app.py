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

    def test_customer_list_appears_above_free_list(self):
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
        self.assertIn(b'class="selected">', page.data)
        self.assertIn(b"Alice", page.data)
        self.assertIn(b"Bob", page.data)
        self.assertIn(b'class="customer-timer" data-started-at="', page.data)
        self.assertIn(b">00:00</span>", page.data)

        self.client.post("/queue", data={"action": "down"})
        self.client.post("/queue", data={"action": "requeue"})
        page = self.client.get("/")

        self.assertIn(b'<li class="queue-front">Bob</li>', page.data)
        self.assertIn(b'class="selected">', page.data)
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
            b'<li class="queue-front">Private</li>',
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
        self.assertIn(b'Enter: "requeue"', keyboard_script.data)
        self.assertIn(b'" ": "dequeue"', keyboard_script.data)
        self.assertIn(b'? "undo" : null', keyboard_script.data)
        self.assertIn(b'form.requestSubmit()', keyboard_script.data)
        self.assertIn(b'updateCustomerTimers()', keyboard_script.data)
        self.assertIn(b'keyboard.js', page.data)
        stylesheet.close()
        keyboard_script.close()


if __name__ == "__main__":
    unittest.main()
