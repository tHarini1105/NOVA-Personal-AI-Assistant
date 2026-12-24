import json
import os
import re
import random
import unicodedata

from dotenv import load_dotenv

load_dotenv()


def _setting(name, default=None):
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st

        return st.secrets.get(name, default)
    except Exception:
        return default


def _api_key():
    value = _setting("GEMINI_API_KEY")
    return value.strip() if isinstance(value, str) and value.strip() else None


def configured():
    """Return whether the same non-empty key used by AI calls is available."""
    return _api_key() is not None


def _missing_key_message():
    return (
        "**Gemini isn’t configured yet.** Add `GEMINI_API_KEY=...` to your `.env` file, "
        "restart Nova, and try again. Your local tasks and study data still work without an API key."
    )


def _api_error(exc):
    return (
        "Nova couldn’t reach Gemini. Check your API key and connection, then try again. "
        f"\n\nDetails: `{type(exc).__name__}`"
    )


def ask(
    prompt,
    system=(
        "You are Nova, a helpful personal assistant. Distinguish verified facts from suggestions, "
        "acknowledge uncertainty, and never claim you performed an action you did not perform."
    ),
):
    key = _api_key()
    if not key:
        return _missing_key_message()
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(
            api_key=key,
            http_options=types.HttpOptions(timeout=45000),
        )
        result = client.models.generate_content(
            model=_setting("GEMINI_MODEL", "gemini-2.5-flash"),
            contents=f"{system}\n\n{prompt}",
        )
        return result.text or "Nova received an empty response. Please try again."
    except Exception as exc:
        return _api_error(exc)


def chat_reply(messages):
    """Send a bounded, role-aware conversation to Gemini."""
    key = _api_key()
    if not key:
        return _missing_key_message()
    if not messages:
        return "Send a message to start the conversation."
    try:
        from google import genai
        from google.genai import types

        context = messages[-31:]
        history = [
            types.Content(
                role="model" if role == "assistant" else "user",
                parts=[types.Part.from_text(text=content)],
            )
            for role, content in context[:-1]
        ]
        client = genai.Client(
            api_key=key,
            http_options=types.HttpOptions(timeout=45000),
        )
        chat = client.chats.create(
            model=_setting("GEMINI_MODEL", "gemini-2.5-flash"),
            history=history,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are Nova, a thoughtful personal AI assistant. Answer clearly and concisely, "
                    "use conversation context, and acknowledge uncertainty. Distinguish suggestions "
                    "from verified facts and do not claim to have performed actions you did not perform."
                )
            ),
        )
        result = chat.send_message(context[-1][1])
        return result.text or "Nova received an empty response. Please try again."
    except Exception as exc:
        return _api_error(exc)


