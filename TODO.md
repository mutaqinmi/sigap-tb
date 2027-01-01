# SIGAP-TB follow-up work

## Browser notifications and PWA

Deferred together until after the current revision. The existing authenticated inbox remains the delivery channel.

- [ ] Confirm the permission prompt design and opt-in flow before changing the interface.
- [ ] Add a web app manifest, install icons, HTTPS deployment and a service worker. Keep patient data and authenticated API responses out of the offline cache.
- [ ] Support browser alerts while open and Web Push for background delivery. Use generic lock-screen text and open the authenticated inbox for details.
- [ ] Associate subscriptions with the signed-in account and device, revoke them on logout or account change, and deduplicate across tabs and devices.
- [ ] Verify permission denied, unsupported browsers, expired subscriptions, shared devices and offline recovery.

## Monitoring policy for the competition prototype

These are proposed operational settings for synthetic demonstrations. They are disabled pending confirmation and do not constitute clinical guidance.

| Event | Suggested timing | Action |
| --- | --- | --- |
| Periodic evaluation | Every 15 minutes | Check due events in Jakarta time |
| No medication confirmation | 2 hours after scheduled time | One private patient reminder |
| Still unconfirmed | 24 hours after scheduled time | One Programer inbox notification for review |
| Upcoming appointment | 24 hours and 2 hours before start | One patient reminder per interval |
| Attendance unresolved | 30 minutes after session end | Ask Programer to verify attendance |

- [ ] Confirm timing and facility overrides before enabling a scheduler. Keep reported missed, delayed and unconfirmed doses separate. Only staff-confirmed absence should trigger a no-show workflow.
- [ ] Suppress obsolete reminders after confirmation, cancellation, rescheduling or completion. Deduplicate by resource, version and time window.
