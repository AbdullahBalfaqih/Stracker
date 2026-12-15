# Security policy

Stracker is an unaudited research and monitoring prototype. No production-grade security guarantee is made.

## Scope

The maintained code is the current main-branch application. See [the security and trust model](docs/SECURITY.md) for implemented controls, threat boundaries and known limitations.

## Reporting a vulnerability

Do not disclose exploit details, keys, wallet information or user data in a public issue or pull request.

If the repository owner has enabled GitHub private vulnerability reporting, use **Security → Report a vulnerability**. Otherwise, use a private contact method explicitly published on the owner's GitHub profile. No private reporting mailbox, monitored response window or security-response SLA is claimed by this repository.

If neither channel is available, open only a non-sensitive request for a private reporting channel. Do not attach reproduction details until a private channel is established.

## Credentials

Never commit `.env`, provider keys, wallet seeds, session tokens, database files or credential-bearing RPC URLs. The committed `.env.example` is a development template, not a production configuration.

If a key is exposed, revoke or rotate it immediately. Deleting the latest file or commit does not revoke credentials or remove every historical copy. Rotate JWT secrets to invalidate existing sessions and review relevant access logs.

## Responsible use

Do not test against production data providers at abusive request rates, access another wallet's records, or execute transactions without explicit authorization. Use mocked transports, local fixtures and an unfunded test wallet for development.
