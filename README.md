Gemini SSE Chat

A real-time AI chat application built with React, Flask, and the Google Gemini API. Uses Server-Sent Events (SSE) to stream AI responses progressively instead of waiting for the complete response.

Features

Google Gemini API integration

Real-time AI response streaming using SSE

Flask backend API

React frontend

Progressive response display

Tech Stack

Frontend: React, JavaScript, Vite

Backend: Python, Flask, Google Gemini API

Communication: REST API, Server-Sent Events (SSE)

How It Works

User enters a prompt in the React frontend.

React sends a POST request to the Flask backend.

Flask forwards the prompt to the Gemini API.

Gemini generates a response in chunks.

Flask streams the chunks to React using SSE.

React displays the response progressively.

