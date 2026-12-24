
import os
import time
from itertools import chain
from datetime import datetime

from flask import Blueprint, jsonify, request, Response, stream_with_context
from google import genai
from google.genai import errors
from werkzeug.security import generate_password_hash, check_password_hash

from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    get_jwt_identity,
    set_refresh_cookies,
    get_jwt,
    unset_jwt_cookies
)

from sqlalchemy.dialects.postgresql import insert

from .extensions import db, limiter
from .models import User, Conversation, TokenBlocklist, Message


main = Blueprint("main", __name__)


# SIGNUP

@main.route("/signup", methods=["POST"])
def signup():

    data = request.get_json()

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request"}), 400

    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({
            "error": "Username and password are required"
        }), 400

    existing_user = User.query.filter_by(username=username).first()

    if existing_user:
        return jsonify({"error": "Username already exists"}), 409

    hashed_password = generate_password_hash(password)

    new_user = User(
        username=username,
        password_hash=hashed_password
    )

    try:
        db.session.add(new_user)
        db.session.commit()

        access_token = create_access_token(
            identity=str(new_user.id)
        )

        refresh_token = create_refresh_token(
            identity=str(new_user.id)
        )

        response = jsonify({
            "message": "Account created successfully",
            "access_token": access_token,
            "username": new_user.username
        })

        set_refresh_cookies(response, refresh_token)

        return response, 201

    except Exception:
        db.session.rollback()

        return jsonify({
            "error": "Could not create account"
        }), 500


# LOGIN

@main.route("/login", methods=["POST"])
def login():

    data = request.get_json()

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request"}), 400

    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({
            "error": "Username and password are required"
        }), 400

    user = User.query.filter_by(username=username).first()

    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({
            "error": "Invalid username or password"
        }), 401

    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    response = jsonify({
        "message": "Login Successful",
        "access_token": access_token,
        "username": user.username
    })

    set_refresh_cookies(response, refresh_token)

    return response, 200


# LOGOUT

@main.route("/logout", methods=["POST"])
@jwt_required(refresh=True)
def logout():

    jwt_data = get_jwt()
    jti = jwt_data["jti"]

    revoked_token = TokenBlocklist(jti=jti)

    try:
        db.session.add(revoked_token)
        db.session.commit()

        response = jsonify({
            "message": "Successfully logged out"
        })

        unset_jwt_cookies(response)

        return response, 200

    except Exception:
        db.session.rollback()

        return jsonify({
            "error": "Could not log out"
        }), 500


# REFRESH TOKEN

@main.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def gen_ref_token():

    jwt_data = get_jwt()
    old_jti = jwt_data["jti"]
    user_id = int(get_jwt_identity())

    new_access_token = create_access_token(identity=str(user_id))
    new_refresh_token = create_refresh_token(identity=str(user_id))

    statement = (
        insert(TokenBlocklist)
        .values(jti=old_jti)
        .on_conflict_do_nothing(index_elements=["jti"])
        .returning(TokenBlocklist.id)
    )

    try:
        claimed_id = db.session.execute(statement).scalar_one_or_none()

        if claimed_id is None:
            db.session.rollback()

            return jsonify({
                "message": "Refresh token has already been used"
            }), 401

        db.session.commit()

        response = jsonify({
            "message": "Refreshed Tokens",
            "access_token": new_access_token
        })

        set_refresh_cookies(response, new_refresh_token)

        return response, 200

    except Exception:
        db.session.rollback()

        return jsonify({
            "error": "Could not refresh tokens"
        }), 500


# GEMINI CONFIGURATION

api_key = os.getenv("GEMINI_API")
client = genai.Client(api_key=api_key)

models = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash"
]


# RETRY GEMINI API CALL

