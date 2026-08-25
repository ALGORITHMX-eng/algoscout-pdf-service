# ALGOSCOUT PDF Service

PDF generation microservice for **ALGOSCOUT** — Olalere Johnson's (ALGORITHM) global job aggregation and matching platform.

## What it does

Generates polished, ATS-ready resume PDFs from structured JSON data. Instead of HTML-to-PDF conversion, it renders a **LaTeX template** via Jinja2, compiles it to PDF with `pdflatex`, and stores the result in Supabase Storage — giving tighter typographic control and a more professional print layout than typical HTML-based resume builders.

**Flow:**
1. Receives structured resume JSON (`POST /generate-pdf`, secret-authenticated)
2. Escapes user content for safe LaTeX injection
3. Renders a custom Jinja2-templated `.tex` file (header, summary, experience, projects, skills, education)
4. Compiles it to PDF via `pdflatex`
5. Uploads the PDF to Supabase Storage and returns a public URL

## Part of the ALGOSCOUT ecosystem

- [`algoscout`](https://github.com/ALGORITHMX-eng/algoscout) — core scraping & job-matching engine (27 ATS integrations)
- [`algoscout-chat-and-interview-`](https://github.com/ALGORITHMX-eng/algoscout-chat-and-interview-) — AI career coach & voice interview agent (FastAPI, LangGraph, Groq)
- **`algoscout-pdf-service`** (this repo) — resume PDF generation service

## Tech Stack

- **Flask** — API layer
- **Jinja2** — LaTeX templating
- **pdflatex** — PDF compilation
- **Supabase** — storage & resume record persistence
- **Gunicorn** — production WSGI server
- Deployed on **Railway**

## Status

Actively developed as part of the ALGOSCOUT platform.

## Author

**Olalere Johnson (ALGORITHM)** — Lead Data Systems Architect & Python Engineer
📧 algorithmengineer4@gmail.com · [LinkedIn](https://linkedin.com/in/johnson-olalere) · [GitHub](https://github.com/ALGORITHMX-eng)
