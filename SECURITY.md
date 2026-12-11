# Security policy

MRN is deployed and immutable at `0xbd4dbDC7Fbb67120299aA610E1f38db3B7ECab02` on Base (8453).
Supply is fixed, there is no owner and no mint path, so contract-level issues cannot be patched in place.

## Reporting

Open a private advisory (Security → Advisories) or an issue titled `security:` with reproduction steps and the affected commit.

## Scope

In scope: contract interactions, the swap page (router calldata, slippage and min-out handling), wallet clients, the public market API.
Out of scope: third-party RPC, explorer or aggregator outages; the thinness of the pool (documented, not a bug).

## Standing facts

- **No third-party audit has been performed.** Source verification only proves the code can be read.
- LP tokens are unlocked and held by the operations wallet.
- 99.34% of supply sits in two controlled wallets.
