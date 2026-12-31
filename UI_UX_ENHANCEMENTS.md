# IOFT CRM – UI/UX Enhancement Notes

This update applies a restrained interaction polish to the existing CRM. It keeps the current IOFT branding, existing light/dark theme tokens, purple identity, and page/module structure intact.

## Implemented

- Added a short, soft fade-and-rise transition when navigating between CRM pages.
- Standardised subtle button hover/press movement and added consistent focus/disabled interaction behaviour.
- Added smooth focus transitions to form controls.
- Added a subtle active-page marker and hover movement to sidebar navigation.
- Added soft entrance motion to the mobile navigation overlay, notification panel, and profile menu.
- Added gentle hover elevation to dashboard metric and summary cards.
- Improved the School Partnerships / College Engagements selector with explicit pressed-state semantics and smooth content transitions for its filters and directory.
- Respected the operating system's reduced-motion setting.

## Existing functionality deliberately retained

- Authentication, role-based routing, and module access rules.
- Existing API paths, server-side business logic, database models, and migrations.
- Existing global search, notification centre, dashboard metrics, audit/security modules, and data workflows.
- Existing colour palette, IOFT logo, and dark/light theme behaviour.

## Files updated

- `frontend/src/index.css`
- `frontend/src/components/layout/MainLayout.tsx`
- `frontend/src/components/layout/Sidebar.tsx`
- `frontend/src/components/layout/Topbar.tsx`
- `frontend/src/components/dashboard/StatCard.tsx`
- `frontend/src/pages/Dashboard.tsx`
- `frontend/src/pages/Collaborations.tsx`

## Verification status

Source-level changes were reviewed. A complete frontend build could not be run in this environment because `npm ci` did not finish dependency installation before the command timeout. Run the following locally after extracting the package and installing dependencies:

```bash
cd frontend
npm ci
npm run build
npm run lint
```

Then verify page navigation, sidebar collapse, notification/profile popovers, form focus states, and the collaboration tabs using each relevant role.

## Package hygiene

The updated ZIP intentionally excludes the uploaded `.env`, Git metadata, local database files, database backups, Python bytecode, and local dependency folders. Keep your current local `.env` file separately when replacing the project folder; do not overwrite it with a template.
