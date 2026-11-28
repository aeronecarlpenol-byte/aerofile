# AEROFILE

**Simplifying Every Format.**  
*By Aerone Carl P. Peñol*

AEROFILE is a universal, cross-platform file management and conversion platform built for Web and Android. It brings merging, format conversion, PDF editing, and document organization into one cohesive workspace.

---

## Core Capabilities

- **Merge Studio** (`統`) — Combine PDFs, images (PNG/JPG/WEBP), documents, and text files into a single PDF with drag-and-drop reordering and page operations.
- **Format Converter** (`変`) — Convert between PDF, PNG, and JPG with adjustable output quality.
- **PDF Tools** (`編`) — Rotate pages, delete pages, split documents, and compress PDFs.
- **File Manager** (`管`) — Upload, preview, and organize session files in one place.

---

## Architecture

- **Web (`web/`)**: Next.js 14 (App Router), TypeScript, Tailwind CSS, centralized brand configuration (`web/src/lib/brand.ts`), custom A+F SVG monogram (`AerofileLogo`).
- **Backend (`backend/`)**: FastAPI, PyMuPDF (`fitz`), Pillow, Pydantic Settings, session-scoped temporary storage with automatic cleanup.
- **Android (`android/`)**: Kotlin + Jetpack Compose (`com.unifile` package preserved for compatibility, branded as **AEROFILE**).

---

## Local Development

### Backend (FastAPI)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API docs available at `http://localhost:8000/docs`.

### Web (Next.js)

```bash
cd web
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_URL` in `web/.env.local` if pointing to a remote backend.

---

## Brand Identity

- **Product Name:** AEROFILE
- **Tagline:** Simplifying Every Format.
- **Creator:** Aerone Carl P. Peñol
- **Palette:** Ink Black (`#080809`), Card Surface (`#111113`), Cursed Violet (`#B9A0E6`), Violet Focus (`#D3BEF5`), Border (`#37333E`)
- **Fonts:** Inter (sans-serif), JetBrains Mono (monospace)
- **Aesthetic:** Jujutsu Kaisen × Alice in Borderland — technical dark UI, `領域展開` energy, `◆` section markers

---

## Repository

- **GitHub:** [aeronecarlpenol-byte/aerofile](https://github.com/aeronecarlpenol-byte/aerofile)
- **Live (Vercel):** Deployed automatically on push to `main`
