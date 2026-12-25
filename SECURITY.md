# Security

This project is a closed experiment. It is published as a record and is not
maintained. No fixes are planned.

## Known weaknesses in the dashboard

The `dashboard/` code is published as it was. Do not deploy it as is:

- A magic-link token is also accepted as a session cookie for its five-minute
  life.
- A session cannot be revoked before it expires after seven days.
- The signed push from the bot to the dashboard carries no timestamp check,
  so a captured request can be replayed.
- The middleware lets any path that contains a dot through without a session.

## Dependencies

Dependency versions are those of late 2026 and will not be updated. Security
alerts against them are expected.

## The trading code

The bot only ever traded a paper account. Nothing here is investment advice,
and nothing here has been reviewed for use with real money.

## Reporting a problem

If you find a secret or personal data in this repository, please open a
private report with GitHub's "Report a vulnerability" button on the Security
tab, and do not open a public issue.