def retry_gemini_call(api_call, max_retries=3):

    retryable_errors = [408, 429, 500, 502, 503, 504]

    for attempt in range(max_retries + 1):

        try:
            return api_call()

        except errors.APIError as e:

            # Do not retry permanent errors
            if e.code not in retryable_errors:
                raise

            # Stop after maximum retries
            if attempt == max_retries:
                raise

            # Exponential backoff: 1, 2, 4 seconds
            wait_time = 2 ** attempt

            print(
                f"Gemini API error {e.code}. "
                f"Retrying in {wait_time} seconds. "
                f"Retry {attempt + 1}/{max_retries}",
                flush=True
            )

            time.sleep(wait_time)


# SUMMARIZE CONVERSATION

def summarize_conversation(existing_summary, messages):

    summarization_prompt = f"""
You are a conversation memory assistant.

Your task is to create an updated summary of a conversation.

Previous summary:
{existing_summary if existing_summary else "No previous summary exists."}

New messages to include:
"""

    for message in messages:

        summarization_prompt += (
            f"\n{message.role}: {message.content}"
        )

    summarization_prompt += """

Create one updated, concise summary that preserves:

- Important facts and information
- Names and relationships between people
- User preferences and requirements
- Decisions and conclusions
- Important context needed for future questions
- Unresolved tasks or questions

Do not invent information.
Do not answer the conversation's questions.
Preserve the meaning of the previous summary.
Return only the updated summary.
"""

    # Try the configured Gemini models
    for model_name in models:

        try:
            print(
                f"Summarizing conversation using: {model_name}",
                flush=True
            )

            # Call Gemini with retry support
            response = retry_gemini_call(
                lambda: client.models.generate_content(
                    model=model_name,
                    contents=summarization_prompt
                )
            )

            if not response.text or not response.text.strip():
                raise ValueError("Gemini returned an empty summary")

            return response.text.strip()

        except errors.APIError as e:

            print(
                f"Summarization failed using {model_name}: {e}",
                flush=True
            )

            # Try the next model for unavailable model or exhausted
            # temporary errors
            if e.code in [404, 408, 429, 500, 502, 503, 504]:
                continue

            raise

    raise Exception(
        "All Gemini models failed to summarize the conversation"
    )


# ASK GEMINI

