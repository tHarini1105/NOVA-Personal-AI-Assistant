import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pymupdf
from streamlit.testing.v1 import AppTest

import database
import services.ai_service as ai_service


PROJECT = Path(__file__).resolve().parents[1]
APP = PROJECT / "app.py"


def make_question():
    return {
        "question": "Which is a Python number type?",
        "options": {"A": "int", "B": "html", "C": "css", "D": "sql"},
        "answer": "A",
        "explanation": "int stores integer values.",
    }


class AIServiceTests(unittest.TestCase):
    def setUp(self):
        self.original_setting = ai_service._setting
        self.settings = {}
        ai_service._setting = lambda name, default=None: self.settings.get(name, default)

    def tearDown(self):
        ai_service._setting = self.original_setting

    def test_missing_and_whitespace_keys_are_not_configured(self):
        self.assertFalse(ai_service.configured())
        self.assertIn("isn’t configured", ai_service.ask("hello"))
        self.assertIn("isn’t configured", ai_service.chat_reply([("user", "hello")]))
        fallback, status = ai_service.generate_quiz("math", "Easy")
        self.assertTrue(fallback)
        self.assertIn("Fallback question bank", status)
        self.settings["GEMINI_API_KEY"] = "   "
        self.assertFalse(ai_service.configured())

    def test_configured_state_uses_trimmed_key_without_exposing_it(self):
        marker = "never-render-this-key"
        self.settings["GEMINI_API_KEY"] = f" {marker} "
        self.assertTrue(ai_service.configured())
        with mock.patch("google.genai.Client") as client:
            client.return_value.models.generate_content.return_value = SimpleNamespace(text="A response")
            self.assertEqual(ai_service.ask("hello"), "A response")
            client.assert_called_once_with(
                api_key=marker,
                http_options=mock.ANY,
            )

    def test_api_failure_is_reported_without_claiming_success(self):
        self.settings["GEMINI_API_KEY"] = "test-key"
        with mock.patch("google.genai.Client", side_effect=RuntimeError("offline")):
            response = ai_service.ask("hello")
        self.assertIn("couldn’t reach Gemini", response)
        self.assertIn("RuntimeError", response)
        self.assertNotIn("offline", response)

    def test_chat_uses_gemini_for_configured_messages_and_handles_failures(self):
        self.settings["GEMINI_API_KEY"] = "test-key"
        with mock.patch("google.genai.Client") as client:
            client.return_value.chats.create.return_value.send_message.return_value = SimpleNamespace(text="AI chat reply")
            response = ai_service.chat_reply([("user", "What is Python?")])
        self.assertEqual(response, "AI chat reply")
        self.assertEqual(client.return_value.chats.create.call_args.kwargs["history"], [])

        with mock.patch("google.genai.Client", side_effect=RuntimeError("offline")):
            response = ai_service.chat_reply([("user", "hello")])
        self.assertIn("couldn’t reach Gemini", response)

    def test_quiz_response_is_validated(self):
        self.settings["GEMINI_API_KEY"] = "test-key"
        good = json.dumps({"questions": [make_question()]})
        with mock.patch("google.genai.Client") as client:
            client.return_value.models.generate_content.return_value = SimpleNamespace(text=good)
            questions, error = ai_service.generate_quiz("Python", "Easy", count=1)
        self.assertIsNone(error)
        self.assertEqual(questions[0]["options"][questions[0]["answer"]], "int")
        self.assertEqual(set(questions[0]["options"]), set("ABCD"))

        invalid = json.dumps({"questions": [{**make_question(), "answer": "E"}]})
        with mock.patch("google.genai.Client") as client:
            client.return_value.models.generate_content.return_value = SimpleNamespace(text=invalid)
            questions, error = ai_service.generate_quiz("Python", "Easy", count=1)
        self.assertTrue(questions)
        self.assertIn("Fallback question bank", error)

    def test_quiz_rejects_duplicate_questions_within_a_batch(self):
        data = {"questions": [make_question(), make_question()]}
        with self.assertRaisesRegex(ValueError, "duplicate"):
            ai_service._validate_quiz(data, 2)

    def test_recent_questions_are_avoided_and_correct_answers_survive_shuffle(self):
        recent = ["Which Python type stores an integer?"]
        questions, status = ai_service.generate_quiz("Python", "Hard", count=5, recent_questions=recent)
        self.assertIn("Fallback question bank", status)
        prompts = [q["question"] for q in questions]
        self.assertEqual(len(prompts), len(set(prompts)))
        self.assertNotIn(recent[0], prompts)
        for question in questions:
            self.assertIn(question["answer"], "ABCD")
            self.assertTrue(question["options"][question["answer"]])

    def test_fallback_bank_covers_existing_study_topics_without_mislabeling(self):
        questions, status = ai_service.generate_quiz("Operating Systems", "Medium", count=5)
        self.assertEqual(len(questions), 5)
        self.assertIn("Fallback question bank", status)
        questions, status = ai_service.generate_quiz("JavaScript", "Medium", count=5)
        self.assertIsNone(questions)
        self.assertIn("No fallback questions are available", status)

    def test_gemini_receives_recent_questions_and_duplicates_fall_back(self):
        self.settings["GEMINI_API_KEY"] = "test-key"
        recent = [make_question()["question"]]
        repeated = json.dumps({"questions": [make_question()]})
        with mock.patch("google.genai.Client") as client:
            client.return_value.models.generate_content.return_value = SimpleNamespace(text=repeated)
            questions, status = ai_service.generate_quiz("Python", "Medium", count=1, recent_questions=recent)
        prompt = client.return_value.models.generate_content.call_args.kwargs["contents"]
        self.assertIn(recent[0], prompt)
        self.assertIn("Fallback question bank", status)
        self.assertNotEqual(ai_service._question_key(questions[0]["question"]), ai_service._question_key(recent[0]))


