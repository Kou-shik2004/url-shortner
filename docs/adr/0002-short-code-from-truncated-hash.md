# Short Code = truncated hash of (Destination URL + counter), with retry

A Short Code is made by hashing the Destination URL together with a Postgres counter value, Base62-encoding the hash bytes, and keeping 7 characters. The counter makes every hash input unique, so the same Destination URL gets a new Short Code each time. Because truncating to 7 characters (62^7 ≈ 3.5 trillion values) still allows rare collisions, the Short Code column is UNIQUE and an insert that conflicts is retried with the next counter value.

## Considered Options

- Plain counter → Base62: rejected because the codes come out in order and are easy to guess.
- Hash of the URL alone: rejected because the same URL would give the same Short Code, which mixes Click Counts across Creators.