def _question_key(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def _validate_quiz(data, count, recent_questions=()):
    questions = data.get("questions") if isinstance(data, dict) else None
    if not isinstance(questions, list) or len(questions) != count:
        raise ValueError("wrong question count")
    seen = {_question_key(text) for text in recent_questions if isinstance(text, str)}
    for question in questions:
        if not isinstance(question, dict):
            raise ValueError("invalid question")
        prompt = question.get("question")
        options = question.get("options")
        explanation = question.get("explanation")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("empty question")
        key = _question_key(prompt)
        if key in seen:
            raise ValueError("duplicate or recently asked question")
        seen.add(key)
        if not isinstance(options, dict) or set(options) != {"A", "B", "C", "D"}:
            raise ValueError("invalid options")
        if any(not isinstance(options[key], str) or not options[key].strip() for key in "ABCD"):
            raise ValueError("empty option")
        if len({_question_key(options[key]) for key in "ABCD"}) != 4:
            raise ValueError("duplicate answer options")
        if question.get("answer") not in options:
            raise ValueError("invalid answer")
        if not isinstance(explanation, str) or not explanation.strip():
            raise ValueError("empty explanation")
    return questions


_FALLBACK_BANKS = {
    "python": [
        ("Which Python type stores an integer?", ["int", "str", "list", "dict"], "int", "The int type represents whole numbers."),
        ("What does len([4, 7, 9]) return?", ["2", "3", "4", "9"], "3", "The list contains three items."),
        ("Which keyword defines a function in Python?", ["func", "def", "function", "method"], "def", "Python functions are declared with def."),
        ("What is the result of 7 // 2 in Python?", ["3", "3.5", "4", "1"], "3", "The // operator performs floor division."),
        ("Which collection stores key-value pairs?", ["tuple", "set", "dict", "list"], "dict", "A dictionary maps keys to values."),
        ("Which value represents the absence of a value in Python?", ["None", "null", "void", "empty"], "None", "Python uses None for the absence of a value."),
        ("Which statement starts a conditional branch in Python?", ["if", "when", "case", "check"], "if", "The if statement evaluates a condition."),
        ("What does list.append(x) do?", ["Adds x to the end", "Sorts the list", "Removes x", "Copies the list"], "Adds x to the end", "append adds one item at the end of a list."),
    ],
    "java": [
        ("Which Java type stores a whole number?", ["int", "String", "boolean", "char"], "int", "The int primitive stores whole numbers."),
        ("At what index does a Java array begin?", ["0", "1", "-1", "It varies"], "0", "Java arrays use zero-based indexing."),
        ("Which keyword creates an object in Java?", ["new", "make", "class", "create"], "new", "The new keyword creates an object instance."),
        ("Which method is the usual Java program entry point?", ["main", "start", "run", "init"], "main", "Java applications commonly begin in main."),
        ("Which keyword declares a class in Java?", ["class", "object", "type", "struct"], "class", "The class keyword declares a class."),
        ("Which type represents true or false in Java?", ["boolean", "bit", "bool", "flag"], "boolean", "Java uses boolean values for true and false."),
        ("What does an array's length describe?", ["Its number of elements", "Its largest value", "Its memory address", "Its element type"], "Its number of elements", "The length is the fixed number of slots in the array."),
        ("Which symbol ends most Java statements?", [";", ":", ".", ","], ";", "Most Java statements end with a semicolon."),
    ],
    "math": [
        ("What is 12 × 8?", ["96", "86", "108", "92"], "96", "12 multiplied by 8 equals 96."),
        ("What is the value of 3²?", ["9", "6", "8", "12"], "9", "3 squared is 3 × 3, which is 9."),
        ("Which fraction is equivalent to 1/2?", ["2/4", "2/3", "3/5", "1/3"], "2/4", "Multiplying numerator and denominator by 2 gives 2/4."),
        ("What is the perimeter of a square with side 5?", ["20", "25", "10", "15"], "20", "A square has four equal sides, so 4 × 5 = 20."),
        ("What is 15% of 200?", ["30", "15", "20", "45"], "30", "0.15 × 200 equals 30."),
        ("What is the mean of 2, 4, and 9?", ["5", "4", "6", "15"], "5", "The sum is 15, and 15 ÷ 3 = 5."),
    ],
    "data structures": [
        ("Which structure follows last-in, first-out order?", ["Stack", "Queue", "Tree", "Graph"], "Stack", "A stack removes the most recently added item first."),
        ("Which structure commonly follows first-in, first-out order?", ["Queue", "Stack", "Tree", "Heap"], "Queue", "A queue removes the earliest item first."),
        ("Which structure stores values in indexed positions?", ["Array", "Stack", "Queue", "Graph"], "Array", "Arrays expose elements by their index."),
        ("What does a binary search tree organize at each node?", ["Smaller values left and larger values right", "Only duplicate values", "Items by insertion time", "Random values with no rule"], "Smaller values left and larger values right", "A binary search tree uses ordered child values."),
        ("Which traversal visits a node before its children?", ["Preorder", "Inorder", "Postorder", "Level order"], "Preorder", "Preorder traversal visits the node first."),
        ("Which structure is suited to modeling connections between locations?", ["Graph", "Stack", "Array only", "Scalar"], "Graph", "Graphs model vertices and their relationships."),
    ],
    "operating systems": [
        ("What is a process?", ["A running program", "A storage device", "A source code comment", "A network cable"], "A running program", "An operating system manages running program instances as processes."),
        ("What does virtual memory provide?", ["An address space backed by memory and storage", "Extra CPU cores", "A faster keyboard", "A replacement for files"], "An address space backed by memory and storage", "Virtual memory maps process addresses to physical memory and may use storage."),
        ("Which scheduler decides which ready process runs next?", ["CPU scheduler", "File parser", "Linker", "Compiler"], "CPU scheduler", "The CPU scheduler selects a ready process for execution."),
        ("What is a deadlock?", ["Processes wait indefinitely for resources held by one another", "A process completes successfully", "A disk is formatted", "A network sends a packet"], "Processes wait indefinitely for resources held by one another", "Circular resource waits can prevent progress."),
        ("What does a file system organize?", ["Files and directories", "CPU instructions only", "Screen pixels", "Network routes only"], "Files and directories", "File systems organize stored data into files and directories."),
        ("What is a context switch?", ["The CPU changes from one process or thread to another", "A file changes its name", "A program compiles", "A memory cell is erased"], "The CPU changes from one process or thread to another", "The OS saves one execution context and restores another."),
    ],
    "dbms": [
        ("What does a primary key identify?", ["A row uniquely", "A database server", "A table's color", "A query's author"], "A row uniquely", "A primary key uniquely identifies each row in a table."),
        ("Which SQL command reads rows from a table?", ["SELECT", "UPDATE", "DROP", "INSERT"], "SELECT", "SELECT retrieves data from tables."),
        ("What does a foreign key represent?", ["A reference to a key in another or the same table", "A password", "A duplicate column", "A backup file"], "A reference to a key in another or the same table", "Foreign keys express relationships between rows."),
        ("Which ACID property means a transaction is all-or-nothing?", ["Atomicity", "Consistency", "Isolation", "Durability"], "Atomicity", "Atomicity prevents partial transaction completion."),
        ("Why is normalization used?", ["To reduce redundancy and update anomalies", "To encrypt all values", "To remove every relationship", "To sort each table alphabetically"], "To reduce redundancy and update anomalies", "Normalization structures data to reduce repeated facts and anomalies."),
        ("Which SQL command adds a new row?", ["INSERT", "SELECT", "GRANT", "COMMIT"], "INSERT", "INSERT adds rows to a table."),
    ],
    "computer networks": [
        ("What does DNS commonly translate?", ["Domain names to IP addresses", "Text to images", "Files to folders", "Passwords to usernames"], "Domain names to IP addresses", "DNS resolves names to network addresses."),
        ("Which protocol is commonly used to load secure web pages?", ["HTTPS", "FTP only", "SMTP", "ARP"], "HTTPS", "HTTPS protects HTTP traffic with TLS."),
        ("What does a router do?", ["Forwards packets between networks", "Stores web pages permanently", "Compiles source code", "Assigns file permissions"], "Forwards packets between networks", "Routers forward traffic between networks."),
        ("What is an IP address used for?", ["Identifying a network interface for communication", "Naming a Java variable", "Encrypting a hard drive", "Measuring screen size"], "Identifying a network interface for communication", "IP addresses identify endpoints at the network layer."),
        ("Which transport protocol provides ordered reliable delivery?", ["TCP", "UDP", "DNS", "ICMP"], "TCP", "TCP provides reliable, ordered byte-stream delivery."),
        ("What is a packet?", ["A formatted unit of data sent over a network", "A database table", "A CPU register", "A programming loop"], "A formatted unit of data sent over a network", "Network protocols transmit data in packets."),
    ],
}


def _fallback_quiz(topic, count, recent_questions=()):
    normalized = topic.casefold()
    bank = next((items for subject, items in _FALLBACK_BANKS.items() if re.search(rf"(?<!\w){re.escape(subject)}(?!\w)", normalized)), None)
    if bank is None:
        return None
    recent = {_question_key(q) for q in recent_questions}
    available = [item for item in bank if _question_key(item[0]) not in recent]
    random.shuffle(available)
    chosen = available[:count]
    if not chosen:
        # The bank may be exhausted; reusing old items is the last resort.
        chosen = list(bank)
        random.shuffle(chosen)
        chosen = chosen[:count]
    questions = []
    for prompt, values, correct, explanation in chosen:
        options = list(values)
        random.shuffle(options)
        labels = "ABCD"
        mapped = dict(zip(labels, options))
        questions.append({"question": prompt, "options": mapped, "answer": labels[options.index(correct)], "explanation": explanation})
    random.shuffle(questions)
    return questions


def generate_quiz(topic, difficulty, count=5, recent_questions=None):
    """Return validated questions and optional source/status text.

    Gemini is called for every request. Fallback questions are clearly labeled;
    repeat avoidance is best effort across sessions and cannot guarantee uniqueness.
    """
    recent_questions = list(recent_questions or [])
    if not isinstance(topic, str) or not topic.strip():
        return None, "Enter a topic to generate a quiz."
    if not isinstance(count, int) or count < 1 or count > 20:
        return None, "Quiz question count must be between 1 and 20."
    key = _api_key()
    failure = "Gemini isn’t configured."
    if key:
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(
                api_key=key,
                http_options=types.HttpOptions(timeout=45000),
            )
            recent = "\n".join(f"- {item}" for item in recent_questions[-30:]) or "(none recorded)"
            prompt = (
                f"Create exactly {count} {difficulty} multiple choice questions about {topic.strip()}. "
                "Generate fresh questions on every request. Vary the concepts, scenarios, wording, and "
                "cognitive demand while staying within the selected difficulty. "
                "Do not repeat or paraphrase any question from the recent list below. Keep all questions "
                "distinct within this quiz. Use reliable established facts. Each question must have exactly "
                "one correct answer and a clear explanation.\nRecently asked questions:\n"
                f"{recent}\n"
                'Return only JSON: {"questions":[{"question":"...","options":{"A":"...",'
                '"B":"...","C":"...","D":"..."},"answer":"A","explanation":"..."}]}'
            )
            result = client.models.generate_content(
                model=_setting("GEMINI_MODEL", "gemini-2.5-flash"),
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            raw = (result.text or "").strip()
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE)
            questions = _validate_quiz(json.loads(raw), count, recent_questions)
            random.shuffle(questions)
            questions = _shuffle_options(questions)
            return questions, None
        except Exception as exc:
            failure = f"Gemini quiz generation failed ({type(exc).__name__})."
    fallback = _fallback_quiz(topic.strip(), count, recent_questions)
    if fallback:
        return fallback, f"Fallback question bank used. {failure} Questions are varied, but uniqueness cannot be guaranteed."
    return None, f"{failure} No fallback questions are available for this topic. Try Python, Java, math, data structures, operating systems, DBMS, or computer networks."


def _shuffle_options(questions):
    shuffled = []
    for question in questions:
        pairs = list(question["options"].items())
        correct_value = question["options"][question["answer"]]
        random.shuffle(pairs)
        options = dict(zip("ABCD", [value for _, value in pairs]))
        answer = next(label for label, value in options.items() if value == correct_value)
        shuffled.append({**question, "options": options, "answer": answer})
    return shuffled