class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original_db_path = database.DB_PATH
        database.DB_PATH = Path(self.temp.name) / "test.db"
        database.init_db()
        self.original_setting = ai_service._setting
        ai_service._setting = lambda name, default=None: default

    def tearDown(self):
        ai_service._setting = self.original_setting
        database.DB_PATH = self.original_db_path
        self.temp.cleanup()

    def app(self, page="Dashboard"):
        app = AppTest.from_file(str(APP), default_timeout=20)
        app.query_params["page"] = page
        app.run()
        self.assertFalse(app.exception, [str(error.value) for error in app.exception])
        return app

    @staticmethod
    def widget(widgets, label):
        return next(widget for widget in widgets if widget.label == label)

    def test_dashboard_empty_metrics_and_quick_action_navigation(self):
        database.execute("INSERT OR REPLACE INTO preferences(key,value) VALUES('name','Existing User')")
        app = self.app()
        self.assertEqual(app.title[0].value, "Good morning, welcome to Nova!")
        self.assertTrue(any("My Workspace" in item.value for item in app.markdown))
        self.assertFalse(any("Existing User" in item.value for item in app.markdown))
        self.assertTrue(any("Your task progress will appear here" in item.value for item in app.markdown))
        actions = {
            "✧ Ask Nova": "AI Chat",
            "⌘ Practice Java": "Coding Assistant",
            "◉ Analyze resume": "Resume Analyzer",
            "＋ Add a task": "Productivity",
        }
        for label, page in actions.items():
            self.widget(app.button, label).click().run()
            self.assertEqual(app.session_state["nav_page"], page)
            self.assertFalse(app.exception, [str(error.value) for error in app.exception])
            app.query_params["page"] = "Dashboard"
            app.run()

    def test_dashboard_metrics_are_live_database_values(self):
        database.init_db()
        database.execute("INSERT INTO tasks(title,priority,done) VALUES('open','High',0)")
        database.execute("INSERT INTO tasks(title,priority,done) VALUES('done','Low',1)")
        database.execute("INSERT INTO conversations(title,updated) VALUES('one','2026-01-01')")
        database.execute("INSERT INTO quiz_attempts(topic,score,total,created) VALUES('one',1,1,'2026-01-01')")
        app = self.app()
        self.assertEqual(
            {metric.label: metric.value for metric in app.metric},
            {"Open tasks": "1", "Completed": "1", "Conversations": "1", "Quiz attempts": "1"},
        )
        self.assertTrue(app.get("vega_lite_chart"))

    def test_chat_persists_user_and_missing_key_response(self):
        app = self.app("AI Chat")
        self.assertEqual(database.query("SELECT COUNT(*) FROM conversations")[0][0], 1)
        app.chat_input[0].set_value("Hello Nova").run()
        rows = database.query("SELECT role,content FROM messages ORDER BY id")
        self.assertEqual([row[0] for row in rows], ["user", "assistant"])
        self.assertIn("isn’t configured", rows[-1][1])
        self.assertEqual(database.query("SELECT title FROM conversations"), [("Hello Nova",)])
        self.widget(app.button, "Delete conversation").click().run()
        self.assertEqual(database.query("SELECT COUNT(*) FROM messages"), [(0,)])

    def test_study_explanation_goals_quiz_scoring_and_persistence(self):
        question = make_question()
        with mock.patch.object(ai_service, "ask", return_value="AI study explanation"), mock.patch.object(
            ai_service, "generate_quiz", return_value=([question], None)
        ) as generate_mock:
            app = self.app("Study Assistant")
            self.widget(app.text_input, "What topic should we cover?").set_value("Integers")
            self.widget(app.button, "Explain topic").click().run()
            self.assertTrue(any("AI study explanation" in item.value for item in app.markdown))

            self.widget(app.text_input, "Quiz topic").set_value("Python")
            self.widget(app.button, "Generate quiz").click().run()
            self.assertEqual(database.query("SELECT topic,question FROM quiz_question_history"), [("Python", question["question"])])
            self.widget(app.radio, "Choose an answer").set_value("A").run()
            self.widget(app.button, "Check answer").click().run()
            self.assertTrue(any("Correct!" in item.value for item in app.markdown))
            self.widget(app.button, "Finish quiz").click().run()
            self.assertEqual(database.query("SELECT score,total FROM quiz_attempts"), [(1, 1)])
            self.widget(app.button, "Start another quiz").click().run()
            self.widget(app.button, "Generate quiz").click().run()
            self.assertEqual(generate_mock.call_args.kwargs["recent_questions"], [question["question"]])

            self.widget(app.text_input, "Learning goal").set_value("Review integers")
            self.widget(app.button, "Save goal").click().run()
            self.assertEqual(database.query("SELECT status FROM study_progress"), [("In progress",)])
            self.widget(app.button, "Complete").click().run()
            self.assertEqual(database.query("SELECT status FROM study_progress"), [("Complete",)])

    def test_coding_and_career_ai_controls_render_responses(self):
        with mock.patch.object(ai_service, "ask", return_value="AI-generated guidance"):
            app = self.app("Coding Assistant")
            self.widget(app.text_area, "Code or problem details").set_value("public class Main {}")
            self.widget(app.button, "Get help").click().run()
            self.assertTrue(any("AI-generated guidance" in item.value for item in app.markdown))

            app.query_params["page"] = "Career Assistant"
            app.run()
            self.widget(app.button, "Practice").click().run()
            self.assertTrue(any("AI-generated guidance" in item.value for item in app.markdown))
            self.widget(app.text_area, "Paste a job description").set_value("Java role")
            self.widget(app.button, "Analyze role").click().run()
            self.assertFalse(app.exception, [str(error.value) for error in app.exception])

    def test_resume_extracts_pdf_and_persists_feedback(self):
        doc = pymupdf.open()
        doc.new_page().insert_text((72, 72), "Sample resume for a Python developer")
        pdf = doc.tobytes()
        doc.close()
        with mock.patch.object(ai_service, "ask", return_value="AI resume feedback"):
            app = self.app("Resume Analyzer")
            app.file_uploader[0].set_value(("resume.pdf", pdf, "application/pdf"))
            self.widget(app.button, "Analyze resume").click().run()
            self.assertEqual(app.session_state["resume_report"], "AI resume feedback")
            self.assertTrue(any("AI-generated feedback" in item.value for item in app.caption))

    def test_productivity_and_settings_persist_without_clearing_data(self):
        app = self.app("Productivity")
        self.widget(app.text_input, "Task").set_value("Submit assignment")
        self.widget(app.button, "Add task").click().run()
        self.assertEqual(database.query("SELECT title,done FROM tasks"), [("Submit assignment", 0)])
        self.widget(app.checkbox, "Done").set_value(True).run()
        self.assertEqual(database.query("SELECT done FROM tasks"), [(1,)])

        database.execute("INSERT OR REPLACE INTO preferences(key,value) VALUES('name','Existing User')")
        app.query_params["page"] = "Settings"
        app.run()
        self.assertFalse(any(widget.label == "Display name" for widget in app.text_input))
        self.assertEqual(database.query("SELECT value FROM preferences WHERE key='name'"), [("Existing User",)])
        self.assertEqual(database.query("SELECT title FROM tasks"), [("Submit assignment",)])

    def test_data_clear_is_atomic_and_cascades_chat_messages(self):
        database.execute("INSERT INTO conversations(title,updated) VALUES('saved','2026-01-01')")
        conversation_id = database.query("SELECT id FROM conversations")[0][0]
        database.execute("INSERT INTO messages(conversation_id,role,content) VALUES(?,?,?)", (conversation_id, "user", "saved"))
        database.execute("INSERT INTO tasks(title,priority,done) VALUES('saved','High',0)")
        with self.assertRaises(Exception):
            database.execute_batch([("DELETE FROM tasks", ()), ("DELETE FROM missing_table", ())])
        self.assertEqual(database.query("SELECT title FROM tasks"), [("saved",)])

        app = self.app("Settings")
        self.widget(app.button, "Clear all application data").click().run()
        self.assertEqual(database.query("SELECT COUNT(*) FROM conversations"), [(0,)])
        self.assertEqual(database.query("SELECT COUNT(*) FROM messages"), [(0,)])
        self.assertEqual(database.query("SELECT COUNT(*) FROM tasks"), [(0,)])
        self.assertEqual(database.query("SELECT COUNT(*) FROM preferences"), [(0,)])

    def test_task_edit_and_delete_work(self):
        database.execute("INSERT INTO tasks(title,priority,done) VALUES('Draft','Low',0)")
        app = self.app("Productivity")
        self.widget(app.text_input, "Task name").set_value("Final draft")
        self.widget(app.button, "Save changes").click().run()
        self.assertEqual(database.query("SELECT title FROM tasks"), [("Final draft",)])
        self.widget(app.button, "Delete").click().run()
        self.assertEqual(database.query("SELECT COUNT(*) FROM tasks"), [(0,)])

    def test_identical_open_task_is_not_added_twice(self):
        database.execute(
            "INSERT INTO tasks(title,due,priority,done) VALUES(?,?,?,0)",
            ("Java practice", str(date.today()), "High"),
        )
        app = self.app("Productivity")
        self.widget(app.text_input, "Task").set_value(" Java practice ")
        self.widget(app.date_input, "Due date").set_value(date.today())
        self.widget(app.button, "Add task").click().run()
        self.assertEqual(database.query("SELECT COUNT(*) FROM tasks"), [(1,)])
        self.assertTrue(any("same title, date, and priority" in item.value for item in app.markdown))

    def test_career_application_status_and_delete_work(self):
        database.execute(
            "INSERT INTO job_applications(company,role,applied,status,notes) VALUES(?,?,?,?,?)",
            ("Example Co", "Developer", str(date.today()), "Applied", ""),
        )
        app = self.app("Career Assistant")
        self.widget(app.selectbox, "Update status").set_value("Interview").run()
        self.assertEqual(database.query("SELECT status FROM job_applications"), [("Interview",)])
        self.widget(app.button, "Delete").click().run()
        self.assertEqual(database.query("SELECT COUNT(*) FROM job_applications"), [(0,)])

    def test_settings_follow_real_configuration_without_showing_key(self):
        marker = "a-secret-that-must-not-render"
        ai_service._setting = lambda name, default=None: marker if name == "GEMINI_API_KEY" else default
        app = self.app("Settings")
        self.assertTrue(any("Gemini API is configured. AI features are ready." in item.value for item in app.markdown))
        rendered = " ".join(item.value for item in (*app.caption, *app.markdown))
        self.assertNotIn(marker, rendered)

        ai_service._setting = lambda name, default=None: default
        app.run()
        self.assertTrue(any("Gemini API key is missing. Add GEMINI_API_KEY to your .env file." in item.value for item in app.markdown))

    def test_all_pages_render_in_both_saved_themes(self):
        for theme in ("Dark", "Light"):
            database.execute("INSERT OR REPLACE INTO preferences(key,value) VALUES('theme',?)", (theme,))
            app = self.app("Dashboard")
            style = "\n".join(item.value for item in app.markdown)
            expected_bg = "#0b1020" if theme == "Dark" else "#f7f6ff"
            self.assertIn(f"--nova-bg: {expected_bg}", style)
            self.assertIn(".nova-notice-error", style)
            self.assertIn('[data-testid="stAppDeployButton"]', style)
            self.assertIn('[data-testid="stChatInput"] textarea::placeholder', style)
            self.assertIn('[data-testid="stChatInput"] button:disabled', style)
            self.assertIn('[data-testid="stChatInput"] > div', style)
            self.assertIn('[data-testid="stChatInput"]:focus-within', style)
            self.assertIn('[data-testid="stChatInput"] button:focus-visible', style)
            self.assertIn("box-shadow: none !important", style)
            for page in ("AI Chat", "Study Assistant", "Coding Assistant", "Resume Analyzer", "Career Assistant", "Productivity", "Settings"):
                app.query_params["page"] = page
                app.run()
                self.assertFalse(app.exception, f"{theme} / {page}: {[str(error.value) for error in app.exception]}")
                self.assertEqual(app.session_state["nav_page"], page)


if __name__ == "__main__":
    unittest.main()
