# Contributing

Thanks for your interest in contributing to the AI Trading Assistant project.

## Code of conduct

Please read and follow our [Code of Conduct](CODE_OF_CONDUCT.md) before contributing.

## How to contribute

1. **Fork** the repository and create a feature branch from `main`:
   ```bash
   git checkout -b feature/your-feature-name
   ```
2. **Set up the project locally** (see [README.md](README.md#installation)):
   backend virtualenv + `pip install -r backend/requirements.txt`, and
   `npm install` inside `frontend/`.
3. **Make your changes.** Keep them focused — small, reviewable pull requests are preferred.
4. **Do not commit secrets.** Never add real API keys, tokens, or credentials.
   `.env` files are git-ignored; use `.env.example` templates for new variables.
5. **Test locally** before submitting:
   - Backend: `uvicorn backend.main:app --reload --port 8001` and check `http://localhost:8001/docs`
   - Frontend: `npm run dev` inside `frontend/`
6. **Commit** with clear, conventional-style messages (e.g. `feat: ...`, `fix: ...`, `docs: ...`).
7. **Push** to your fork and open a Pull Request against `main`.

## Project conventions

- Backend is Python (FastAPI). Keep dependencies pinned in `backend/requirements.txt`.
- Frontend is React + Vite + Tailwind. Match the existing component style in `frontend/src/components/`.
- This is an **educational / research project**. Do **not** add real-money trading,
  live order execution, or brokerage integrations.
- Avoid introducing new heavyweight dependencies unless there is a clear justification.

## Reporting issues

Use the issue tracker to report bugs or propose enhancements. Include steps to reproduce,
expected vs. actual behavior, and environment details.

## License

By contributing, you agree that your contributions will be licensed under the
[MIT License](LICENSE).
