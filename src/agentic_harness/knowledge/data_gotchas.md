# Data-engineering gotchas (vendor-neutral)

A catalog of traps worth encoding into an agent's context so it stops
re-discovering them. All entries are **generic** craft knowledge — no dataset or
system specifics.

> Each entry: **symptom → why → guard**.

---

## 1. Duplicate-key row inflation
- **Symptom:** totals are ~2× what stakeholders expect after a join/aggregation.
- **Why:** the "fact" table has duplicate rows on its natural key (re-exports,
  appended reloads), so a join fans out and `SUM` double-counts.
- **Guard:** assert uniqueness on the natural key *before* aggregating;
  `drop_duplicates` deliberately, and log how many rows were removed.

## 2. Fan-out joins
- **Symptom:** row count grows after an inner join you expected to be 1:1.
- **Why:** the "dimension" side isn't unique on the join key.
- **Guard:** validate join cardinality; report match-rate and post-join row delta.

## 3. Silent type coercion
- **Symptom:** IDs lose leading zeros; `00451` becomes `451`; merges miss.
- **Why:** numeric-looking keys read as integers/floats.
- **Guard:** read identifier columns as strings explicitly; never infer dtypes
  for keys.

## 4. Heterogeneous date formats
- **Symptom:** a chunk of dates silently become null or land in the wrong month.
- **Why:** mixed `DD/MM/YYYY` vs `MM/DD/YYYY` vs ISO in one column.
- **Guard:** parse with explicit formats; quarantine unparseable rows instead of
  coercing to null.

## 5. Timezone drift
- **Symptom:** events shift by hours; "yesterday" counts are off near midnight.
- **Why:** naive datetimes compared across timezones / DST.
- **Guard:** store UTC, convert at the edges, keep the timezone explicit.

## 6. Floating-point money
- **Symptom:** reconciliations are off by fractions of a cent.
- **Why:** binary floats can't represent decimal money exactly.
- **Guard:** use decimal/fixed-point for currency; compare with a tolerance.

## 7. Encoding mojibake
- **Symptom:** `Ã±` where `ñ` should be; broken accents in names.
- **Why:** file is Latin-1/CP1252 read as UTF-8 (or vice versa).
- **Guard:** detect/declare encoding on read; normalize to UTF-8 once at bronze.

## 8. Null vs empty vs sentinel
- **Symptom:** filters miss rows; `"N/A"`, `""`, `-1`, `9999-12-31` slip through.
- **Why:** absence is encoded many ways across sources.
- **Guard:** normalize sentinels to real nulls at the bronze→silver boundary.

## 9. Non-idempotent loads
- **Symptom:** re-running a job duplicates or inflates data.
- **Why:** append-only writes without a merge key or truncate.
- **Guard:** make loads idempotent (upsert on key, or full-refresh a partition).

## 10. Late-arriving / out-of-order data
- **Symptom:** daily totals change after the fact; "closed" periods move.
- **Why:** records arrive for past dates after a period was computed.
- **Guard:** define a watermark / restatement window; recompute affected
  partitions deliberately rather than assuming append-only.

## 11. Aggregating before deduplicating
- **Symptom:** every metric is subtly inflated.
- **Why:** dedup happened after the `GROUP BY`, not before.
- **Guard:** dedup is a silver-layer responsibility; gold trusts silver keys.

## 12. Trusting status flags over measured facts
- **Symptom:** "delivered/closed" rates look great but contradict quantities.
- **Why:** upstream status fields lag or are entered manually/inconsistently.
- **Guard:** prefer measured quantities as the source of truth; treat status as
  a hint and reconcile the two.
