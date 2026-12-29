# Dummy data

All fake data of the web app lives in this folder. Synthetic data only.

| File                    | Replace with                   |
| ----------------------- | ------------------------------ |
| accounts.ts, session.ts | Login API                      |
| passwordReset.ts        | Password reset API             |
| specimens.ts            | Specimen API                   |
| patients.ts             | Patient API                    |
| screening.ts            | Patient screening API          |
| facilities.ts           | Facility of the signed in user |
| staff.ts                | Staff API                      |
| scans.ts                | Scan log API                   |
| clinicSchedules.ts      | Clinic schedule API            |
| complaints.ts           | Patient complaint API          |
| staffAccounts.ts        | Account management API         |
| laboranAccounts.ts      | Account management API         |
| scheduleRequests.ts     | Schedule change request API    |

To clean up: delete the folder, then run `bun run check`. Each error points to a place
that still needs the real API.

New dummy data must be added here, never inside a page or component.
