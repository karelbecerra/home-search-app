# listing-ingestion Specification

## Purpose

Defines how listing records from MLS feeds are validated, stored, identified and merged into one searchable record per property, and how the sample and demo datasets are seeded.

## Requirements

### Requirement: Listing identity is per source
The system SHALL identify a listing record by the pair (source, id). Records with the same id from different sources MUST be stored as distinct records.

#### Scenario: Same id in two sources
- **WHEN** a feed record with source "MLS_A" and id "X1" and a record with source "MLS_B" and id "X1" are ingested
- **THEN** both records are stored as separate listing records

#### Scenario: Re-ingesting the same record updates it
- **WHEN** a record with source "MLS_A" and id "A1" is ingested a second time with a different price
- **THEN** exactly one record for ("MLS_A", "A1") exists, and it holds the new price

### Requirement: Feed records are validated before storage
The system SHALL validate every record before storing anything. A record is invalid when a required field is missing, a value has the wrong type, `price`, `bedrooms`, `bathrooms` or `sqft` is negative, `listedDate` is not an ISO date, or `status` is not one of "active", "pending" or "sold".

#### Scenario: Negative price is rejected
- **WHEN** a dataset contains a record with price -1
- **THEN** ingestion fails with an error naming the record (source, id or position) and the field "price"

#### Scenario: Unknown status is rejected
- **WHEN** a dataset contains a record with status "archived"
- **THEN** ingestion fails with an error naming the record and the field "status"

### Requirement: Ingestion is atomic
The system SHALL apply a seed run as a single unit: if any record in any dataset of the run is invalid, no records are added, changed or removed.

#### Scenario: One invalid record leaves the database unchanged
- **WHEN** a seed run includes eleven valid records and one invalid record
- **THEN** the run fails, and the database contents are the same as before the run

### Requirement: Duplicate records are grouped by a normalized property key
The system SHALL assign each record a property key derived from its address and city, ignoring letter case, punctuation, repeated whitespace, common street-suffix spellings (e.g. "Street" and "St") and unit designators (e.g. "Apt", "Unit", "Suite", "#"). Zip code and coordinates MUST NOT be part of the key.

#### Scenario: Suffix and unit spellings match
- **WHEN** records "123 Main St, Apt 4B" and "123 Main Street, Unit 4B" in city "Springfield" are ingested
- **THEN** both records have the same property key

#### Scenario: Different zip codes still match
- **WHEN** records "456 Oak Ave" (zip 22150) and "456 Oak Avenue" (zip 22151) in city "Springfield" are ingested
- **THEN** both records have the same property key

#### Scenario: Different units do not match
- **WHEN** records "123 Main St, Apt 4B" and "123 Main St, Apt 5C" in the same city are ingested
- **THEN** the records have different property keys

#### Scenario: Same address in different cities does not match
- **WHEN** records "10 Park Ln" in "Vienna" and "10 Park Ln" in "Reston" are ingested
- **THEN** the records have different property keys

### Requirement: One canonical record per property
The system SHALL mark exactly one record in each property-key group as canonical: the record with the most recent `listedDate`. When several records share the most recent date, the record whose (source, id) sorts first in ascending order MUST be canonical. Non-canonical records MUST be kept in storage.

#### Scenario: Newest listing wins
- **WHEN** MLS_A record "A5" (listed 2026-09-04) and MLS_B record "B11" (listed 2026-08-15) share a property key
- **THEN** "A5" is canonical, and "B11" is stored but not canonical

#### Scenario: Tie on listed date
- **WHEN** MLS_B record "B2" and MLS_A record "A9" share a property key and the same `listedDate`
- **THEN** the MLS_A record "A9" is canonical

#### Scenario: Record without duplicates
- **WHEN** a record's property key is not shared with any other record
- **THEN** that record is canonical

#### Scenario: Canonical record changes when a newer duplicate arrives
- **WHEN** a record newer than the current canonical record is ingested with the same property key
- **THEN** the new record becomes canonical, and the previous canonical record no longer is

#### Scenario: Sample dataset result
- **WHEN** only `sample_listings.json` is seeded
- **THEN** 12 records are stored and 8 are canonical: A1, A2, A3, A4, A5, A6, A7 and B10

### Requirement: Other sources of a merged property are known
The system SHALL be able to report, for each canonical record, the sources of the other records in its property-key group.

#### Scenario: Merged property lists the other feed
- **WHEN** the canonical record "A1" shares its property key with "B7" from MLS_B
- **THEN** the other sources reported for "A1" are ["MLS_B"]

#### Scenario: Unmerged property has none
- **WHEN** a canonical record has no other records in its group
- **THEN** the other sources reported for it are an empty list

### Requirement: Seeding is idempotent
The system SHALL provide a seed command that loads the sample dataset and the demo dataset. Running it repeatedly with the same inputs on the same day MUST leave the same records and canonical flags as a single run.

#### Scenario: Seed twice
- **WHEN** the seed command runs twice in a row
- **THEN** the number of stored records and the set of canonical records are the same as after the first run

### Requirement: Demo dataset with relative listing dates
The system SHALL load a demo dataset, kept separate from `sample_listings.json`, whose records give a non-negative integer `listedDaysAgo` instead of `listedDate`. The seed MUST set `listedDate` to the current UTC date minus `listedDaysAgo`. Demo records MUST be marked as demo data in storage.

#### Scenario: Relative date conversion
- **WHEN** a demo record has `listedDaysAgo` 6 and the seed runs on 2026-12-16 (UTC)
- **THEN** the stored record has `listedDate` 2026-12-10 and is marked as demo data

#### Scenario: Reseed refreshes demo dates
- **WHEN** the seed runs again on 2026-12-20 (UTC)
- **THEN** the same demo record has `listedDate` 2026-12-14

#### Scenario: Demo record with both date fields is rejected
- **WHEN** a demo record contains both `listedDaysAgo` and `listedDate`
- **THEN** ingestion fails with an error naming that record

### Requirement: Demo data can be excluded
The seed command SHALL support an option that loads only the sample dataset. With that option, any previously seeded demo records MUST be removed, and canonical flags MUST be recalculated.

#### Scenario: Sample-only seed after a full seed
- **WHEN** a full seed has run and the seed then runs with the sample-only option
- **THEN** only the 12 sample records remain, and 8 of them are canonical

### Requirement: Sample dataset is read-only
The system MUST NOT modify `sample_listings.json`.

#### Scenario: Seed leaves the source file unchanged
- **WHEN** the seed command completes
- **THEN** `sample_listings.json` is byte-for-byte unchanged

### Requirement: Backend health check
The backend SHALL expose an unauthenticated health endpoint that reports whether the service is running and the database is reachable.

#### Scenario: Healthy backend
- **WHEN** a client requests the health endpoint while the database is reachable
- **THEN** the response status is 200 and the body reports status "ok"
