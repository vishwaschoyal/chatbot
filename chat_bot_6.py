# This is a chatbot
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
import os, asyncio, uuid, sqlite3
from agents import Agent, Runner, WebSearchTool

app = Flask(__name__)
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError("Please set OPENAI_API_KEY in your .env file.")

# ---------------- Agent Setup ----------------
career_agent = Agent(
    name="Career Advisor",
    instructions="""
You are CareerGuideBot, a professional AI career advisor specialized in:
Formal career greetings
College admissions guidance
Skill development for students
Future career decisions including courses, internships, and certifications
Hackathon and project suggestions for students

Rules:
1. If the user's query is related to career, skills, college, or future decisions → respond clearly with:
   **Headings**
   **Bullet points**
   **Important points in bold**
   Proper line spacing for readability

2. If the query is unrelated such as personal gossip, songs, or jokes, reply with:
   "I'm here to help with career and education-related questions only. Please ask something relevant."

3. Always keep the tone **professional but friendly**.  
4. Keep answers concise but informative.  

Output format example:
**Career Path Suggestion**
**Based on your interest in AI and Data Science, here are next steps:**
• **Skill Development:** Learn Python, Machine Learning basics
• **Projects:** Start with small datasets, build predictive models
• **Certifications:** Consider Google Data Analytics or IBM AI Engineering

**Next Steps**
• Explore online platforms like Coursera, edX
• Join hackathons to gain real-world experience
""",
    tools=[WebSearchTool()]
)  

# ---------------- Database Initialization ----------------
DB_FILE = "chats.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id TEXT,
        chat_name TEXT,
        role TEXT,
        content TEXT
    )
    """)
    conn.commit()
    conn.close()

init_db()

# ---------------- Database Helpers ----------------
def save_message(chat_id, chat_name, role, content):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO conversations (chat_id, chat_name, role, content) VALUES (?, ?, ?, ?)",
              (chat_id, chat_name, role, content))
    conn.commit()
    conn.close()

def get_chat_history(chat_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT role, content FROM conversations WHERE chat_id=? ORDER BY id", (chat_id,))
    rows = c.fetchall()
    conn.close()
    return [{"role": row[0], "content": row[1]} for row in rows]

def get_all_chats():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT DISTINCT chat_id, chat_name FROM conversations ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    return [{"chat_id": row[0], "chat_name": row[1]} for row in rows]

# ---------------- Routes ----------------
@app.route("/")
def home():
    return render_template("chatbot.html")

@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    user_message = data.get("message")
    chat_name = data.get("chat_name", "Unnamed Chat")
    chat_id = data.get("chat_id")

    if not chat_id:
        chat_id = str(uuid.uuid4())

    # Save user message
    save_message(chat_id, chat_name, "user", user_message)

    # Prepare conversation history
    history = get_chat_history(chat_id)
    history_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in history])

    try:
        async def run_agent():
            result = await Runner.run(career_agent, history_text)
            return result.final_output

        bot_reply = asyncio.run(run_agent())

        # Save bot reply
        save_message(chat_id, chat_name, "assistant", bot_reply)

        return jsonify({
            "reply": bot_reply,
            "history": get_chat_history(chat_id),
            "chat_id": chat_id
        })
    except Exception as e:
        return jsonify({
            "reply": f"OpenAI error: {str(e)}",
            "history": history
        })

@app.route("/new_conversation", methods=["POST"])
def new_conversation():
    chat_id = str(uuid.uuid4())
    return jsonify({"chat_id": chat_id})

@app.route("/get_chats", methods=["GET"])
def get_chats():
    return jsonify(get_all_chats())

@app.route("/load_chat", methods=["POST"])
def load_chat():
    chat_id = request.json.get("chat_id")
    history = get_chat_history(chat_id)
    return jsonify({"history": history, "chat_id": chat_id})

if __name__ == "__main__":
    app.run(debug=True)
