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

## Known weaknesses in the agent hooks

The hook scripts that guarded the coding agents are published as they were.
Do not rely on them:

- `.claude/hooks/block-dangerous-commands.js` approves some commands with a
  warning instead of asking the person.
- `.agents/hooks/guard.py` blocks writes by a list of forbidden paths, and the
  list does not include `.claude/`.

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