@main.route("/ask", methods=["POST"])
@jwt_required()
# @limiter.limit("2 per minute")
def ask_gem():

    data = request.get_json()

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 400

    prompt = data.get("prompt")

    if not isinstance(prompt, str) or not prompt.strip():
        return jsonify({"error": "Prompt is required"}), 400

    prompt = prompt.strip()

    conversation_id = data.get("conversation_id")

    try:
        conversation_id = int(conversation_id)

    except (ValueError, TypeError):
        return jsonify({"error": "Invalid conversation ID"}), 400

    if conversation_id <= 0:
        return jsonify({"error": "Invalid conversation ID"}), 400

    user_id = int(get_jwt_identity())

    conversation = Conversation.query.filter_by(
        id=conversation_id,
        user_id=user_id
    ).first()

    if conversation is None:
        return jsonify({"error": "Conversation not found"}), 404

    # Retrieve messages not yet included in the summary
    unsummarized_messages = Message.query.filter(
        Message.conversation_id == conversation_id,
        Message.id > (
            conversation.summary_through_message_id or 0
        )
    ).order_by(
        Message.id.asc()
    ).all()

    # Keep all previous messages as the initial context
    messages_to_summarize = []
    recent_messages = unsummarized_messages
    context_messages = unsummarized_messages

    existing_summary = conversation.summary

    # Check whether summarization is needed
    if len(unsummarized_messages) >= 20:

        # Keep the latest 10 messages unchanged
        summarize_count = len(unsummarized_messages) - 10

        # Make sure we summarize complete user-assistant turns
        if summarize_count % 2 != 0:
            summarize_count -= 1

        messages_to_summarize = unsummarized_messages[:summarize_count]

        recent_messages = unsummarized_messages[summarize_count:]

        if messages_to_summarize:

            try:
                # Generate an updated summary
                updated_summary = summarize_conversation(
                    existing_summary,
                    messages_to_summarize
                )

                # Save the updated summary and checkpoint
                conversation.summary = updated_summary

                conversation.summary_through_message_id = (
                    messages_to_summarize[-1].id
                )

                db.session.commit()

                print(
                    "Conversation summary updated successfully",
                    flush=True
                )

                # Use only the recent messages after successful summarization
                context_messages = recent_messages

            except Exception as e:

                db.session.rollback()

                print(
                    f"Could not update conversation summary: {e}",
                    flush=True
                )

                # Keep the previous summary and all original messages
                conversation = Conversation.query.filter_by(
                    id=conversation_id,
                    user_id=user_id
                ).first()

                context_messages = unsummarized_messages

    # Set the title if it is still New Chat
    if conversation.title == "New Chat":

        first_user_message = Message.query.filter_by(
            conversation_id=conversation_id,
            role="user"
        ).order_by(
            Message.id.asc()
        ).first()

        title_source = (
            first_user_message.content
            if first_user_message
            else prompt
        )

        if len(title_source) > 50:
            conversation.title = title_source[:47].rstrip() + "..."
        else:
            conversation.title = title_source

    # Save the new user's message only after summarization
    new_message = Message(
        conversation_id=conversation_id,
        role="user",
        content=prompt
    )

    try:
        conversation.updated_at = datetime.utcnow()

        db.session.add(new_message)
        db.session.commit()

    except Exception:
        db.session.rollback()

        return jsonify({
            "error": "Could not save message"
        }), 500

    # Build Gemini conversation history
    conversation_history = []

    # Include the conversation summary as context
    if conversation.summary:

        conversation_history.append({
            "role": "user",
            "parts": [
                {
                    "text": (
                        "Here is a summary of the earlier conversation. "
                        "Use it as background context for the following messages:\n\n"
                        + conversation.summary
                    )
                }
            ]
        })

    # Include previous messages that were not summarized
    for message in context_messages:

        role = "model" if message.role == "assistant" else "user"

        conversation_history.append({
            "role": role,
            "parts": [
                {"text": message.content}
            ]
        })

    # Include the newly saved prompt
    conversation_history.append({
        "role": "user",
        "parts": [
            {"text": new_message.content}
        ]
    })

    # Generate and stream the assistant's response
    def generate():

        retryable_errors = [408, 429, 500, 502, 503, 504]

        for model_name in models:

            # Each model attempt gets a fresh list
            assistant_chunks = []
            received_text = False

            try:
                print(f"Trying model: {model_name}", flush=True)

                # Open the stream and retrieve its first chunk.
                # This allows retrying errors that happen before
                # any response text is sent to the user.
                def open_stream():

                    response = client.models.generate_content_stream(
                        model=model_name,
                        contents=conversation_history
                    )

                    stream_iterator = iter(response)

                    first_chunk = next(stream_iterator, None)

                    return stream_iterator, first_chunk

                stream_iterator, first_chunk = retry_gemini_call(
                    open_stream
                )

                # Process the first chunk and the remaining stream
                chunks = chain(
                    (first_chunk,) if first_chunk is not None else (),
                    stream_iterator
                )

                for chunk in chunks:

                    if chunk.text:

                        received_text = True

                        # Collect text for PostgreSQL
                        assistant_chunks.append(chunk.text)

                        print(
                            "CHUNK RECEIVED:",
                            chunk.text,
                            flush=True
                        )

                        # Format chunk as SSE data
                        chunk_text = (
                            chunk.text
                            .replace("\r\n", "\n")
                            .replace("\r", "\n")
                        )

                        sse_data = "\n".join(
                            f"data: {line}"
                            for line in chunk_text.split("\n")
                        )

                        # Send chunk to React
                        yield sse_data + "\n\n"

                # Combine all collected chunks into one string
                assistant_response = "".join(assistant_chunks)

                # Save the complete assistant response
                if assistant_response:

                    assistant_message = Message(
                        conversation_id=conversation_id,
                        role="assistant",
                        content=assistant_response
                    )

                    try:
                        db.session.add(assistant_message)
                        db.session.commit()

                    except Exception as e:
                        db.session.rollback()

                        print(
                            f"Could not save assistant message: {e}",
                            flush=True
                        )

                        yield (
                            "data: Response generated but could not be saved.\n\n"
                        )

                        return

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

                # Try the next model only if no text was streamed
                if not received_text and e.code in retryable_errors + [404]:
                    continue

                # Save any partial response already received
                if assistant_chunks:

                    assistant_response = "".join(assistant_chunks)

                    try:
                        assistant_message = Message(
                            conversation_id=conversation_id,
                            role="assistant",
                            content=assistant_response
                        )

                        db.session.add(assistant_message)
                        db.session.commit()

                    except Exception as save_error:
                        db.session.rollback()

                        print(
                            f"Could not save partial assistant message: {save_error}",
                            flush=True
                        )

                yield (
                    "data: Response interrupted. Please try again.\n\n"
                )

                return

            except Exception as e:

                db.session.rollback()

                print(
                    f"Unexpected error: {e}",
                    flush=True
                )

                yield (
                    "data: Something went wrong. Please try again.\n\n"
                )

                return

        # All models failed before producing text
        yield (
            "data: Both AI models are currently unavailable. "
            "Please try again later.\n\n"
        )

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )


