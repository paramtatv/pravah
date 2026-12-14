<img src="../assets/readme/banner-kosha.png" alt="The KoshaDB bridge: Pravaha reads KoshaDB page files directly, checks CRC-32C and row visibility, behind a circuit breaker" width="100%">

# The KoshaDB bridge

`कोषसेतुः` (`src/kosha_bridge.t1`) lets Pravaha read data written by **[KoshaDB](https://github.com/paramtatv/kosha)** without a network connection. Pravaha opens KoshaDB's manifest and page files in the shared file root, checks each one with CRC-32C, applies the row visibility rules, and answers from what it read. The built-in server exposes it on two routes, both behind a circuit breaker.

## Contents

1. [What the bridge reads](#1-what-the-bridge-reads)
2. [Checks on every file](#2-checks-on-every-file)
3. [Row visibility](#3-row-visibility)
4. [The circuit breaker](#4-the-circuit-breaker)
5. [The routes](#5-the-routes)
6. [Running it and testing it](#6-running-it-and-testing-it)
7. [Limits](#7-limits)

## 1. What the bridge reads

The bridge reads a KoshaDB data directory as KoshaDB v0.9.x writes it, from the granted file root (`YANTRA_FILES`, or `--files DIR` for `yantra-run`; `make serve` grants `data/`). It reads two kinds of file:

| File | What the bridge takes from it |
|---|---|
| `कोषसूची` (the manifest) | The word at offset 8 is the number of transaction ids; one 8-octet state per id follows from offset 40 (`2` = committed). The word at offset 16 is kept in `कोषअग्रलेखः`. The low 8 bits of the word at offset 32 mark which of pages 0..7 hold rows. Format 2 adds one word after the states: bit *i* marks page 8+*i*. |
| `कोषपृष्ठम्<n>` (pages 0..63, numbered in Devanagari digits: `कोषपृष्ठम्०` .. `कोषपृष्ठम्६३`) | Rows. The word at offset 16 is the number of rows (at most 512); rows start at offset 32, five 8-octet words each: key, creating transaction, deleting transaction, first value, second value. |

The bridge reads only the pages the manifest marks. A manifest that marks none of pages 0..7 has all eight read, as KoshaDB does; a missing one of those is not an error. Words are read little-endian, eight octets at a time. Manifests up to 1,280 octets are read into a buffer of that size; a larger one (up to 48 + 16,384 × 8 + 8 octets) is read again into a buffer that fits it. Every page is read into one buffer of 20,600 octets, enough for 512 rows.

KoshaDB puts a row on page *key* mod 64, or on the next page with room when that one is full. Directories written before KoshaDB v0.9.23 used *key* mod 8 and pages 8..63 for overflow. A lookup starts at page *key* mod 64 and goes through every marked page, so it finds a row either way.

The bridge reads directories that are not encrypted. An encrypted file fails its format word or its CRC-32C and is reported as a fault.

## 2. Checks on every file

The manifest is accepted only when all of these hold:

- it is at least 48 and at most 131,200 octets long;
- its first word is `HSOK` (format 1) or `ISOK` (format 2);
- it records at most 16,384 transaction ids, and its length leaves room for all of their states;
- its last 8 octets hold the CRC-32C of everything before them.

A page is accepted only when all of these hold:

- it is at least 40 and at most 20,600 octets long;
- its first word is `PAGE`;
- its last 8 octets hold the CRC-32C of everything before them;
- it has at most 512 rows, and they fit in the file.

The CRC is Castagnoli CRC-32C, computed bit by bit with the reflected polynomial `0x82F63B78` (`चक्रपरीक्षा`).

## 3. Row visibility

A row is visible when both of these hold:

- The transaction that created it is below the manifest's transaction count and has state `2`.
- It has no deleting transaction (`0`), or its deleting transaction is below the count and does not have state `2`.

A row whose deleting transaction is past the count is not visible. KoshaDB's `UPDATE` deletes the old version and creates a new one, so only the new version is visible.

```
वृत्तिः दृश्यपरीक्षा आदाय सृ ॱॱ न६४ ऽ ना ॱॱ न६४ ददाति न६४ आदि
    यदि सृ समम् ० आदि
        प्रत्यागमनम् ० ।
    इति
    यदि सृ न्यूनम् कोषलेनगणः आदि
        यदि क्लोग अङ्कः सृ अन्तः समम् २ आदि
            यदि ना समम् ० आदि
                प्रत्यागमनम् १ ।
            इति
            यदि ना न्यूनम् कोषलेनगणः आदि
                यदि क्लोग अङ्कः ना अन्तः असमम् २ आदि
                    प्रत्यागमनम् १ ।
                इति
            इति
        इति
    इति
    प्रत्यागमनम् ० ।
इति
```

Two public calls use these checks:

- **`कोषस्थितिपठनम्`** scans every marked page. It sets `कोषपङ्क्तयः` to the number of visible rows, `कोषयोगफलम्` to the sum of their first values, and `कोषचक्रशुद्धम्` to `1` when the manifest and every marked page passed their checks.
- **`कोषपङ्क्तिअन्वेषणम्`** *key* looks up one row by its key. It reads the marked pages from *key* mod 64 on and stops at the first visible row with that key. It sets `प्राप्तम्`, `प्राप्तमानम्१`, `प्राप्तमानम्२` and `प्राप्तपृष्ठम्` (the page it was found on).

## 4. The circuit breaker

Both calls set `कोषदोषः` to `1` when the manifest, or a page it marks that the call reads, is missing, too short or fails a check. KoshaDB itself refuses such a directory, and an answer without that page's rows would be wrong. That is the fault the circuit breaker (`परिपथरक्षकः`, `src/resilience.t1`) counts. A row that is simply absent is not a fault. A lookup reads pages only until it finds its row, so a damaged page further on does not stop it.

After 2 consecutive faults the breaker opens and the next 3 calls answer `503` without touching the disk. The call after that is a trial: if the read succeeds the breaker closes, otherwise it opens again. The wait is counted in calls, because a program under `yantra-run --listen` has no wall clock. The built-in server wraps the summary route like this:

```
॰ 9: KoshaDB summary, read through the bridge, behind the circuit breaker.
॰    breaker OPEN -> 17 (503, the disk is not touched); catalog fault -> 18 (502)
यदि मार्गः समम् ९ आदि
    यदि रक्षकःॱपरिपथअनुमतिः समम् ० आदि
        मार्गः भवति १७ ।
    इति अन्यथा आदि
        चरः अ९ ॱॱ न६४ भवति कोषसेतुःॱकोषस्थितिपठनम् ।
        यदि कोषसेतुःॱकोषदोषः समम् १ आदि
            अ भवति रक्षकःॱपरिपथफलम् ० ।
            मार्गः भवति १८ ।
        इति अन्यथा आदि
            अ भवति रक्षकःॱपरिपथफलम् १ ।
            अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
            अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् पङ्क्तयः इति ऽ कोषसेतुःॱकोषपङ्क्तयः समाप्तम् ।
            अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् योगः इति ऽ कोषसेतुःॱकोषयोगफलम् समाप्तम् ।
            अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् चक्रम् इति ऽ कोषसेतुःॱकोषचक्रशुद्धम् समाप्तम् ।
            अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
        इति
    इति
इति
```

The [Security guide](security.md#1-the-three-रक्षकः-mechanisms) describes the breaker with the other two `रक्षकः` mechanisms.

## 5. The routes

| Route | Latin form | Answer |
|---|---|---|
| `GET /सेवा/कोषः/स्थितिः` | `/api/db/status` | The number of visible rows, the sum of their first values, and whether the files passed their checks: `{"rows":3,"sum":75500,"crc":1}` |
| `GET /सेवा/कोषः/पङ्क्तिः?क्रमाङ्कः=N` | `/api/db/row?id=N` | One row: `{"id":102,"val1":26500,"val2":1}`; `404` when no visible row has that key |
| `GET /सेवा/परिपथः/स्थितिः` | `/api/cb/status` | The breaker's state (`0` closed, `1` open, `2` half-open) and fault count: `{"state":0,"faults":0}` |

A manifest or page fault answers `502` (`{"db":502}`); an open breaker answers `503` (`{"cb":503}`). In the Devanagari script the keys are `पङ्क्तयः`, `योगः`, `चक्रम्`, `क्रमाङ्कः`, `प्रथममानम्`, `द्वितीयमानम्`, `अवस्था` and `दोषाः`. The example responses above are the ones the test suite expects from the database KoshaDB builds in its own run.

The row route, with its `404`, and the two error answers:

```
॰ 10: one KoshaDB row by id, behind the same breaker; 404 when the row is absent
यदि मार्गः समम् १० आदि
    यदि रक्षकःॱपरिपथअनुमतिः समम् ० आदि
        मार्गः भवति १७ ।
    इति अन्यथा आदि
        चरः क्र ॱॱ न६४ भवति प्रवाहसेवाॱप्रश्नाङ्कः आरभ्य उक्तम् क्रमाङ्कः इति ऽ १० समाप्तम् ।
        चरः फ१० ॱॱ न६४ भवति कोषसेतुःॱकोषपङ्क्तिअन्वेषणम् क्र ।
        यदि कोषसेतुःॱकोषदोषः समम् १ आदि
            अ भवति रक्षकःॱपरिपथफलम् ० ।
            मार्गः भवति १८ ।
        इति अन्यथा आदि
            अ भवति रक्षकःॱपरिपथफलम् १ ।
            यदि फ१० समम् १ आदि
                अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
                अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् क्रमाङ्कः इति ऽ क्र समाप्तम् ।
                अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् प्रथममानम् इति ऽ कोषसेतुःॱप्राप्तमानम्१ समाप्तम् ।
                अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् द्वितीयमानम् इति ऽ कोषसेतुःॱप्राप्तमानम्२ समाप्तम् ।
                अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
            इति अन्यथा आदि
                प्रवाहसेवाॱस्थितिः भवति ४०४ ।
            इति
        इति
    इति
इति
यदि मार्गः समम् १७ आदि
    अ भवति दोषोत्तरम् आरभ्य उक्तम् परिपथः इति ऽ ५०३ समाप्तम् ।
इति
यदि मार्गः समम् १८ आदि
    अ भवति दोषोत्तरम् आरभ्य उक्तम् कोषः इति ऽ ५०२ समाप्तम् ।
इति
```

## 6. Running it and testing it

The bridge reads from the same file root the server is granted, so KoshaDB's files go in `data/` beside the key file `प्रवाहकुञ्जी` and `public/`:

```bash
make serve PORT=8080               # one client, then the server exits
```

The integration test needs a built KoshaDB at `../kosha_db` (or `KOSHA_ELF=path`). It runs KoshaDB once to make its files in a seed directory, then starts Pravaha on an empty directory and checks this sequence on one keep-alive connection:

1. Five `GET /api/db/status` with no database files: `502 502 503 503 503`. Two faults open the breaker; three calls fail fast.
2. KoshaDB's files are copied into the served directory.
3. `GET /api/db/status`, `GET /api/cb/status` and `GET /api/db/row?id=102`: `200 200 200`, with `{"rows":3,"sum":75500,"crc":1}`, `{"state":0,"faults":0}` and `{"id":102,"val1":26500,"val2":1}`. The half-open trial succeeded and the breaker closed.

Then it has KoshaDB add rows to the seed directory with its own commands (`bench 3000`, `update 500 7`, `update 102 1`): 3,003 rows over all 64 pages, about 47 to a page, with a format-2 manifest. KoshaDB's `bench` gives key 103+*k* the values 10,000 + 15*k* and 1 + *k* mod 5. The test checks that the bridge sees exactly what follows from that:

4. `GET /api/db/status`: `{"rows":3003,"sum":97555553,"crc":1}`. The rows on `/api/db/row` for keys 500, 3103 and 102 carry their updated or inserted values, and key 99999 answers `404`.
5. With one bit flipped in page 20, `GET /api/db/status` and `GET /api/db/row?id=148` (a key on page 20) answer `502 502`.

Without KoshaDB the test prints `SKIPPED` and the summary line says so. `PRAVAHA_REQUIRE_KOSHA=1` turns the skip into a failure; run `PRAVAHA_REQUIRE_KOSHA=1 make test` before a release.

## 7. Limits

- The bridge reads; it never writes to KoshaDB's files.
- It reads the manifest and the row pages of the main table (`कोषसूची`, `कोषपृष्ठम्०` .. `कोषपृष्ठम्६३`): at most 16,384 transaction ids and 512 rows a page. It does not read KoshaDB's write-ahead journal, so it sees what KoshaDB has checkpointed (the KoshaDB commands the test runs each end with a checkpoint). It does not read indexes, `CREATE TABLE` tables, text, vectors or graphs.
- It reads directories that are not encrypted (no TDE).
- Each row carries two values, and the routes return them as numbers.
- The key file and KoshaDB's files share one file root with `public/`, because the runtime grants one root. The [Security guide](security.md#2-path-checks-and-static-files) explains what keeps them apart.

---

[Guides](README.md) · [README](../README.md) · [Full reference](reference.md)
