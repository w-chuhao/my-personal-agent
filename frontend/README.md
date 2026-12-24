# Lumi frontend

Requires Node.js 22. Install dependencies with `npm ci`, then run `npm run dev`.
The development server uses `http://localhost:8000` for the API by default; set
`VITE_API_BASE_URL` to override it. Run `npm test`, `npm run lint`, and
`npm run build` to verify the frontend.

Google Sign-In requires a Firebase project with Google authentication enabled and
its web app configuration in `frontend/.env.local`:

```
VITE_FIREBASE_API_KEY=your-web-api-key
VITE_FIREBASE_AUTH_DOMAIN=your-project.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=your-project-id
VITE_FIREBASE_APP_ID=your-web-app-id
```

Add the frontend origin to Firebase Authentication's authorized domains. Firebase
client configuration is public; server-side token verification and the owner
allowlist enforce access to protected resources. The authenticated API client in
`src/lib/api.ts` obtains a fresh ID token for each request. The Milestone 0 dry-run
endpoint remains public; Milestone 1 screens can use the authenticated client.
