<img src="../assets/readme/banner-kosha.png" alt="The KoshaDB bridge: Pravaha reads KoshaDB page files directly, checks CRC-32C and row visibility, behind a circuit breaker" width="100%">

# The KoshaDB bridge

`कोषसेतुः` (`src/kosha_bridge.t1`) lets Pravaha read data written by **[KoshaDB](https://github.com/paramtatv/kosha)** without a network connection. Pravaha opens KoshaDB's manifest and page files in the shared file root, checks each one with CRC-32C, and applies the row visibility rules. It also takes KoshaDB's commit journal and write-ahead log into account, as KoshaDB's own start does, and answers from what it read. The built-in server exposes it on two routes, both behind a circuit breaker.

## Contents

1. [What the bridge reads](#1-what-the-bridge-reads)
2. [Checks on every file](#2-checks-on-every-file)
3. [Row visibility](#3-row-visibility)
4. [The circuit breaker](#4-the-circuit-breaker)
5. [The routes](#5-the-routes)
6. [Running it and testing it](#6-running-it-and-testing-it)
7. [Limits](#7-limits)

## 1. What the bridge reads

The bridge reads a KoshaDB data directory as KoshaDB v0.9.x writes it, from the granted file root (`YANTRA_FILES`, or `--files DIR` for `yantra-run`; `make serve` grants `data/`). It reads four kinds of file, in the order KoshaDB's start reads them:

| File | What the bridge takes from it |
|---|---|
| `कोषदैनिकी` (the commit journal) | A whole journal holds the images of a commit's files. The bridge reads the manifest and any page the journal holds from the journal, not from its file. See [Recovery files](#recovery-files) below. |
| `कोषसूची` (the manifest) | The word at offset 8 is the number of transaction ids; one 8-octet state per id follows from offset 40 (`2` = committed). The word at offset 16 is the last WAL number; it is kept in `कोषअग्रलेखः`, raised to the highest number in the log. The word at offset 24 is the last checkpoint's WAL number. The low 8 bits of the word at offset 32 mark which of pages 0..7 hold rows. Format 2 adds one word after the states: bit *i* marks page 8+*i*. |
| `कोषपृष्ठम्<n>` (pages 0..63, numbered in Devanagari digits: `कोषपृष्ठम्०` .. `कोषपृष्ठम्६३`) | Rows. The word at offset 16 is the number of rows (at most 512); rows start at offset 32, five 8-octet words each: key, creating transaction, deleting transaction, first value, second value. |
| `कोषअग्रलेखः` (the write-ahead log) | Transaction states, and the committed changes that the last checkpoint does not cover. See [Recovery files](#recovery-files) below. |

The bridge reads only the pages the manifest marks. A manifest that marks none of pages 0..7 has all eight read, as KoshaDB does; a missing one of those is not an error. Words are read little-endian, eight octets at a time. Manifests up to 1,280 octets are read into a buffer of that size; a larger one (up to 48 + 16,384 × 8 + 8 octets) is read again into a buffer that fits it. Every page is read into one buffer of 20,600 octets, enough for 512 rows.

KoshaDB puts a row on page *key* mod 64, or on the next page with room when that one is full. Directories written before KoshaDB v0.9.23 used *key* mod 8 and pages 8..63 for overflow. A lookup starts at page *key* mod 64 and goes through every marked page, so it finds a row either way.

The bridge reads directories that are not encrypted. An encrypted file fails its format word or its CRC-32C and is reported as a fault.

### Recovery files

KoshaDB writes the manifest and pages at a checkpoint. Two files cover what happens between checkpoints, and KoshaDB's next start uses both. The bridge uses them the same way, in memory, and never writes them.

**The commit journal `कोषदैनिकी`.** KoshaDB writes all the images of a commit into the journal in one write, then into their own files. A start that finds a whole journal writes it out again. KoshaDB empties the journal before any later write it does not cover, so a whole journal is never older than the files it names. The bridge therefore reads the manifest and every page the journal holds from the journal. The journal has one of two forms:

- **`KOSHAJN2`:** a header (format word, 0, number of images *n*, total length), then *n* records, then two running sums.
  - Each record is target, name length, image length, name, image. Target 0 is the named file, and 8..63 is that row page.
  - The sums are *s1* (the three numbers of each record and every octet) and *s2* (the sum of the successive *s1*).
  - The bridge checks the length, the bounds of every record and both sums.
- **One file:** the journal is the image of a single row page or of the manifest, with a good CRC-32C.

A journal that fails these checks was cut short, and KoshaDB drops it because no file was touched before it was whole. The bridge ignores it too. A sealed journal (`KOSHAJS2`) exists only under a master key and is a fault. The journal buffer starts at 4,096 octets and grows 16 times at a time up to 16 MiB; a larger journal is a fault.

**The write-ahead log `कोषअग्रलेखः`.** KoshaDB's CLI stages its changes there, and a checkpoint writes the pages and empties the log (8 zero octets). Records are left only when a process stopped before its checkpoint, for example KoshaDB's `crash-sim`. Each record is 56 octets: WAL number, transaction, action, key, first value, second value, and the CRC-32C of those 48 octets. The actions are 1 begin, 2 insert, 3 update, 4 delete, 5 commit and 6 abort. The bridge follows KoshaDB's three recovery passes:

1. **Analysis.** Every whole record is checked. Begin, commit and abort set the transaction's state to 1, 2 and 3, and new ids extend the manifest's table. Octets after the last whole record are a torn tail, which KoshaDB drops, and so does the bridge. A whole record with a wrong CRC-32C is a fault.
2. **Redo.** Inserts, updates and deletes of committed transactions are applied in order when their WAL number is above the manifest's checkpoint number (the word at offset 24). An insert adds a row. An update sets the first value of the key's row and keeps the second. A delete removes the row. An update or delete of a key with no row does nothing.
3. **Undo.** A transaction still at state 1 is not committed, so its rows are not visible.

The redo works on the rows of the keys the records touch. Each key's row before the records is the first visible row in page order, which is the row KoshaDB's redo changes. The summary then replaces those keys' rows with their rows after the records.

KoshaDB's `crash-sim` can insert a key that already has a row. The key then has two rows, and both count in the summary. A later update or delete of that key, or a lookup of it, is a fault, because the bridge cannot tell which of the two rows KoshaDB would change or return.

A v0.9.7 checkpoint journal left in the log, which KoshaDB finishes at its next start, is a fault. So is a log larger than the largest KoshaDB writes (1,024 records and a torn tail, 57,400 octets).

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

- **`कोषस्थितिपठनम्`** scans every marked page and applies the log's records. It sets `कोषपङ्क्तयः` to the number of visible rows, `कोषयोगफलम्` to the sum of their first values, and `कोषचक्रशुद्धम्` to `1` when the journal, the manifest, every marked page and the log passed their checks.
- **`कोषपङ्क्तिअन्वेषणम्`** *key* looks up one row by its key. It reads the marked pages from *key* mod 64 on, stops at the first visible row with that key, and then applies the log's records for that key. It sets `प्राप्तम्`, `प्राप्तमानम्१`, `प्राप्तमानम्२` and `प्राप्तपृष्ठम्`. `प्राप्तपृष्ठम्` is the page the row was found on, or 64 when the row's values come from the log.

## 4. The circuit breaker

Both calls set `कोषदोषः` to `1` when the manifest, or a page it marks that the call reads, is missing, too short or fails a check. KoshaDB itself refuses such a directory, and an answer without that page's rows would be wrong. They do the same for a damaged log record, a sealed or v0.9.7 journal, and a key the log leaves with two rows when that key is looked up or changed again (see [Recovery files](#recovery-files)). That is the fault the circuit breaker (`परिपथरक्षकः`, `src/resilience.t1`) counts. A row that is simply absent is not a fault. A lookup reads pages only until it finds its row, so a damaged page further on does not stop it.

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

Then it checks the recovery files against KoshaDB's own `recover` and `find` on the same directories:

6. **KoshaDB's `crash-sim`** on a copy of the 3,003-row directory commits an insert of key 201 (already in the table), leaves an insert of key 202 uncommitted, and leaves a torn tail. The bridge gives `{"rows":3004,"sum":97654553,"crc":1}`; key 202 keeps its old row; key 201, which now has two rows, answers `502`.
7. **A log written by `tests/kosha_files.py wal`** holds three transactions:
   - one commits an update of key 102 to 777, a delete of key 101 and an insert of key 5000;
   - one updates key 103 and never commits;
   - one inserts key 5001 and aborts.

   The bridge gives `{"rows":3003,"sum":97532329,"crc":1}`: key 102 is 777, key 5000 is there, key 103 is unchanged, and keys 101 and 5001 answer `404`. With one bit flipped in a record, the status route answers `502`.
8. **A pending journal (`tests/kosha_files.py journal`).** KoshaDB runs `update 3103 42` and `bench 10` on a copy of the directory, and the files that changed go into a journal in another copy. The bridge gives that copy's new state: `{"rows":3013,"sum":97601420,"crc":1}`, with key 3103 at 42. When the journal is cut short by one octet, the bridge gives the old state.

Without KoshaDB the test prints `SKIPPED` and the summary line says so. `PRAVAHA_REQUIRE_KOSHA=1` turns the skip into a failure; run `PRAVAHA_REQUIRE_KOSHA=1 make test` before a release.

## 7. Limits

- The bridge reads; it never writes to KoshaDB's files.
- It reads the main table `t`: the manifest, the row pages (`कोषसूची`, `कोषपृष्ठम्०` .. `कोषपृष्ठम्६३`), the commit journal and the write-ahead log. That allows at most 16,384 transaction ids and 512 rows a page.
- It does not read indexes, `CREATE TABLE` tables, text, vectors or graphs. `CREATE TABLE` tables carry department ownership (`ALTER TABLE … DEPT`), and KoshaDB enforces that, together with its roles, only when it is asked through its own server.
- The bridge answers the main table without KoshaDB's tenant row filter, and that was so before this change. Grant it only directories whose table `t` any client of the route may read.
- It reads directories that are not encrypted (no TDE). An encrypted directory is a fault. Reading one would mean giving Pravaha KoshaDB's master key, which KoshaDB keeps out of the data directory and hands only to its own process. It would also mean porting ChaCha20 and Poly1305, and KoshaDB's write-order table, which detects a rolled-back file.
- Each row carries two values, and the routes return them as numbers.
- The key file and KoshaDB's files share one file root with `public/`, because the runtime grants one root. The [Security guide](security.md#2-path-checks-and-static-files) explains what keeps them apart.

---

[Guides](README.md) · [README](../README.md) · [Full reference](reference.md)
