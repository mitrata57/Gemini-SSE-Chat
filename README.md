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
- Short-lived access tokens and long-lived refresh tokens
- Refresh tokens stored in HttpOnly cookies
- CSRF protection for cookie-based authentication
- Protected API endpoints
- Automatic access-token refreshing
- Refresh-token rotation and revocation
- JTI-based token blocklisting
- Secure logout with refresh-token revocation
- Concurrent refresh-request protection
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
2. React sends a POST request to the Flask backend with the access token.
3. Flask validates the request and checks authentication.
4. Flask forwards the prompt to the Gemini API.
5. Gemini generates a response in chunks.
6. Flask streams the chunks to React using SSE.
7. React displays the response progressively.

## Authentication Flow

1. Users register or log in using their username and password.
2. Passwords are hashed using Werkzeug before being stored in PostgreSQL.
3. After successful authentication, the backend generates an access token and a refresh token.
4. The access token is returned in the JSON response and kept in React state.
5. The refresh token is stored in an HttpOnly cookie to prevent direct JavaScript access.
6. Protected endpoints use `@jwt_required()` to validate access tokens.
7. When the application starts, React attempts to obtain a new access token using the refresh token.
8. The `/refresh` endpoint validates the refresh token and issues new tokens.
9. Refresh-token rotation revokes the previously used refresh token before issuing a replacement.
10. Revoked token identifiers (`jti`) are stored in the PostgreSQL `token_blocklist` table.
11. Atomic database insertion using PostgreSQL `ON CONFLICT DO NOTHING` prevents concurrent requests from successfully reusing the same refresh token.
12. CSRF protection is enabled for cookie-based authentication requests.
13. The `/logout` endpoint revokes the current refresh token and clears JWT cookies.

## Database Structure

The application currently includes four main models:

- **User:** Stores user information and password hashes.
- **Conversation:** Stores conversations associated with users.
- **Message:** Stores messages associated with conversations.
- **TokenBlocklist:** Stores revoked JWT identifiers (`jti`) to prevent reuse of revoked refresh tokens.

## Development Status

**Implemented:**

- User signup and login
- Password hashing and verification
- JWT access and refresh token generation
- HttpOnly refresh-token cookie configuration
- CSRF token handling in the React frontend
- Protected backend endpoints
- Automatic access-token refreshing on application startup
- Refresh-token rotation and revocation
- JTI-based token blocklisting
- Atomic refresh-token reuse protection
- Logout and JWT cookie clearing
- React refresh-request deduplication
- Conversation creation and listing
- Gemini API integration with model fallback
- SSE-based response streaming
- PostgreSQL database migrations
- Conversation Context
- Rate Limiting



