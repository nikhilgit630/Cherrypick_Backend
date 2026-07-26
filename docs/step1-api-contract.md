# CherryPick — Step 1: Basic Details & Auth — API Contract

**Base URL (local dev):** `http://127.0.0.1:8000/api`
**Auth type:** JWT (Bearer token), issued after OTP verification
**Content-Type:** `application/json` (unless noted otherwise)

---

## Flow Summary

```
1. POST /auth/register/       → user created (inactive), OTP sent
2. POST /auth/verify-otp/     → OTP checked → user activated → JWT issued
3. POST /auth/resend-otp/     → (optional, if OTP expires or lost)
4. POST /auth/login/          → for returning users (already verified)
```

After step 2 or 4, the frontend receives `access` + `refresh` tokens and an `onboarding` object telling it which screen to show next.

---

## 1. Register

Creates a new user account (inactive until OTP is verified) and triggers an OTP to the provided phone number.

```
POST /api/auth/register/
```

### Request Body
```json
{
  "full_name": "Nikhil Dubey",
  "email": "nikhil@example.com",
  "phone_number": "9876543210"
}
```

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| full_name | string | yes | 2–255 chars |
| email | string | yes | must be a valid, unique email |
| phone_number | string | yes | unique, 10-digit Indian mobile number (no country code prefix expected from frontend — backend will store as-is; confirm format with backend before building the input mask) |

### Success Response — `201 Created`
```json
{
  "message": "OTP sent to your phone number",
  "user_id": "3f9a1b2c-7e21-4a4d-9e5a-1a2b3c4d5e6f",
  "otp_expires_in": 300
}
```
`otp_expires_in` is in seconds — use it to drive the OTP screen's countdown timer.

### Error Responses

**409 — Duplicate email**
```json
{ "detail": "A user with this email already exists", "code": "duplicate_email" }
```

**409 — Duplicate phone**
```json
{ "detail": "A user with this phone number already exists", "code": "duplicate_phone" }
```

**400 — Validation error** (missing/invalid fields)
```json
{
  "detail": "Validation failed",
  "code": "validation_error",
  "errors": {
    "email": ["Enter a valid email address."],
    "phone_number": ["This field is required."]
  }
}
```

---

## 2. Verify OTP

Verifies the OTP sent during registration, activates the user, and issues JWT tokens.

```
POST /api/auth/verify-otp/
```

### Request Body
```json
{
  "user_id": "3f9a1b2c-7e21-4a4d-9e5a-1a2b3c4d5e6f",
  "otp": "123456"
}
```

### Success Response — `200 OK`
```json
{
  "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "id": "3f9a1b2c-7e21-4a4d-9e5a-1a2b3c4d5e6f",
    "full_name": "Nikhil Dubey",
    "email": "nikhil@example.com",
    "phone_number": "9876543210",
    "role": "seeker"
  },
  "onboarding": {
    "current_step": "identity_verification",
    "completed_steps": ["basic_details"],
    "is_verified": false
  }
}
```

**Frontend logic:** store `access`/`refresh` securely (httpOnly cookie recommended, or secure storage if SPA-only). Use `onboarding.current_step` to route the user to the correct next screen — don't hardcode "always go to Identity Verification next," since this response shape will be reused by the login endpoint for returning users who may be further along.

### Error Responses

**400 — Invalid or expired OTP**
```json
{ "detail": "Invalid or expired OTP", "code": "invalid_otp" }
```

**404 — Unknown user_id**
```json
{ "detail": "User not found", "code": "user_not_found" }
```

**429 — Too many failed attempts**
```json
{ "detail": "Too many incorrect attempts. Please request a new OTP.", "code": "otp_locked" }
```

---

## 3. Resend OTP

```
POST /api/auth/resend-otp/
```

### Request Body
```json
{ "user_id": "3f9a1b2c-7e21-4a4d-9e5a-1a2b3c4d5e6f" }
```

### Success Response — `200 OK`
```json
{ "message": "OTP resent", "otp_expires_in": 300 }
```

### Error Response — `429 Rate Limited`
```json
{
  "detail": "Please wait before requesting another OTP",
  "code": "rate_limited",
  "retry_after_seconds": 45
}
```
**Frontend logic:** disable the "Resend OTP" button and show a countdown using `retry_after_seconds` when this error is received.

---

## 4. Login (returning users)

```
POST /api/auth/login/
```

### Request Body
```json
{
  "email": "nikhil@example.com",
  "password": "your-password"
}
```

### Success Response — `200 OK`
Same shape as **Verify OTP** success response (`access`, `refresh`, `user`, `onboarding`).

### Error Responses

**401 — Invalid credentials**
```json
{ "detail": "Invalid email or password", "code": "invalid_credentials" }
```

**403 — Account not verified**
```json
{ "detail": "Please verify your phone number to continue", "code": "phone_not_verified", "user_id": "3f9a1b2c-..." }
```
**Frontend logic:** on this error, redirect to the OTP verification screen using the returned `user_id` rather than showing a generic error.

---

## Common Notes for Frontend Implementation

- All authenticated requests after this step must include: `Authorization: Bearer <access_token>`
- Access token lifetime: 15 minutes. Refresh token lifetime: 7 days. Implement silent refresh using a `/api/auth/token/refresh/` endpoint (standard SimpleJWT endpoint — confirm exact path with backend once wired up) before the access token expires.
- All error responses follow the same shape: `{ "detail": "...", "code": "..." }`, optionally with extra context fields (`errors`, `retry_after_seconds`, `user_id`). Build a single generic error handler around `code` rather than parsing `detail` strings.
- `onboarding.current_step` will be one of: `basic_details`, `identity_verification`, `education`, `employment`, `narrative`, `skills`, `review`, `completed`. Use this to drive routing/redirects app-wide, not just at login.
