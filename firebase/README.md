# Lumi Firebase Setup & Security Rules

> **Budget Guardrail:** Keep this project on the **Firebase Spark (free)** plan. Do **not** upgrade to Blaze or enable pay-as-you-go billing.

## 1. Firebase Authentication Setup (Google Sign-In)
1. In the Firebase Console, open **Authentication → Sign-in method** and enable **Google**.
2. Under **Authentication → Settings → Authorized domains**, ensure `localhost` (for local Vite dev on `http://localhost:5173`) and your production Vercel frontend domain are listed.
3. **Owner Allowlist Alignment:**
   - **Backend (`backend/`):** Set `ALLOWED_OWNER_EMAIL` (or `ALLOWED_OWNER_UID`) in environment variables so FastAPI rejects any other Google account with `403`.
   - **Firestore Rules (`firebase/firestore.rules`):** `isAllowedOwner()` is **fail-closed** by default. Before deploying rules with `firebase deploy --only firestore:rules`, either:
     - Grant the owner account a Firebase Auth custom claim `{ "owner": true }` via the Firebase Admin SDK, **or**
     - Replace `REPLACE_WITH_ALLOWED_OWNER_EMAIL` in `firebase/firestore.rules` with the owner's verified Google email (do not commit personal emails to git).

## 2. Firestore Structure & Indexes
- Scoped subcollections under `users/{uid}`:
  - `users/{uid}/transactions/{transactionId}` — integer-cent expense records (`amount_cents >= 1`, `category`, `description`, `occurred_at`, `source`)
  - `users/{uid}/budgets/{YYYY-MM}` — monthly budget documents (`budget_cents >= 0`, `currency`)
  - `users/{uid}/integrations/telegram` — Telegram `chat_id` ↔ `uid` link state
- `firebase/firestore.indexes.json` defines the composite index on `transactions` (`category ASC`, `occurred_at DESC`) for category-filtered monthly queries. Single-field `occurred_at` ordering uses Firestore's automatic single-field index.
- Deploy rules and indexes:
  ```powershell
  firebase deploy --only firestore:rules,firestore:indexes
  ```

## 3. Rule Verification Cases

These verification cases define the expected behavior of `firebase/firestore.rules` (testable via the Firebase Emulator Suite Rules Playground or `@firebase/rules-unit-testing`):

| Case ID | Actor / Auth Context | Operation & Path | Payload / Condition | Expected Result |
| :--- | :--- | :--- | :--- | :--- |
| **RULE-01** | Unauthenticated (`request.auth == null`) | `get`, `list`, `create`, `update`, `delete` on `users/owner_uid/transactions/tx1` | Any | **DENY** |
| **RULE-02** | Unauthenticated (`request.auth == null`) | `get`, `create`, `update`, `delete` on `users/owner_uid/budgets/2026-12` | Any | **DENY** |
| **RULE-03** | Unauthenticated (`request.auth == null`) | `get`, `create`, `update`, `delete` on `users/owner_uid/integrations/telegram` | Any | **DENY** |
| **RULE-04** | Cross-user (`uid = other_uid`, even with `owner: true`) | `get`, `list`, `create`, `update`, `delete` on `users/owner_uid/transactions/tx1` | Any | **DENY** (`request.auth.uid != uid`) |
| **RULE-05** | Cross-user (`uid = other_uid`) | `get`, `create`, `update`, `delete` on `users/owner_uid/budgets/2026-12` and `users/owner_uid/integrations/telegram` | Any | **DENY** (`request.auth.uid != uid`) |
| **RULE-06** | Signed-in non-allowlisted user (`uid = stranger_uid`, `email_verified = true`, no `owner` claim, non-matching email) | `get`, `create` on `users/stranger_uid/transactions/tx1` | Valid transaction payload | **DENY** (`isAllowedOwner()` fails) |
| **RULE-07** | Signed-in unverified email (`uid = owner_uid`, `email_verified = false`) | `get`, `create` on `users/owner_uid/transactions/tx1` | Valid transaction payload | **DENY** (`email_verified != true`) |
| **RULE-08** | Signed-in allowlisted owner (`uid = owner_uid`, `email_verified = true`, `owner: true` or allowlisted email) | `create`, `get`, `list`, `update`, `delete` on `users/owner_uid/transactions/tx1` | `amount_cents: 1250`, `currency: "SGD"`, `category: "Food"`, `description: "Lunch"`, `occurred_at: "2026-12-24T04:30:00Z"`, `source: "web_manual"` | **ALLOW** |
| **RULE-09** | Signed-in allowlisted owner | `create` on `users/owner_uid/transactions/tx2` | Invalid payload: `amount_cents: 0` or float `12.5`, or `category: "Invalid"`, or `description: ""` | **DENY** (`isValidTransaction` fails) |
| **RULE-10** | Signed-in allowlisted owner | `create`, `get`, `update`, `delete` on `users/owner_uid/budgets/2026-12` | `budget_cents: 150000`, `currency: "SGD"` | **ALLOW** |
| **RULE-11** | Signed-in allowlisted owner | `create` on `users/owner_uid/budgets/december` or `budget_cents: -1` | Invalid month ID or negative budget | **DENY** |
| **RULE-12** | Signed-in allowlisted owner | `get`, `create`, `update`, `delete` on `users/owner_uid/integrations/telegram` | Any | **ALLOW** |
| **RULE-13** | Signed-in allowlisted owner | `get`, `create` on `users/owner_uid` (root doc) or `other/doc` | Any | **DENY** (explicitly denied / catch-all) |
