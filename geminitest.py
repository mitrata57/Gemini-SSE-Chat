import os
from flask import Flask, request ,Response , stream_with_context
from dotenv import load_dotenv
from google import genai 
from flask_cors import CORS
from google.genai import errors
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

load_dotenv()
api_key = os.getenv("GEMINI_API")
client = genai.Client(api_key=api_key)

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = (
    f"postgresql+psycopg://{os.getenv('DB_USER')}:"
    f"{os.getenv('DB_PASSWORD')}@"
    f"{os.getenv('DB_HOST')}:"
    f"{os.getenv('DB_PORT')}/"
    f"{os.getenv('DB_NAME')}"
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
migrate = Migrate(app, db)

CORS(app)

models = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash"
]

@app.route("/ask", methods=["POST"])
def ask_gem():

    data = request.get_json()

    if not data or not data.get("prompt", "").strip():
        return {"error": "Prompt is required"}, 400

    prompt = data["prompt"].strip()

    def generate():

        for model_name in models:

            try:
                print(f"Trying model: {model_name}", flush=True)

                response = client.models.generate_content_stream(
                    model=model_name,
                    contents=prompt
                )

                for chunk in response:
                    if chunk.text:

                        print("CHUNK RECEIVED:",chunk.text, flush=True)

                        chunk_text = (
                            chunk.text
                            .replace("\r\n", "\n")
                            .replace("\r", "\n")
                        )

                        sse_data = "\n".join(
                            f"data: {line}"
                            for line in chunk_text.split("\n")
                        )

                        yield sse_data + "\n\n"

                print(
                    f"Model completed: {model_name}",
                    flush=True
                )

                return

            except errors.APIError as e:

                print(
                    f"{model_name} failed: {e}",
                    flush=True
                )

                if e.code in [404, 429, 503]:
                    continue

                yield (
                    "data: Request failed. Please try again.\n\n"
                )
                return

            except Exception as e:

                print(
                    f"Unexpected error: {e}",
                    flush=True
                )

                yield (
                    "data: Something went wrong. Please try again.\n\n"
                )
                return

        # Both models failed
        yield (
            "data: Both AI models are currently unavailable. "
            "Please try again later.\n\n"
        )

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
        }
    )

if __name__ == "__main__":
    app.run(debug=True)
