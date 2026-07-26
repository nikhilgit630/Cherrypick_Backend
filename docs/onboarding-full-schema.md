# CherryPick — Onboarding & Verification — Full Process Schema

This is the complete map of the candidate onboarding flow, for frontend planning purposes. **Step 1 is fully specified and ready to implement now** (see `step1-api-contract.md`). Steps 2–6 and Review are shown here at schema level so the frontend can plan screens, state, and data models in parallel — exact request/response contracts for each will be shared as those backend modules are built.

**Base URL (local dev):** `http://127.0.0.1:8000/api`
**Auth:** all endpoints below (except register/login/verify-otp) require `Authorization: Bearer <access_token>`

---

## Global: Onboarding Progress

Call this on app load / after login to know where to route the user.

```
GET /api/onboarding/progress/
```
```json
{
  "current_step": "education",
  "completed_steps": ["basic_details", "identity_verification"],
  "is_verified": false,
  "verification_status": "pending"
}
```

`current_step` values (in order): `basic_details` → `identity_verification` → `education` → `employment` → `narrative` → `skills` → `review` → `completed`

**Rule for frontend:** never let the UI allow navigation to a step ahead of `current_step`. The backend enforces this server-side (403 if you try), but the UI should prevent the click before the API call happens.

---

## Step 1 — Basic Details & Auth *(fully specified — build this now)*

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/auth/register/` | Create user, send OTP |
| POST | `/auth/verify-otp/` | Verify OTP, issue JWT |
| POST | `/auth/resend-otp/` | Resend OTP |
| POST | `/auth/login/` | Login for returning users |

→ See `step1-api-contract.md` for full request/response schemas.

---

## Step 2 — Identity Verification *(highest complexity — schema only, contract pending)*

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/identity/digilocker/initiate/` | Get DigiLocker OAuth redirect URL |
| GET | `/identity/digilocker/callback/` | Exchange auth code, fetch Aadhaar/PAN/marksheet docs |
| POST | `/identity/aadhaar/send-otp/` | Trigger Aadhaar-linked mobile OTP |
| POST | `/identity/aadhaar/verify-otp/` | Verify OTP, run name/DOB match + duplicate check |
| POST | `/identity/pan/verify/` | PAN verification + name match |
| POST | `/identity/photo/upload/` | Upload live selfie for face match (multipart) |
| GET | `/identity/status/` | Poll overall verification decision |

**Indicative response shape for `/identity/status/`:**
```json
{
  "overall_status": "auto_verified",
  "digilocker_linked": true,
  "aadhaar_verified": true,
  "pan_verified": true,
  "photo_match_verified": true,
  "name_match_score": 0.94
}
```
`overall_status` will be one of: `pending`, `auto_verified`, `manual_review`, `rejected`.

**Frontend planning note:** this step needs its own nested state machine (not a single spinner) —
`not_started → digilocker_pending → aadhaar_otp_pending → verifying → auto_verified | manual_review | rejected`.
The DigiLocker step is a **full external redirect** (OAuth), not an in-app modal — plan for the user leaving the app and returning via a callback/deep link.

---

## Step 3 — Education *(schema only)*

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/education/` | List entries |
| POST | `/education/` | Add a degree (repeatable) |
| DELETE | `/education/<id>/` | Remove an entry |

**Indicative entry shape:**
```json
{
  "id": "uuid",
  "degree_type": "graduation",
  "institution_name": "IIIT Allahabad",
  "field_of_study": "Information Technology",
  "start_year": 2020,
  "end_year": 2024,
  "grade": "8.5 CGPA"
}
```
`degree_type` choices: `10th`, `12th`, `graduation`, `post_graduation`, `diploma`, `other`.

---

## Step 4 — Employment History *(schema only)*

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/employment/` | List entries |
| POST | `/employment/` | Add employer / role / dates / gap |
| POST | `/employment/<id>/documents/` | Upload offer letter / payslip / relieving letter (multipart) |
| PATCH | `/employment/<id>/` | Edit an entry |

**Indicative entry shape:**
```json
{
  "id": "uuid",
  "company_name": "Vision InfoTech",
  "designation": "Frontend Engineer",
  "start_date": "2023-01-15",
  "end_date": "2024-06-30",
  "is_current": false,
  "has_gap": false,
  "gap_duration_months": null,
  "gap_reason": null
}
```
**Frontend planning note:** document upload happens as a *separate* call after the entry is created (needs the entry's `id` first) — sequence matters, cannot be combined into a single request.

---

## Step 5 — Career Narrative *(schema only)*

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/profile/narrative/` | Summary, highlights, links |
| POST | `/profile/preferences/` | Target role, work mode, notice period |

**Indicative shape:**
```json
{
  "summary": "Full-stack engineer with 2+ years...",
  "career_highlights": ["Built and deployed an NGO platform end-to-end", "..."],
  "linkedin_url": "https://linkedin.com/in/...",
  "github_url": "https://github.com/...",
  "portfolio_url": "https://...",
  "target_role": "Frontend Engineer",
  "work_mode": "hybrid",
  "notice_period_days": 30
}
```
`work_mode` choices: `remote`, `hybrid`, `onsite`.

---

## Step 6 — Skills, Soft Skills & Certifications *(schema only)*

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/skills/` | List technical skills |
| POST | `/skills/` | Add skill + proficiency |
| POST | `/skills/soft-skills/` | Add soft skill (tag-style) |
| POST | `/certifications/` | Add certification / freelance entry |

**Indicative shapes:**
```json
{ "skill_name": "React.js", "proficiency": "advanced" }
```
`proficiency` choices: `beginner`, `intermediate`, `advanced`, `expert`.

```json
{ "soft_skill_name": "Communication" }
```

```json
{
  "title": "AWS Certified Developer",
  "issuer": "Amazon Web Services",
  "issue_date": "2025-03-01",
  "credential_url": "https://..."
}
```

---

## Review & Final Submit *(schema only)*

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/onboarding/review-summary/` | Aggregated data from all 6 steps for the review screen |
| POST | `/onboarding/submit-for-verification/` | Final submit — locks profile, routes to verified or manual review |

**Indicative response after submit:**
```json
{
  "verification_status": "manual_review",
  "message": "Your profile is under review. We'll notify you once it's approved."
}
```
`verification_status` values: `auto_verified`, `manual_review`, `rejected`.

**Frontend planning note:** design three distinct end-state screens for this — verified/start applying, under review, and needs correction (with the specific rejected field flagged) — not a single generic success/failure screen.

---

## Error Shape (applies to all endpoints, all steps)

```json
{ "detail": "human readable message", "code": "machine_readable_code" }
```
Build one generic error handler keyed on `code`, since this shape is consistent across every endpoint in the system.

---

## Build Order Recommendation for Frontend

Match the backend build order so both sides stay in sync and you're never blocked waiting on an unimplemented API:

1. **Now:** Step 1 (Auth/OTP) — contract is final, start building
2. **Next:** Step 2 (Identity) — highest complexity, contract to follow once DigiLocker/KYC sandbox is wired up
3. **Then:** Steps 3–6 — straightforward CRUD, contracts will follow quickly once Step 2 is done
4. **Last:** Review & Submit

This document will be updated with finalized contracts as each step's backend is completed.
