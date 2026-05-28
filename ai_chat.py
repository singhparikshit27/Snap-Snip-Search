# ai_chat.py

import os
from together import Together

# Initialize client (reads TOGETHER_API_KEY from environment)
client = Together()

# Use model from env or fallback
MODEL = os.getenv("TOGETHER_MODEL", "meta-llama/Llama-3.3-70B-Instruct-Turbo")

def chat_with_bot(user_input, history=None):
    """
    Send `user_input` + optional `history` to Together AI chat-completions.
    Returns (reply, updated_history).
    """
    if history is None:
        history = [{"role": "system", "content": "You are a smart, helpful assistant."}]

    history.append({"role": "user", "content": user_input})

    try:
        # Truncate history if too long (prevent token overflow)
        if len(history) > 20:
            history = history[-20:]

        response = client.chat.completions.create(
            model=MODEL,
            messages=history,
            stream=False
        )

        reply = response.choices[0].message.content
        history.append({"role": "assistant", "content": reply})
        return reply, history

    except Exception as e:
        return f"❌ AI Error: {str(e)}", history

if __name__ == "__main__":
    history = None
    print("=== Together.ai Chatbot Test ===")
    while True:
        user = input("You: ").strip()
        if user.lower() in ("exit", "quit"):
            print("Exiting test.")
            break
        reply, history = chat_with_bot(user, history)
        print("AI:", reply)