# CREATE CONVERSATION

@main.route("/conversations", methods=["POST"])
@jwt_required()
def create_conversation():

    user_id = int(get_jwt_identity())

    new_conversation = Conversation(
        user_id=user_id,
        title="New Chat"
    )

    try:
        db.session.add(new_conversation)
        db.session.commit()

        return jsonify({
            "message": "Conversation created successfully",
            "conversation_id": new_conversation.id,
            "title": new_conversation.title
        }), 201

    except Exception:
        db.session.rollback()

        return jsonify({
            "error": "Could not create conversation"
        }), 500


# GET CONVERSATIONS

@main.route("/conversations", methods=["GET"])
@jwt_required()
def get_conversations():

    user_id = int(get_jwt_identity())

    conversations = Conversation.query.filter_by(
        user_id=user_id
    ).order_by(
        Conversation.updated_at.desc()
    ).all()

    # Fix titles of older conversations still named New Chat
    titles_updated = False

    for conversation in conversations:

        if conversation.title == "New Chat":

            first_user_message = Message.query.filter_by(
                conversation_id=conversation.id,
                role="user"
            ).order_by(
                Message.id.asc()
            ).first()

            if first_user_message:

                title_source = first_user_message.content

                if len(title_source) > 50:
                    conversation.title = title_source[:47].rstrip() + "..."
                else:
                    conversation.title = title_source

                titles_updated = True

    if titles_updated:
        try:
            db.session.commit()

        except Exception:
            db.session.rollback()

            return jsonify({
                "error": "Could not update conversation titles"
            }), 500

    return jsonify([
        {
            "id": conversation.id,
            "title": conversation.title,
            "created_at": conversation.created_at.isoformat(),
            "updated_at": conversation.updated_at.isoformat()
        }
        for conversation in conversations
    ]), 200


# GET MESSAGES OF A CONVERSATION

@main.route("/conversations/<int:conversation_id>/messages", methods=["GET"])
@jwt_required()
# @limiter.limit("2 per minute")
def get_conversation_messages(conversation_id):

    user_id = int(get_jwt_identity())

    conversation = Conversation.query.filter_by(
        id=conversation_id,
        user_id=user_id
    ).first()

    if conversation is None:
        return jsonify({"error": "Conversation not found"}), 404

    messages = Message.query.filter_by(
        conversation_id=conversation_id
    ).order_by(
        Message.created_at.asc(),
        Message.id.asc()
    ).all()

    return jsonify({
        "conversation_id": conversation_id,
        "messages": [
            {
                "id": message.id,
                "role": message.role,
                "content": message.content,
                "created_at": message.created_at.isoformat()
            }
            for message in messages
        ]
    }), 200
