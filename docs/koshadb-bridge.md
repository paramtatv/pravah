<img src="../assets/readme/banner-kosha.png" alt="The KoshaDB bridge: Pravaha reads KoshaDB page files directly, checks CRC-32C and row visibility, behind a circuit breaker" width="100%">

# The KoshaDB bridge

`कोषसेतुः` (`src/kosha_bridge.t1`) lets Pravaha read data written by **[KoshaDB](https://github.com/paramtatv/kosha)** without a network connection. The source calls it a zero-copy bridge: Pravaha opens KoshaDB's page files in the shared file root, checks each one with CRC-32C, applies the row visibility rules, and answers from what it read. The built-in server exposes it on two routes, both behind a circuit breaker.

## Contents

1. [What the bridge reads](#1-what-the-bridge-reads)
2. [Checks on every file](#2-checks-on-every-file)
3. [Row visibility](#3-row-visibility)
4. [The circuit breaker](#4-the-circuit-breaker)
5. [The routes](#5-the-routes)
6. [Running it and testing it](#6-running-it-and-testing-it)
7. [Limits](#7-limits)

## 1. What the bridge reads

The module header says what it is for:

```
॰ ============================================================================
॰ कोषसेतुः (kosha_bridge.t1) — Pravaha v0.6 Direct File Bridge to KoshaDB
॰ Reads live KoshaDB v0.4/v0.5 binary SSD files (कोषसूची, कोषपृष्ठम्०..७)
॰ directly from shared YANTRA_FILES / --files DIR, verifying Castagnoli CRC-32C
॰ (0x82F63B78) and MVCC pg_xact visibility with ZERO TCP loopback overhead!
॰ ============================================================================

सार्वजनिक चरः कोषपङ्क्तयः ॱॱ न६४ भवति ० ।
सार्वजनिक चरः कोषयोगफलम् ॱॱ न६४ भवति ० ।
सार्वजनिक चरः कोषअग्रलेखः ॱॱ न६४ भवति ० ।
सार्वजनिक चरः कोषचक्रशुद्धम् ॱॱ न६४ भवति ० ।
॰ कोषदोषः = 1 when the KoshaDB catalog (कोषसूची) was missing, short or failed its CRC-32C:
॰ the fault signal the circuit breaker (रक्षकः) counts. A row that is simply absent is not a fault.
सार्वजनिक चरः कोषदोषः ॱॱ न६४ भवति ० ।
```

The bridge reads nine files from the granted file root (`YANTRA_FILES`, or `--files DIR` for `yantra-run`; `make serve` grants `data/`):

| File | What the bridge takes from it |
|---|---|
| `कोषसूची` (the catalog) | A transaction status table: up to 128 entries of one 8-octet word each, starting at offset 40. The word at offset 8 is the number of entries; the word at offset 16 is kept in `कोषअग्रलेखः` |
| `कोषपृष्ठम्०` .. `कोषपृष्ठम्७` (eight pages) | Rows. The word at offset 16 is the number of rows; rows start at offset 32, five 8-octet words each: key, creating transaction, deleting transaction, first value, second value |

The files are read whole into fixed buffers: 1,280 octets for the catalog, 1,408 octets for a page. Words are read little-endian, eight octets at a time.

## 2. Checks on every file

The catalog is accepted only when:

- it is at least 48 and at most 1,280 octets long;
- its first word holds the catalog's magic number;
- its last 8 octets hold the CRC-32C of everything before them.

A page is used only when it is longer than 39 and shorter than 1,409 octets, its first word holds the page magic number, and its last 8 octets hold the CRC-32C of everything before them. A page that fails any check is skipped.

The CRC is Castagnoli CRC-32C, computed bit by bit with the reflected polynomial `0x82F63B78`:

```
वृत्तिः चक्रपरीक्षा आदाय पात्रम् ॱॱ अङ्कः अन्तः अ८ ऽ आरम्भः ॱॱ न६४ ऽ दैर्घ्यम् ॱॱ न६४ ददाति न६४ आदि
    चरः अवशेषः ॱॱ न६४ भवति ४२९४९६७२९५ ।
    चरः बहुपदम् ॱॱ न६४ भवति २१९७१७५१६० ।
    चरः क्रमः ॱॱ न६४ भवति ० ।
    यावत् क्रमः न्यूनम् दैर्घ्यम् आदि
        चरः अष्टकम् ॱॱ न६४ भवति पात्रम् अङ्कः आरभ्य आरम्भः योगः क्रमः समाप्तम् अन्तः ।
        अवशेषः भवति विशेष् आरभ्य अवशेषः ऽ अष्टकम् समाप्तम् ।
        चरः बिन्दुः ॱॱ न६४ भवति ० ।
        यावत् बिन्दुः न्यूनम् ८ आदि
            चरः नि ॱॱ न६४ भवति अवशेषः युक् १ ।
            अवशेषः भवति अवशेषः दक्षिणसृ १ ।
            यदि नि समम् १ आदि
                अवशेषः भवति विशेष् आरभ्य अवशेषः ऽ बहुपदम् समाप्तम् ।
            इति
            बिन्दुः भवति बिन्दुः योगः १ ।
        इति
        क्रमः भवति क्रमः योगः १ ।
    इति
    प्रत्यागमनम् आरभ्य विशेष् आरभ्य अवशेषः ऽ ४२९४९६७२९५ समाप्तम् समाप्तम् युक् ४२९४९६७२९५ ।
इति
```

## 3. Row visibility

A row is visible when the transaction that created it is recorded in the catalog's status table with status `2`, and either it has no deleting transaction (`0`) or its deleting transaction does not have status `2`. Transaction numbers must be below 128 to be looked up; a row whose creating transaction is `0` or 128 and above is not visible, and neither is a row whose deleting transaction is 128 and above. This is the check in `कोषस्थितिपठनम्`:

```
चरः दृश्यम् ॱॱ न६४ भवति ० ।
यदि सृ अधिकम् ० आदि
    यदि सृ न्यूनम् १२८ आदि
        यदि क्लोग अङ्कः सृ अन्तः समम् २ आदि
            यदि ना समम् ० आदि
                दृश्यम् भवति १ ।
            इति अन्यथा आदि
                यदि ना न्यूनम् १२८ आदि
                    यदि क्लोग अङ्कः ना अन्तः असमम् २ आदि
                        दृश्यम् भवति १ ।
                    इति
                इति
            इति
        इति
    इति
इति
यदि दृश्यम् समम् १ आदि
    कोषपङ्क्तयः भवति कोषपङ्क्तयः योगः १ ।
    कोषयोगफलम् भवति कोषयोगफलम् योगः मा१ ।
इति
```

Two public calls use these checks:

- **`कोषस्थितिपठनम्`** scans all eight pages. It sets `कोषपङ्क्तयः` to the number of visible rows, `कोषयोगफलम्` to the sum of their first values, and `कोषचक्रशुद्धम्` to `1` when the catalog passed its checks.
- **`कोषपङ्क्तिअन्वेषणम्`** key looks up one row by its key. It reads page `key % 8` first, then the following pages in turn, and stops at the first visible row with that key. It sets `प्राप्तम्`, `प्राप्तमानम्१`, `प्राप्तमानम्२` and `प्राप्तपृष्ठम्` (the page it was found on).

## 4. The circuit breaker

Both calls set `कोषदोषः` to `1` when the catalog is missing, too short or fails its CRC-32C. That is the fault the circuit breaker (`परिपथरक्षकः`, `src/resilience.t1`) counts. A row that is simply absent is not a fault, and neither is a page that fails its check.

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
| `GET /सेवा/कोषः/स्थितिः` | `/api/db/status` | The number of visible rows, the sum of their first values, and whether the catalog passed: `{"rows":3,"sum":75500,"crc":1}` |
| `GET /सेवा/कोषः/पङ्क्तिः?क्रमाङ्कः=N` | `/api/db/row?id=N` | One row: `{"id":102,"val1":26500,"val2":1}`; `404` when no visible row has that key |
| `GET /सेवा/परिपथः/स्थितिः` | `/api/cb/status` | The breaker's state (`0` closed, `1` open, `2` half-open) and fault count: `{"state":0,"faults":0}` |

A catalog fault answers `502` (`{"db":502}`); an open breaker answers `503` (`{"cb":503}`). In the Devanagari script the keys are `पङ्क्तयः`, `योगः`, `चक्रम्`, `क्रमाङ्कः`, `प्रथममानम्`, `द्वितीयमानम्`, `अवस्था` and `दोषाः`. The example responses above are the ones the test suite expects from the database KoshaDB builds in its own run.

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

Without KoshaDB the test prints `SKIPPED` and the summary line says so. `PRAVAHA_REQUIRE_KOSHA=1` turns the skip into a failure; run `PRAVAHA_REQUIRE_KOSHA=1 make test` before a release.

## 7. Limits

- The bridge reads; it never writes to KoshaDB's files.
- It reads the fixed file set above: one catalog, eight pages, a catalog of at most 1,280 octets and pages of at most 1,408 octets, and at most 128 transaction status entries. The module header names the files of KoshaDB v0.4/v0.5.
- Each row carries two values, and the routes return them as numbers.
- The key file and KoshaDB's files share one file root with `public/`, because the runtime grants one root. The [Security guide](security.md#2-path-checks-and-static-files) explains what keeps them apart.

---

[Guides](README.md) · [README](../README.md) · [Full reference](reference.md)
