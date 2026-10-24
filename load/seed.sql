-- Inserts :links anonymous Short Links straight into Postgres (see load/seed.sh). Through the API it
-- would take hours: the per-IP rate limit and one insert per request.
--
-- The Short Code of link number i is (i * 2654435761) mod 62^7 written in base 62, 7 characters,
-- with the app's alphabet (digits, lowercase, uppercase; backend/app/constants/links.py). The
-- multiplier is odd and not a multiple of 31, so it shares no factor with 62^7 and no two links get
-- the same code. The codes spread evenly over the whole key space, so a lookup touches index pages
-- all over the primary key index, as it would with random codes. (The last characters follow the
-- link number; that has no effect on lookups.)
INSERT INTO link (short_code, destination_url, expires_at)
SELECT c.code, 'https://example.com/load-seed/' || s.i, now() + interval '365 days'
FROM generate_series(1, :links) AS s(i)
CROSS JOIN LATERAL (
    SELECT string_agg(
        substr(
            '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ',
            (floor(((s.i::bigint * 2654435761) % 3521614606208)::numeric / (62::numeric ^ k)) % 62)::int + 1,
            1
        ),
        '' ORDER BY k DESC
    ) AS code
    FROM generate_series(0, 6) AS k
) AS c
ON CONFLICT DO NOTHING;
