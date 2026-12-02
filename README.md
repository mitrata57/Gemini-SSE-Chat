# Gemini SSE Chat

A real-time AI chat application built with React, Flask, and the Google Gemini API. Uses Server-Sent Events (SSE) to stream AI responses progressively instead of waiting for the complete response.

## Features

- Google Gemini API integration
- Real-time AI response streaming using SSE
- Flask backend API
- React frontend
- Progressive response display
- User registration and login
- Password hashing using Werkzeug
- JWT-based authentication
- Access and refresh token generation
- Refresh tokens stored in HttpOnly cookies
- CSRF protection configuration
- Protected API endpoints
- Conversation creation and listing
- PostgreSQL database integration
- Gemini model fallback

## Tech Stack

**Frontend:** React, JavaScript, Vite

**Backend:** Python, Flask, Google Gemini API

**Database:** PostgreSQL, Flask-SQLAlchemy

**Authentication:** Flask-JWT-Extended, Werkzeug

**Database Migrations:** Flask-Migrate

**Communication:** REST API, Server-Sent Events (SSE)

## How It Works

1. User enters a prompt in the React frontend.
2. React sends a POST request to the Flask backend.
3. Flask validates the request and checks authentication.
4. Flask forwards the prompt to the Gemini API.
5. Gemini generates a response in chunks.
6. Flask streams the chunks to React using SSE.
7. React displays the response progressively.

## Authentication Flow

1. Users register or log in using their username and password.
2. Passwords are hashed before being stored in PostgreSQL.
3. After successful authentication, the backend generates an access token and a refresh token.
4. The access token is returned in the JSON response.
5. The refresh token is stored in an HttpOnly cookie.
6. Protected endpoints require a valid access token.
7. The refresh endpoint uses a valid refresh token to generate new tokens.
8. CSRF protection is enabled for cookie-based authentication.

## Database Structure

The application currently includes three main models:

- **User:** Stores user information and password hashes.
- **Conversation:** Stores conversations associated with users.
- **Message:** Stores messages associated with conversations.

## Development Status

**Implemented:**
- User signup and login
- JWT access and refresh token generation
- HttpOnly refresh-token cookie configuration
- CSRF protection configuration
- Protected backend endpoints
- Conversation creation and listing
- Gemini API integration with model fallback
- SSE-based response streaming

**In Progress:**
- Frontend CSRF token handling
- Automatic access-token refreshing
- Persistent authentication after browser refresh
- Secure logout and token revocation
- Refresh-token rotation enforcement
- Saving and retrieving chat messages from PostgreSQL
