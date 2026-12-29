# IOFT CRM — Frontend Refresh

This package contains the redesigned frontend source while preserving the existing routes, API service, authentication context, role-based route guards, and business modules.

## What's refreshed
- Premium application shell with a cleaner navigation rail and translucent top bar.
- Persistent Light / Dark appearance switch (stored in `localStorage` as `ioft-crm-theme`).
- Shared design tokens and theme-aware surfaces, borders, text, tables, inputs, and cards.
- Subtle page entrance and interaction motion, with reduced-motion support.
- Refined login presentation and browser metadata.
- Responsive layout retained for the existing navigation and page components.

## Run locally

```bash
npm install
npm run dev
```

## Production build

```bash
npm run build
```

Set `VITE_API_BASE_URL` in the frontend environment file to the existing backend API base URL, as in the previous frontend setup. No backend changes are included in this package.

## Replacement

Back up your current `frontend` folder, then replace it with this `frontend` folder. Keep your existing backend and its environment configuration unchanged. Reinstall frontend dependencies and run the build before deploying.
