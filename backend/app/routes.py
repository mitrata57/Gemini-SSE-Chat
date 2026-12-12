import os
from flask import Blueprint, jsonify , request, Response, stream_with_context
from google import genai
from google.genai import errors
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import( create_access_token ,
                               create_refresh_token, jwt_required, get_jwt_identity ,
                               set_refresh_cookies, get_jwt , unset_jwt_cookies )
from .extensions import db
from .models import User, Conversation , TokenBlocklist , Message
from sqlalchemy.dialects.postgresql import insert

main = Blueprint("main", __name__)

@main.route("/signup", methods=["POST"])
def signup():
    data = request.get_json()
    if not data:
        return jsonify({"error":"Invalid Request"}),400
    
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400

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
            identity =str(new_user.id)
        )

        response = jsonify({
            "message": "Account created successfully",
            "access_token": access_token,
            "username": new_user.username
        })
        set_refresh_cookies(response, refresh_token)
        return response , 201
    
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Could not create account"}), 500
        
@main.route("/login", methods=["POST"])
def login():

    data = request.get_json()

    if not data:
        return jsonify({"error": "Invalid request"}), 400

    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400

    user = User.query.filter_by(username=username).first()

    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({"error": "Invalid username or password"}), 401

    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity =str(user.id))

    response = jsonify({
                "message": "Login Successful",
                "access_token": access_token,
                "username": user.username
                })
    set_refresh_cookies(response, refresh_token)
    
    return response , 200



@main.route("/logout", methods=["POST"])
@jwt_required(refresh=True)
def logout():

    jwt_data = get_jwt()
    jti = jwt_data["jti"]

    revoked_token = TokenBlocklist(jti=jti)

    db.session.add(revoked_token)
    db.session.commit()

    response = jsonify({
        "message": "Successfully logged out"
    })

    unset_jwt_cookies(response)

    return response, 200



@main.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def gen_ref_token():

    # Get the current refresh token's information
    jwt_data = get_jwt()
    old_jti = jwt_data["jti"]
    user_id = int(get_jwt_identity())

    # Generate new tokens
    new_access_token = create_access_token(identity=str(user_id))
    new_refresh_token = create_refresh_token(identity=str(user_id))

    # Atomically revoke the old refresh token
    statement = (
        insert(TokenBlocklist)
        .values(jti=old_jti)
        .on_conflict_do_nothing(index_elements=["jti"])
        .returning(TokenBlocklist.id)
    )

    claimed_id = db.session.execute(statement).scalar_one_or_none()

    # If the old token was already used, reject the request
    if claimed_id is None:
        db.session.rollback()
        return jsonify({
            "message": "Refresh token has already been used"
        }), 401

    # Save the revoked token
    db.session.commit()

    # Send the new access token and refresh cookie
    response = jsonify({
        "message": "Refreshed Tokens",
        "access_token": new_access_token
    })

    set_refresh_cookies(response, new_refresh_token)

    return response, 200

# Initialize Gemini
api_key = os.getenv("GEMINI_API")
client = genai.Client(api_key=api_key)

# Available Gemini models
models = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash"
]

@main.route("/ask", methods=["POST"])
@jwt_required()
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

    new_message = Message(
        conversation_id=conversation_id,
        role="user",
        content=prompt
    )
    try:
        db.session.add(new_message)
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Could not save message"}), 500
    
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

                        print("CHUNK RECEIVED:", chunk.text, flush=True)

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

                yield "data: Request failed. Please try again.\n\n"
                return

            except Exception as e:

                print(
                    f"Unexpected error: {e}",
                    flush=True
                )

                yield "data: Something went wrong. Please try again.\n\n"
                return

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

@main.route("/conversations", methods=["GET"])
@jwt_required()
def get_conversations():

    user_id = int(get_jwt_identity())

    conversations = Conversation.query.filter_by(
        user_id=user_id
    ).order_by(
        Conversation.updated_at.desc()
    ).all()

    return jsonify([
        {
            "id": conversation.id,
            "title": conversation.title,
            "created_at": conversation.created_at.isoformat(),
            "updated_at": conversation.updated_at.isoformat()
        }
        for conversation in conversations
    ]), 200