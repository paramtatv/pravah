<img src="../assets/readme/banner-api.png" alt="Build an API with प्रवाहसेवा: routes, two scripts, JSON, forms, cookies, uploads and responses" width="100%">

# Build an API

An application is one `.t1` module that imports the framework, `प्रवाहसेवा` (`src/seva.t1`). It registers its routes, then pulls requests one at a time with `प्रतीक्षा` and answers each with `प्रेषणम्`. The smallest complete program is in the [README](../README.md#write-your-own-application). This guide walks through the rest of the API, with code taken from [`examples/namaste.t1`](../examples/namaste.t1). Every call is listed in one table in the [full reference](reference.md#the-api-प्रवाहसेवा-srcsevat1).

## Contents

1. [The shape of an application](#1-the-shape-of-an-application)
2. [Routes: method, path and query](#2-routes-method-path-and-query)
3. [Two scripts, one name](#3-two-scripts-one-name)
4. [JSON request bodies](#4-json-request-bodies)
5. [Forms and multipart](#5-forms-and-multipart)
6. [Cookies, signed cookies and sessions](#6-cookies-signed-cookies-and-sessions)
7. [Long bodies and uploads](#7-long-bodies-and-uploads)
8. [Responses](#8-responses)
9. [WebSockets](#9-websockets)
10. [Who is asking: tokens and Basic auth](#10-who-is-asking-tokens-and-basic-auth)
11. [HTTP/2](#11-http2)
12. [Behind a proxy](#12-behind-a-proxy)
13. [What the framework does for you, and its limits](#13-what-the-framework-does-for-you-and-its-limits)

## 1. The shape of an application

The entry function is `मुख्यम्`. It registers routes by number, sets any switches, and then loops on `प्रतीक्षा`. `प्रतीक्षा` returns `१` when a request is ready and `०` when the connection has ended. `प्राप्तमार्गः` is the number you registered for the route that matched (`०` if none). The example's loop starts like this:

```
॰ प्रतीक्षा returns १ for a request to answer. For the upload route alone it also returns
॰ २ (a piece of the body has arrived; nothing to answer yet) and ३ (the upload ended early).
चरः घटना ॱॱ न६४ भवति प्रवाहसेवाॱप्रतीक्षा ।
यावत् घटना असमम् ० आदि
    चरः मार्गः ॱॱ न६४ भवति प्रवाहसेवाॱप्राप्तमार्गः ।
    यदि घटना समम् ३ आदि
        मार्गः भवति ० ।
    इति
```

and ends like this:

```
        ॰ sends the answer; does nothing after a piece, when there is nothing to answer yet
        अ भवति प्रवाहसेवाॱप्रेषणम् ।
        घटना भवति प्रवाहसेवाॱप्रतीक्षा ।
    इति
    प्रत्यागमनम् ० ।
इति
```

Build and serve an application with:

```bash
make app APP=examples/namaste.t1 PORT=8080     # build the app with the framework and serve it
```

Sassembly has no function values yet, so there is no `use(fn)`: code that must run before every route goes at the top of the application's loop, after `प्रतीक्षा`. To answer there and skip the route, set `स्थितिः` and clear the route number your loop dispatches on, as the example does for its session routes when it has no start number.

## 2. Routes: method, path and query

A route is registered with a number and a name. The method is chosen by the call:

| Method | Call |
|---|---|
| `GET` | `पठनमार्गः` |
| `POST` | `लेखनमार्गः` |
| `PUT` | `स्थापनमार्गः` |
| `DELETE` | `लोपमार्गः` |
| `PATCH` | `परिवर्तनमार्गः` |
| `OPTIONS` | `विकल्पमार्गः` (in place of the framework's own `204`) |
| `GET /` | `मूलमार्गः` number |

A space in the name separates path segments. A digit `१`..`९` as a segment is a path parameter: `उक्तम् जनः १ इति` answers `/जनः/<anything>` and `/janah/<anything>`. Read it with `मार्गाङ्गाङ्कः` (number), `मार्गाङ्गमानम्` (JSON text), `मार्गाङ्गदैर्घ्यम्` or `मार्गाङ्गवर्णः`. `०` as the last segment takes the rest of the path: `उक्तम् पत्राणि ० इति` answers `/पत्राणि/a/b/c`, and the rest is parameter number `०`.

The example registers its routes like this:

```
चरः अ ॱॱ न६४ भवति ० ।
अ भवति प्रवाहसेवाॱमूलमार्गः १ ।
अ भवति प्रवाहसेवाॱपठनमार्गः आरभ्य २ ऽ उक्तम् नमस्ते इति समाप्तम् ।
अ भवति प्रवाहसेवाॱपठनमार्गः आरभ्य ३ ऽ उक्तम् गणना वर्गः इति समाप्तम् ।
अ भवति प्रवाहसेवाॱलेखनमार्गः आरभ्य ४ ऽ उक्तम् गणना योगः इति समाप्तम् ।
अ भवति प्रवाहसेवाॱपठनमार्गः आरभ्य ५ ऽ उक्तम् सूची इति समाप्तम् ।
॰ a digit in a route name is a path parameter
अ भवति प्रवाहसेवाॱपठनमार्गः आरभ्य ६ ऽ उक्तम् जनः १ इति समाप्तम् ।
अ भवति प्रवाहसेवाॱपठनमार्गः आरभ्य ७ ऽ उक्तम् गुणनम् १ २ इति समाप्तम् ।
॰ ० in a route name is the rest of the path. This application serves no file over १३१०७२ octets.
अ भवति प्रवाहसेवाॱपठनमार्गः आरभ्य ८ ऽ उक्तम् पत्राणि ० इति समाप्तम् ।
प्रवाहसेवाॱपत्रसीमा भवति १३१०७२ ।
॰ and of what it writes itself: ५१२ KiB
प्रवाहसेवाॱउत्तरसीमा भवति ५२४२८८ ।
```

A path parameter is read back by its number:

```
यदि मार्गः समम् ६ आदि
    अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
    अ भवति प्रवाहसेवाॱकुञ्जी उक्तम् नाम इति ।
    अ भवति प्रवाहसेवाॱमार्गाङ्गमानम् १ ।
    अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
इति
```

Query parameters are read by name: `प्रश्नाङ्कः` name, default → number; `प्रश्नपाठः` name, buffer → decoded text length. A query name is matched in either spelling: `?सङ्ख्या=12` or `?sankhyaa=12`.

**Route groups.** Routes registered between `मार्गसमूहः` and `मार्गसमूहान्तः` have the group's path in front of their own, as an Express `Router` mounted with `app.use`. The built-in server keeps its administrator's routes in group `१`:

```
अ भवति प्रवाहसेवाॱमार्गसमूहः आरभ्य १ ऽ उक्तम् सेवा प्रबन्धः इति समाप्तम् ।
अ भवति प्रवाहसेवाॱमूलमार्गः ३३ ।                                          ॰ GET /सेवा/प्रबन्धः
अ भवति प्रवाहसेवाॱपठनमार्गः आरभ्य ३४ ऽ उक्तम् अहम् इति समाप्तम् ।           ॰ GET /सेवा/प्रबन्धः/अहम्
अ भवति प्रवाहसेवाॱमार्गसमूहान्तः ।
```

`मूलमार्गः` inside a group answers the group's own path. Groups nest eight deep. After a match, `प्राप्तसमूहः` is the route's innermost group and `समूहान्तर्गतम्` number says whether the route is inside that group at any depth. A check for the whole group goes in the loop, before the routes' own answers. Section 10 shows one.

**Virtual hosts.** `आतिथेयशब्दः` lists a host name, eight ASCII octets to a word, and `आतिथेयान्तः` closes it. Routes registered after that answer only requests whose `Host` header names that host, until `आतिथेयचयनम्` `०` goes back to routes for any host. A name that starts with `*.` stands for every name below it:

```
अ भवति प्रवाहसेवाॱआतिथेयशब्दः ८०८३५२५३२९४७७५३०७३९ ।    ॰ "status.p"
अ भवति प्रवाहसेवाॱआतिथेयशब्दः ८३७१७३५८५८२६७९७१९५४ ।    ॰ "ravaha.t"
अ भवति प्रवाहसेवाॱआतिथेयशब्दः ७६३१७१७ ।                 ॰ "est"
अ भवति प्रवाहसेवाॱआतिथेयान्तः ।
अ भवति प्रवाहसेवाॱमूलमार्गः ३० ।                          ॰ / on status.pravaha.test
अ भवति प्रवाहसेवाॱआतिथेयचयनम् ० ।
अ भवति प्रवाहसेवाॱमूलमार्गः १ ।                           ॰ / on any other host
```

Letter case, a port and a final dot in the `Host` header are ignored. Routes are tried in the order they were registered, so register a host's routes before routes for any host with the same path. `प्राप्तआतिथेयः` is the listed host the request named (`०` none).

Inside the loop, `विधिः` gives the method and `प्राप्तलिपिः` the script the request came in. Request headers are read with `शीर्षान्वेषणम्` and `शीर्षाङ्कः` (the header name is ASCII, packed eight octets per word). The raw request is `निवेदनवर्णः` position; the target runs from `लक्ष्यआरम्भः` to `लक्ष्यअन्तः`.

## 3. Two scripts, one name

Sassembly source is Devanagari, so route names, query names and JSON keys are written in Devanagari. Each name also has one fixed ASCII spelling, the Pravaha Latin form, produced by `src/lipi.t1`:

- A route is matched in both spellings for every request, so a Latin path can carry a Devanagari parameter value (`/janah/राम`) and the other way round. JSON keys follow the spelling of the route that matched.
- A route answers at both spellings: `उक्तम् गणना वर्गः इति` is `/गणना/वर्गः` and `/gananaa/vargah`. A space in the name separates path segments.
- A query parameter is matched in either spelling: `?सङ्ख्या=12` or `?sankhyaa=12`.
- JSON keys written with `कुञ्जी` follow the script of the request path. Text values are sent as written.

The Latin form is lossy by design (ट and त both give `t`, श and ष both give `sh`, long vowels double: आ is `aa`). Two different Devanagari names can share a Latin form; the first one registered wins. The Devanagari form is the exact one.

To give a name a Latin form of your own, call `लातिननाम` name, Latin form before the routes that use the name: `स्वास्थ्यम्` then answers as `health` in place of its transliteration. It applies to path segments, query names, JSON keys and name values.

## 4. JSON request bodies

The JSON readers find a member by its Devanagari name or its Latin form:

- `देहवस्त्वन्वेषणम्` name → the kind of that member (`०` absent, `१` text, `२` number, `३` object, `४` list, `५` true, `६` false, `७` null).
- `देहवस्त्वङ्कः` name, default → whole number.
- `देहवस्तुदशमाङ्कः` name, digits, default → the number times ten to that power (`12.5` with `२` is `१२५०`).
- `देहवस्तुपाठः` name, buffer → decoded text length.

```
॰ a JSON body: members by name; देहवस्त्वन्वेषणम् says what kind of value a member has
यदि मार्गः समम् १० आदि
    चरः वदै ॱॱ न६४ भवति प्रवाहसेवाॱदेहवस्तुपाठः आरभ्य उक्तम् नाम इति ऽ पाठपात्रम् समाप्तम् ।
    चरः वआयुः ॱॱ न६४ भवति प्रवाहसेवाॱदेहवस्त्वङ्कः आरभ्य उक्तम् आयुः इति ऽ ० समाप्तम् ।
    चरः वप्रकारः ॱॱ न६४ भवति प्रवाहसेवाॱदेहवस्त्वन्वेषणम् उक्तम् सूची इति ।
    अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
    अ भवति प्रवाहसेवाॱकुञ्जी उक्तम् नाम इति ।
    अ भवति प्रवाहसेवाॱपाठखण्डमानम् आरभ्य पाठपात्रम् ऽ ० ऽ वदै समाप्तम् ।
    ॰ दशमयुग्मम् with ० digits writes a whole number with its sign
    अ भवति प्रवाहसेवाॱदशमयुग्मम् आरभ्य उक्तम् आयुः इति ऽ वआयुः ऽ ० समाप्तम् ।
    अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् प्रकारः इति ऽ वप्रकारः समाप्तम् ।
    अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
इति
```

**Nested JSON.** `देहवस्तुप्रवेशः` name steps into a member that is an object or a list; the readers then look there. `देहवस्तुनिर्गमः` steps back out, `देहवस्तुमूलम्` returns to the whole body. In a list: `देहसूचीदैर्घ्यम्`, `देहसूच्यङ्गम्` index → kind, `देहसूच्यङ्कः`, `देहसूचीदशमाङ्कः`, `देहसूचीपाठः`, and `देहसूचीप्रवेशः` index to step into an element. Up to 32 levels.

```
॰ a nested JSON body: step into a member, read it, step back out
॰   {"ग्राहकः":{"नाम":"..."},"वस्तूनि":[{"मूल्यम्":12.5,"गणना":2}, ...],"अपचयः":-1.25}
यदि मार्गः समम् १३ आदि
    चरः ग्रादै ॱॱ न६४ भवति ० ।
    चरः क्रप्र ॱॱ न६४ भवति प्रवाहसेवाॱदेहवस्तुप्रवेशः उक्तम् ग्राहकः इति ।
    यदि क्रप्र समम् ३ आदि
        ग्रादै भवति प्रवाहसेवाॱदेहवस्तुपाठः आरभ्य उक्तम् नाम इति ऽ पाठपात्रम् समाप्तम् ।
        अ भवति प्रवाहसेवाॱदेहवस्तुनिर्गमः ।
    इति
    अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
    अ भवति प्रवाहसेवाॱकुञ्जी उक्तम् ग्राहकः इति ।
    अ भवति प्रवाहसेवाॱपाठखण्डमानम् आरभ्य पाठपात्रम् ऽ ० ऽ ग्रादै समाप्तम् ।
    ॰ prices are read in hundredths: there are no fractions in this language
    चरः क्रकुलम् ॱॱ न६४ भवति ० ।
    चरः वगणः ॱॱ न६४ भवति ० ।
    क्रप्र भवति प्रवाहसेवाॱदेहवस्तुप्रवेशः उक्तम् वस्तूनि इति ।
    यदि क्रप्र समम् ४ आदि
        वगणः भवति प्रवाहसेवाॱदेहसूचीदैर्घ्यम् ।
        चरः वक्र ॱॱ न६४ भवति ० ।
        यावत् वक्र न्यूनम् वगणः आदि
            चरः अप्र ॱॱ न६४ भवति प्रवाहसेवाॱदेहसूचीप्रवेशः वक्र ।
            यदि अप्र समम् ३ आदि
                चरः मूल्यम् ॱॱ न६४ भवति प्रवाहसेवाॱदेहवस्तुदशमाङ्कः आरभ्य उक्तम् मूल्यम् इति ऽ २ ऽ ० समाप्तम् ।
                चरः वगणना ॱॱ न६४ भवति प्रवाहसेवाॱदेहवस्त्वङ्कः आरभ्य उक्तम् गणना इति ऽ १ समाप्तम् ।
                क्रकुलम् भवति क्रकुलम् योगः आरभ्य मूल्यम् गुणनम् वगणना समाप्तम् ।
                अ भवति प्रवाहसेवाॱदेहवस्तुनिर्गमः ।
            इति
            वक्र भवति वक्र योगः १ ।
        इति
        अ भवति प्रवाहसेवाॱदेहवस्तुनिर्गमः ।
    इति
    ॰ a number below zero is its two's complement, so adding it takes it away
    चरः अपचयः ॱॱ न६४ भवति प्रवाहसेवाॱदेहवस्तुदशमाङ्कः आरभ्य उक्तम् अपचयः इति ऽ २ ऽ ० समाप्तम् ।
    क्रकुलम् भवति क्रकुलम् योगः अपचयः ।
    अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् वस्तूनि इति ऽ वगणः समाप्तम् ।
    अ भवति प्रवाहसेवाॱदशमयुग्मम् आरभ्य उक्तम् अपचयः इति ऽ अपचयः ऽ २ समाप्तम् ।
    अ भवति प्रवाहसेवाॱदशमयुग्मम् आरभ्य उक्तम् योगः इति ऽ क्रकुलम् ऽ २ समाप्तम् ।
    अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
इति
```

**Numbers below zero.** A reader returns one as its two's complement, so adding it subtracts; `अङ्कऋणम्` is `१` after reading one. Comparisons in Sassembly are unsigned, so test `अङ्कऋणम्` rather than comparing with zero. `दशममानम्` / `दशमयुग्मम्` value, digits write such a number back with its sign and that many fraction digits.

**A body that is not JSON.** With `वस्तुदेहपरीक्षा` `१` (the default), a request whose Content-Type is `application/json` or ends in `+json` and whose body is not exactly one JSON value is answered `400` before it reaches the application, and the next request on the connection is still read. Checked: the grammar of RFC 8259, text in well-formed UTF-8, nesting up to 64 levels. Set it to `०` to see such bodies yourself; `देहवस्तुपरीक्षा` → `१` when the body is JSON, and `देहवस्तुप्रकारः` → `१` when the Content-Type says JSON.

The JSON reader builds nothing in memory: it finds a member or a list element where it lies, so stepping through a list of n elements one by one costs n scans of that list. It reads text (all escapes, `\u` and surrogate pairs included) and numbers with a sign, a fraction and an exponent, up to 9,223,372,036,854,775,800 either way.

## 5. Forms and multipart

`रूपाङ्कः` name, default → number. `रूपपाठः` name, buffer → text length. They read a body sent as `application/x-www-form-urlencoded` or as `multipart/form-data`; with any other Content-Type there are no fields.

```
॰ a form: रूपपाठः decodes a text field, रूपाङ्कः reads a number
यदि मार्गः समम् ९ आदि
    चरः रूदै ॱॱ न६४ भवति प्रवाहसेवाॱरूपपाठः आरभ्य उक्तम् नाम इति ऽ पाठपात्रम् समाप्तम् ।
    अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
    अ भवति प्रवाहसेवाॱकुञ्जी उक्तम् नाम इति ।
    अ भवति प्रवाहसेवाॱपाठखण्डमानम् आरभ्य पाठपात्रम् ऽ ० ऽ रूदै समाप्तम् ।
    अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् आयुः इति ऽ आरभ्य प्रवाहसेवाॱरूपाङ्कः आरभ्य उक्तम् आयुः इति ऽ ० समाप्तम् समाप्तम् समाप्तम् ।
    अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
इति
```

**Uploaded files.** `रूपपत्रम्` name → `१` when a multipart form carries a file under that field. The file's octets are then in the body from `रूपपत्रारम्भः`, `रूपपत्रदैर्घ्यम्` of them: read them with `देहवर्णः`. `रूपपत्रनाम` buffer and `रूपपत्रप्रकारः` buffer give the name and Content-Type the client sent; a name sent as `filename*=UTF-8''...` is preferred and decoded. The name is the client's word: check it before using it as a path.

```
॰ a multipart form: रूपपाठः reads a text field as before; रूपपत्रम् finds a file
यदि मार्गः समम् १४ आदि
    चरः शीदै ॱॱ न६४ भवति प्रवाहसेवाॱरूपपाठः आरभ्य उक्तम् शीर्षकम् इति ऽ पाठपात्रम् समाप्तम् ।
    अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
    अ भवति प्रवाहसेवाॱकुञ्जी उक्तम् शीर्षकम् इति ।
    अ भवति प्रवाहसेवाॱपाठखण्डमानम् आरभ्य पाठपात्रम् ऽ ० ऽ शीदै समाप्तम् ।
    चरः पत्रमस्ति ॱॱ न६४ भवति प्रवाहसेवाॱरूपपत्रम् उक्तम् पत्रम् इति ।
    यदि पत्रमस्ति समम् १ आदि
        चरः पनादै ॱॱ न६४ भवति प्रवाहसेवाॱरूपपत्रनाम पाठपात्रम् ।
        अ भवति प्रवाहसेवाॱकुञ्जी उक्तम् पत्रनाम इति ।
        अ भवति प्रवाहसेवाॱपाठखण्डमानम् आरभ्य पाठपात्रम् ऽ ० ऽ पनादै समाप्तम् ।
        चरः पप्रदै ॱॱ न६४ भवति प्रवाहसेवाॱरूपपत्रप्रकारः पाठपात्रम् ।
        अ भवति प्रवाहसेवाॱकुञ्जी उक्तम् प्रकारः इति ।
        अ भवति प्रवाहसेवाॱपाठखण्डमानम् आरभ्य पाठपात्रम् ऽ ० ऽ पप्रदै समाप्तम् ।
        अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् दैर्घ्यम् इति ऽ प्रवाहसेवाॱरूपपत्रदैर्घ्यम् समाप्तम् ।
        ॰ the file's octets are in the body from रूपपत्रारम्भः: here, their sum
        चरः पयोगः ॱॱ न६४ भवति ० ।
        चरः पक्र ॱॱ न६४ भवति ० ।
        यावत् पक्र न्यूनम् प्रवाहसेवाॱरूपपत्रदैर्घ्यम् आदि
            पयोगः भवति पयोगः योगः आरभ्य प्रवाहसेवाॱदेहवर्णः आरभ्य प्रवाहसेवाॱरूपपत्रारम्भः योगः पक्र समाप्तम् समाप्तम् ।
            पक्र भवति पक्र योगः १ ।
        इति
        अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् योगः इति ऽ पयोगः समाप्तम् ।
    इति अन्यथा आदि
        प्रवाहसेवाॱस्थितिः भवति ४०० ।
    इति
    अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
इति
```

A multipart field or file is read between its boundaries as sent; a field name is matched between its quotes. A `filename*=` in UTF-8 or ISO-8859-1 is read and given as UTF-8; one in another character set is not read. A form longer than one body is read as it arrives; see [section 7](#7-long-bodies-and-uploads).

## 6. Cookies, signed cookies and sessions

**Cookies.** Read: `स्मृतिचिह्नाङ्कः` name, default → number; `स्मृतिचिह्नपाठः` name, buffer → length. Set: `स्मृतिचिह्नस्थापनम्` name, text, length, age, flags; `स्मृतिचिह्नाङ्कस्थापनम्` name, number, age, flags; `स्मृतिचिह्नलोपः` name. Age is `Max-Age` in seconds (`०`: until the browser closes). Flags add up: `१` HttpOnly, `२` Secure, `४` SameSite=Strict (otherwise Lax). The value is percent-encoded and the path is `/`.

```
॰ cookies: a visit count kept for an hour (HttpOnly), and a name kept until the browser closes
यदि मार्गः समम् ११ आदि
    चरः आग ॱॱ न६४ भवति प्रवाहसेवाॱस्मृतिचिह्नाङ्कः आरभ्य उक्तम् आगमनानि इति ऽ ० समाप्तम् ।
    आग भवति आग योगः १ ।
    अ भवति प्रवाहसेवाॱस्मृतिचिह्नाङ्कस्थापनम् आरभ्य उक्तम् आगमनानि इति ऽ आग ऽ ३६०० ऽ १ समाप्तम् ।
    चरः प्रदै ॱॱ न६४ भवति प्रवाहसेवाॱप्रश्नपाठः आरभ्य उक्तम् नाम इति ऽ पाठपात्रम् समाप्तम् ।
    यदि प्रदै अधिकम् ० आदि
        अ भवति प्रवाहसेवाॱस्मृतिचिह्नस्थापनम् आरभ्य उक्तम् नाम इति ऽ पाठपात्रम् ऽ प्रदै ऽ ० ऽ ७ समाप्तम् ।
    इति
    चरः चिदै ॱॱ न६४ भवति प्रवाहसेवाॱस्मृतिचिह्नपाठः आरभ्य उक्तम् नाम इति ऽ पाठपात्रम् समाप्तम् ।
    अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
    अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् आगमनानि इति ऽ आग समाप्तम् ।
    अ भवति प्रवाहसेवाॱकुञ्जी उक्तम् नाम इति ।
    अ भवति प्रवाहसेवाॱपाठखण्डमानम् आरभ्य पाठपात्रम् ऽ ० ऽ चिदै समाप्तम् ।
    अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
इति

यदि मार्गः समम् १२ आदि
    अ भवति प्रवाहसेवाॱस्मृतिचिह्नलोपः उक्तम् आगमनानि इति ।
    अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
    अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् आगमनानि इति ऽ ० समाप्तम् ।
    अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
इति
```

**Signed cookies.** `मुद्राकुञ्जीस्थापनम्` key, length once, then `स्मृतिचिह्नमुद्रितस्थापनम्` / `स्मृतिचिह्नमुद्रिताङ्कस्थापनम्` to set and `स्मृतिचिह्नमुद्रितपाठः` / `स्मृतिचिह्नमुद्रिताङ्कः` to read. The cookie is `<value>.<HMAC-SHA256 of "name=value" in hex>`. After a read, `मुद्राशुद्धा` is `१` only when the cookie was there and its signature is good; otherwise nothing is returned. A signed value is at most 512 octets.

```
॰ signed cookies: the name, and a count, that the client cannot alter
यदि मार्गः समम् १५ आदि
    ॰ signing in is for this site's own pages only
    अ भवति प्रवाहसेवाॱपरमूलवर्जनम् ।
    चरः प्रनादै ॱॱ न६४ भवति प्रवाहसेवाॱप्रश्नपाठः आरभ्य उक्तम् नाम इति ऽ पाठपात्रम् समाप्तम् ।
    चरः स्थापितम् ॱॱ न६४ भवति प्रवाहसेवाॱस्मृतिचिह्नमुद्रितस्थापनम् आरभ्य उक्तम् सत्रम् इति ऽ पाठपात्रम् ऽ प्रनादै ऽ ० ऽ ५ समाप्तम् ।
    अ भवति प्रवाहसेवाॱस्मृतिचिह्नमुद्रिताङ्कस्थापनम् आरभ्य उक्तम् क्रमः इति ऽ ० ऽ ० ऽ ५ समाप्तम् ।
    अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
    अ भवति प्रवाहसेवाॱकुञ्जी उक्तम् प्रवेशः इति ।
    अ भवति प्रवाहसेवाॱसत्यमानम् स्थापितम् ।
    अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
इति

यदि मार्गः समम् १६ आदि
    चरः सदै ॱॱ न६४ भवति प्रवाहसेवाॱस्मृतिचिह्नमुद्रितपाठः आरभ्य उक्तम् सत्रम् इति ऽ पाठपात्रम् समाप्तम् ।
    अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
    यदि प्रवाहसेवाॱमुद्राशुद्धा समम् ० आदि
        प्रवाहसेवाॱस्थितिः भवति ४०१ ।
        अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् दोषः इति ऽ ४०१ समाप्तम् ।
    इति अन्यथा आदि
        अ भवति प्रवाहसेवाॱकुञ्जी उक्तम् नाम इति ।
        अ भवति प्रवाहसेवाॱपाठखण्डमानम् आरभ्य पाठपात्रम् ऽ ० ऽ सदै समाप्तम् ।
        चरः सक्रमः ॱॱ न६४ भवति प्रवाहसेवाॱस्मृतिचिह्नमुद्रिताङ्कः आरभ्य उक्तम् क्रमः इति ऽ ० समाप्तम् ।
        सक्रमः भवति सक्रमः योगः १ ।
        अ भवति प्रवाहसेवाॱस्मृतिचिह्नमुद्रिताङ्कस्थापनम् आरभ्य उक्तम् क्रमः इति ऽ सक्रमः ऽ ० ऽ ५ समाप्तम् ।
        अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् क्रमः इति ऽ सक्रमः समाप्तम् ।
    इति
    अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
इति
```

**Sessions.** `सत्रारम्भः` uses this visitor's session, starting one when they have none (`सत्रनवम्` is then `१`); `सत्रग्रहणम्` only looks. `सत्राङ्कः` name, default and `सत्राङ्कस्थापनम्` name, number; `सत्रपाठः` name, buffer and `सत्रपाठस्थापनम्` name, text, length; `सत्रलोपः` name; `सत्रसमाप्तिः` ends it; `सत्रगणना`. A writer starts the session when there is none. The data stays on the server; the visitor holds a signed cookie (`satrachihnam`) naming the session, so give a key first (`मुद्राकुञ्जीस्थापनम्`). `सत्रकोषःॱसीमा` sessions (64) of `सत्रकोषःॱक्षमता` octets (1,024) each; `सत्रयुगपत्रम्` file name takes the start number from a counter in that file, so each run has its own. The [Security guide](security.md#6-signed-cookies-and-sessions) explains why that start number matters.

**Sessions kept in a file.** Sessions are in memory. To keep them across a restart, call `सत्रसञ्चयपत्रम्` file name once, before the first request, in place of `सत्रयुगपत्रम्`. It reads the sessions an earlier run wrote, with that run's start number, so the cookies it gave still open them. From then on the framework writes the file whenever a session was started, changed or ended. A file that is altered or cut short is refused (it carries a CRC-32), and the call returns `०`; start afresh with `सत्रयुगपत्रम्` then. The example does this:

```
यदि प्रवाहसेवाॱसत्रसञ्चयपत्रम् उक्तम् सत्राणि इति समम् ० आदि
    अ भवति प्रवाहसेवाॱसत्रयुगपत्रम् उक्तम् सत्रयुगम् इति ।
इति
```

The file holds every session's data, so keep it outside any directory you serve from. `सत्रसञ्चयदोषाः` counts writes that failed.

## 7. Long bodies and uploads

**A long body.** `स्रुतदेहमार्गः` route number: that route's body is taken in pieces and is not held to 65,536 octets. `प्रतीक्षा` returns `२` each time a piece has arrived (nothing to answer yet) and `१` with the last piece; the piece is the body for now (`देहदैर्घ्यम्`, `देहवर्णः`), `स्रुतप्राप्तम्` counts the octets so far and `देहपूर्णदैर्घ्यम्` is the declared Content-Length. `देहत्यागः` at a piece refuses the rest: write the answer, `प्रेषणम्`, and the connection closes. `प्रतीक्षा` returns `३` if the request ended before its last piece. `स्रुतदेहसीमा` is the longest such body (1 GiB unless you change it; `413` beyond).

```
॰ an upload: each piece is the body for now. Lines are counted as the pieces come;
॰ the count so far is kept in the connection's first word, because another
॰ connection may be served between two pieces.
यदि मार्गः समम् १९ आदि
    चरः खदै ॱॱ न६४ भवति प्रवाहसेवाॱदेहदैर्घ्यम् ।
    यदि प्रवाहसेवाॱस्रुतप्राप्तम् समम् खदै आदि
        अ भवति प्रवाहसेवाॱसम्पर्कशब्दलेखः आरभ्य ० ऽ ० समाप्तम् ।
    इति
    चरः पङ्क्तयः ॱॱ न६४ भवति प्रवाहसेवाॱसम्पर्कशब्दः ० ।
    चरः खक्र ॱॱ न६४ भवति ० ।
    यावत् खक्र न्यूनम् खदै आदि
        यदि प्रवाहसेवाॱदेहवर्णः खक्र समम् १० आदि
            पङ्क्तयः भवति पङ्क्तयः योगः १ ।
        इति
        खक्र भवति खक्र योगः १ ।
    इति
    अ भवति प्रवाहसेवाॱसम्पर्कशब्दलेखः आरभ्य ० ऽ पङ्क्तयः समाप्तम् ।
    चरः आसीमा ॱॱ न६४ भवति प्रवाहसेवाॱप्रश्नाङ्कः आरभ्य उक्तम् सीमा इति ऽ १०४८५७६ समाप्तम् ।
    यदि प्रवाहसेवाॱस्रुतप्राप्तम् अधिकम् आसीमा आदि
        ॰ too long. At a piece, the rest is refused first; then the answer is written as usual.
        अ भवति प्रवाहसेवाॱदेहत्यागः ।
        प्रवाहसेवाॱस्थितिः भवति ४१३ ।
    इति अन्यथा आदि
        यदि घटना समम् १ आदि
            अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
            अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् दैर्घ्यम् इति ऽ प्रवाहसेवाॱस्रुतप्राप्तम् समाप्तम् ।
            अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् पङ्क्तयः इति ऽ पङ्क्तयः समाप्तम् ।
            अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
        इति
    इति
इति
```

**A multipart form of any length.** On a route named with `स्रुतदेहमार्गः`, call `रूपस्रुतघटना` at each piece until it returns `०`: `१` a part begins (`रूपस्रुतनामसमम्` name, `रूपस्रुतनाम` buffer, `रूपस्रुतपत्रम्`, `रूपस्रुतपत्रनाम` buffer, `रूपस्रुतप्रकारः` buffer), `२` some of its content (`रूपस्रुतदैर्घ्यम्` octets, read with `रूपस्रुतवर्णः` index), `३` the part ends, `४` the form ends, `५` it cannot be read. Nothing of the form is kept, so a file in it may be of any length. That reader wants CR LF before each boundary, as the standard says; a part's header lines may be 2,048 octets.

**Words kept per connection.** `सम्पर्कशब्दः` index → word, `सम्पर्कशब्दलेखः` index, value: 64 words for the connection the request came on, `०` when it opens. Only as many as the application has used are carried from place to place. An upload keeps its running state there, because another connection may be served between two pieces.

**Connection notices.** Set `सम्पर्कसूचना` to `१`: `प्रतीक्षा` then also returns `४` when a connection opens (its first octets have arrived) and `५` when it has closed, with `सम्पर्कः` set and nothing to answer. The connection's words can still be read at `५`.

**Many connections.** `प्रतीक्षा` yields each request as it becomes complete, on whichever connection, and `सम्पर्कः` is that connection's number; the application's loop does not change. The framework keeps each open connection's unread octets and reading progress in a table of `सम्पर्कसीमा` places (8 unless you set it first, at most 64, 73,728 octets each); a connection beyond that is answered `503` and counted in `अस्वीकृतगणः`. Today this is reached only offline, through `बहुनिवेशः` buffer, length, echo, whose buffer holds records of connection number, length and octets in arrival order: the socket device still serves one client. `निवेशः` buffer, length, echo feeds one connection's octets from memory, with no socket, for tests, fuzzing and command-line tools.

## 8. Responses

**JSON.** `वस्तुआरम्भः` / `वस्तुअन्तः` `{}`, `सूचीआरम्भः` / `सूचीअन्तः` `[]`, `कुञ्जी`, `पाठमानम्`, `अङ्कमानम्`, `सत्यमानम्`, `पाठयुग्मम्`, `अङ्कयुग्मम्`; `नाममानम्` (a name as a value, in the script of the request) and `शब्दमानम्` (a short ASCII value). Commas and string escaping are handled for you.

**Raw output.** `वर्णलेखः`, `पाठलेखः`, `अङ्कलेखः`, `शब्दलेखः` (packed ASCII); set `पाठप्रकारः` for the Content-Type: `०` JSON, `१` text, `२` HTML, `३` CSS, `४` JavaScript, `५` SVG, `६` PNG, `७` JPEG, `८` GIF, `९` icon, `१०` octet-stream, `११` WebAssembly.

**Text in an HTML page.** `निरापदपाठलेखः` text and `निरापदखण्डलेखः` buffer, start, end write text with `&`, `<`, `>`, `"` and `'` as `&amp;`, `&lt;`, `&gt;`, `&quot;` and `&#39;`. Use them for anything that came with the request (a query value, a form field, a cookie) when `पाठप्रकारः` is `२`, so that the text cannot open a tag, end an attribute or start an entity. `पाठलेखः` writes text as it is. Inside a `<script>` or `<style>` element, or in a URL, this escaping is not enough; do not put request text there.

```
॰ /नमस्ते?नाम=... as HTML: the name is the client's text
यदि प्रवाहसेवाॱप्रश्नान्वेषणम् उक्तम् नाम इति अधिकम् ० आदि
    चरः हनादै ॱॱ न६४ भवति प्रवाहसेवाॱप्रश्नपाठः आरभ्य उक्तम् नाम इति ऽ पाठपात्रम् समाप्तम् ।
    अ भवति प्रवाहसेवाॱशब्दलेखः ४०९१९६४ ।    ॰ "<p>"
    अ भवति प्रवाहसेवाॱनिरापदखण्डलेखः आरभ्य पाठपात्रम् ऽ ० ऽ हनादै समाप्तम् ।
    अ भवति प्रवाहसेवाॱशब्दलेखः १०४७५३९५१६ ।    ॰ "</p>"
इति
```

**Status and headers.** Assign `स्थितिः` (default `200`). Response headers: `उत्तरशीर्षारम्भः` name, then `उत्तरशीर्षवर्णः` / `उत्तरशीर्षाङ्कः` / `उत्तरशीर्षखण्डः` for the value, then `उत्तरशीर्षान्तः`. Octets outside 32..126 are dropped from a value.

```
॰ PATCH: the running total is set, where POST adds to it
यदि मार्गः समम् २१ आदि
    कुलयोगः भवति प्रवाहसेवाॱदेहाङ्कः ।
    अ भवति प्रवाहसेवाॱउत्तरशीर्षारम्भः आरभ्य ३०५०६४५०१९६६३९०६४ ऽ ० ऽ ० समाप्तम् ।    ॰ "X-Total"
    अ भवति प्रवाहसेवाॱउत्तरशीर्षाङ्कः कुलयोगः ।
    अ भवति प्रवाहसेवाॱउत्तरशीर्षान्तः ।
    अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
    अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् कुल योगः इति ऽ कुलयोगः समाप्तम् ।
    अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
इति
```

**Redirects.** `पुनर्निर्देशनम्` route name, status (`०` gives `302`): `Location` is that route's path in the script the request came in, the Latin form or the Devanagari percent-encoded. For another target, `पुनर्निर्देशारम्भः` status opens the header and you write it with `उत्तरशीर्षमार्गः` route name, `उत्तरशीर्षशब्दः` packed ASCII, `उत्तरशीर्षवर्णः`, `उत्तरशीर्षखण्डः` or `उत्तरशीर्षाङ्कः`.

```
॰ a path that has moved: the visitor is sent on, in the script they asked in
यदि मार्गः समम् २२ आदि
    अ भवति प्रवाहसेवाॱपुनर्निर्देशनम् आरभ्य उक्तम् नमस्ते इति ऽ ३०१ समाप्तम् ।
इति
```

**An `OPTIONS` route.** A route registered with `विकल्पमार्गः` answers the preflight for its path itself; in it `परमूलविधयः` mask sets the methods named in `Allow` and `Access-Control-Allow-Methods` (`२` GET and HEAD, `४` POST, `८` PUT, `१६` DELETE, `६४` PATCH; OPTIONS always), `अनुमतशीर्षम्` writes `Allow`, and `परमूलशीर्षानुमतिशब्दः` / `परमूलशीर्षानुमत्यन्तः` name the request headers allowed in place of echoing those asked for. Pages of other origins (CORS) are covered in the [Security guide](security.md#5-pages-of-other-origins-cors).

```
॰ OPTIONS /गणना/योगः: POST and PATCH (४ + ६४), and of the request headers a page may
॰ send only Content-Type
यदि मार्गः समम् २३ आदि
    प्रवाहसेवाॱस्थितिः भवति २०४ ।
    अ भवति प्रवाहसेवाॱपरमूलविधयः ६८ ।
    अ भवति प्रवाहसेवाॱअनुमतशीर्षम् ।
    अ भवति प्रवाहसेवाॱपरमूलशीर्षानुमतिशब्दः ३२७५३६४२११०२९३३९९७१ ।    ॰ "Content-"
    अ भवति प्रवाहसेवाॱपरमूलशीर्षानुमतिशब्दः १७०१८६९९०८ ।    ॰ "Type"
    अ भवति प्रवाहसेवाॱपरमूलशीर्षानुमत्यन्तः ।
इति
```

**Streamed response.** `स्रावणम्` sends what is written so far and keeps the response open: chunked for HTTP/1.1, plain and then closed for HTTP/1.0.

**A file as the response.** `पत्रोत्तरम्` parameter, directory: serves a file from the granted file root (`YANTRA_FILES`), with `index.html` for a directory, the Content-Type from the extension and an `ETag`. `पत्रसीमा` is the longest file served (16 MiB unless you change it).

```
यदि मार्गः समम् ८ आदि
    ॰ "public/", packed as for शीर्षान्वेषणम्
    अ भवति प्रवाहसेवाॱपत्रोत्तरम् आरभ्य ० ऽ १३३३८६२८३४६५०८६५६ ऽ ० ऽ ० समाप्तम् ।
इति
```

**Validators.** `उत्तरचिह्नम्` gives the body written so far an `ETag` (`W/"<CRC-32>-<length>"`) and answers `304` with no body when the request's `If-None-Match` names it. `पत्रोत्तरम्` calls it for you.

**Part of a body (`Range`).** `खण्डोत्तरम्`, called after `उत्तरचिह्नम्`: one range of octets (`bytes=0-99`, `bytes=100-`, `bytes=-100`) is answered `206` with `Content-Range`, and one wholly past the end `416`. Several ranges, another unit or an `If-Range` get the whole body. Only a `200` to a `GET` is cut, a `206` is never compressed, and every `200` says `Accept-Ranges: bytes`. `पत्रोत्तरम्` calls it for you, so a download can be resumed and a video seeked.

**Caching of files.** `पत्रसञ्चयकालः` seconds (`०` unless changed): every file `पत्रोत्तरम्` serves, and its `304`, says `Cache-Control: public, max-age=<that>`.

**Downloads.** `पत्रावतरणम्` serves a file as `पत्रोत्तरम्` does, with `Content-Disposition: attachment` and the file's own name (Node.js: `res.download`). `अवतरणशीर्षम्` name, start, end writes that header for any name (`res.attachment`): `filename="..."` with `_` for what is not printable ASCII, and `filename*=UTF-8''...` with the exact name when anything was replaced.

**Content negotiation.** `प्रकारवरणम्` mask → of the `पाठप्रकारः` types whose bits are set (`१` JSON, `२` text, `४` HTML, ...), the one the client's `Accept` prefers; JSON first on a tie; `१२` when it accepts none of them (answer `406`). `प्रकारस्वीकार्यता` type gives one type's weight in thousandths (Node.js: `req.accepts`). Send `Vary: Accept` with such a response. The example's `/नमस्ते` answers JSON, plain text or HTML this way.

**Compression.** Automatic: a text response of 256 octets or more is sent as gzip when the client accepts it and it is smaller. Set `सङ्कोचइष्टः` to `०` to turn it off; `सङ्कोचसीमा` is the longest body it is tried on (1 MiB); `सङ्कोचःॱशृङ्खलासीमा` (32) trades output size for instructions.

**Send.** `प्रेषणम्`.

## 9. WebSockets

A WebSocket (RFC 6455) is a connection that starts as an HTTP request and then carries messages in both directions. The framework reads and writes the frames. The application sees whole messages.

**Accepting a WebSocket.** Register a `GET` route as usual. When the request arrives, call `वार्तास्वीकारः`. It returns `१` when the request is an opening handshake: `GET` over HTTP/1.1 with `Upgrade: websocket`, `Connection: Upgrade`, `Sec-WebSocket-Version: 13` and a `Sec-WebSocket-Key` of 16 octets in base64. The framework then answers `101 Switching Protocols` with the `Sec-WebSocket-Accept` value, and the request needs no `प्रेषणम्`. It returns `०` when the request is not a handshake, and nothing has been sent. Answer such a request as any other. `वार्तानिषेधः` sets `426 Upgrade Required` with the headers RFC 6455 asks for.

```
॰ GET /सेवा/वार्ता: a WebSocket; any other request to it gets 426
यदि मार्गः समम् २३ आदि
    यदि प्रवाहसेवाॱवार्तास्वीकारः समम् ० आदि
        अ भवति प्रवाहसेवाॱवार्तानिषेधः ।
        अ भवति प्रवाहसेवाॱप्रेषणम् ।
    इति
इति
```

**Reading a message.** After the handshake, `प्रतीक्षा` returns `६` each time a whole message has arrived on the connection. A message sent in fragments is joined first. The message is read with the body readers: `देहदैर्घ्यम्`, `देहवर्णः` and the JSON readers. `वार्ताप्रकारः` is `१` for text and `२` for binary. A text message that is not valid UTF-8 is never handed over.

**Sending a message.** Write the answer with the ordinary writers, then call `वार्ताप्रेषणम्` with `१` (text) or `२` (binary). It sends what was written as one message. The application may send any number of messages for one message received, or none.

```
यदि घटना समम् ६ आदि
    ॰ send back what came, text or binary
    चरः क ॱॱ न६४ भवति ० ।
    यावत् क न्यूनम् प्रवाहसेवाॱदेहदैर्घ्यम् आदि
        अ भवति प्रवाहसेवाॱवर्णलेखः आरभ्य प्रवाहसेवाॱदेहवर्णः क समाप्तम् ।
        क भवति क योगः १ ।
    इति
    अ भवति प्रवाहसेवाॱवार्ताप्रेषणम् प्रवाहसेवाॱवार्ताप्रकारः ।
इति
```

**Sending a message in fragments.** `वार्ताखण्डप्रेषणम्` sends what was written as one fragment of a message (RFC 6455, 5.4). The first call starts a message of the given type (`१` text, `२` binary), later calls continue it, and the call with `अन्तिमः` `१` ends it. Each fragment is within `उत्तरसीमा`, so a long answer can be sent a piece at a time. While a message is unfinished, `वार्ताप्रेषणम्` and the broadcasts return `०` and send nothing, because the frames of two messages must not interleave. Pings are still answered in between.

```
॰ "one two three" as three fragments
अ भवति प्रवाहसेवाॱशब्दलेखः ५४३५१८३१९ ।    ॰ "one "
अ भवति प्रवाहसेवाॱवार्ताखण्डप्रेषणम् आरभ्य १ ऽ ० समाप्तम् ।
अ भवति प्रवाहसेवाॱशब्दलेखः ५४४१७५९८८ ।    ॰ "two "
अ भवति प्रवाहसेवाॱवार्ताखण्डप्रेषणम् आरभ्य १ ऽ ० समाप्तम् ।
अ भवति प्रवाहसेवाॱशब्दलेखः ४३५४९३६९३५५६ ।    ॰ "three"
अ भवति प्रवाहसेवाॱवार्ताखण्डप्रेषणम् आरभ्य १ ऽ १ समाप्तम् ।
```

**Sending to many connections.** `वार्ताप्रसारणम्` type, self sends what was written as one message to every open WebSocket. With self `१` the connection being served gets it too; with `०` it is left out. The call returns how many connections the message went to. `वार्तासमूहप्रसारणम्` type, self, word, value sends only to the WebSockets whose connection word (`सम्पर्कशब्दः`, `०` to `६३`) holds that value. So a route makes rooms by writing a room number into a connection word, for example when it accepts the WebSocket or when the client asks to join. A connection in the middle of a message sent in fragments is passed over. Broadcasts are not compressed.

```
॰ "room:T": send T to the others in this connection's room (its word ४१).
॰ वार्ताशेषलेखः (src/sevaka.t1) writes the message from octet ५ on.
अ भवति वार्ताशेषलेखः ५ ।
अ भवति प्रवाहसेवाॱवार्तासमूहप्रसारणम् आरभ्य १ ऽ ० ऽ ४१ ऽ प्रवाहसेवाॱसम्पर्कशब्दः ४१ समाप्तम् ।
```

A broadcast reaches every connection in the framework's connection table. Offline (`बहुनिवेशः`, the `bahu` command), that table holds many connections, and the tests broadcast across three. The runtime's socket device still serves one client per run, so on the built-in server the table holds one connection, and a broadcast goes to that one. When Sassembly gives the socket device many connections, the same calls reach all of them.

**Subprotocols.** A client may offer subprotocols in `Sec-WebSocket-Protocol`. Before `वार्तास्वीकारः`, call `वार्ताउपविधिः` once for each name the route speaks, best first. The name is ASCII, packed eight octets to a word as for `शीर्षान्वेषणम्`. The first name the client listed is kept (names match exactly, letter case included), and `वार्तास्वीकारः` sends it back in `Sec-WebSocket-Protocol`. If the client listed none of them, no subprotocol is named. RFC 6455 leaves it to the client to close in that case.

```
॰ "pravaha.v1", then "chat"
अ भवति प्रवाहसेवाॱवार्ताउपविधिः आरभ्य ३३४२०६७१६६२९२८३२८८० ऽ १२६६२ ऽ ० समाप्तम् ।
अ भवति प्रवाहसेवाॱवार्ताउपविधिः आरभ्य १९५२५४०७७१ ऽ ० ऽ ० समाप्तम् ।
```

**Compression (permessage-deflate, RFC 7692).** Set `वार्तासंपीडनइष्टम्` to `१` and the server agrees to permessage-deflate when a client offers it, as browsers do. The answer is `permessage-deflate; server_no_context_takeover; client_no_context_takeover`, so each message is compressed on its own in both directions. An offer is taken when every parameter is known, none comes twice and the values are in range (`8` to `15`). An offer that limits `server_max_window_bits` below `15` is passed over, because the server compresses with a 32,768-octet window. The framework inflates a compressed message before the application sees it; the application reads it as any other. A message the server sends with `वार्ताप्रेषणम्` is compressed when it is at least `वार्तासंपीडनसीमा` octets long (`१२८` unless changed) and comes out shorter; otherwise it goes as it is, which RFC 7692 allows. Compressed data that is not DEFLATE closes the connection with `1007`. A message that inflates past `देहसीमा`, or that would not fit in the connection's buffer with the frames after it, closes it with `1009`. Compression costs instructions. Under the emulator, compressing a 3,000-octet answer of varied text takes about 6 million, and it goes out as about 190 octets. Inflating the same message takes about 0.4 million.

**Closing.** `वार्तासमापनम्` code closes the WebSocket from the server's side; use `१०००` for a normal close. Messages that arrive after it are not handed over. When the client closes, the framework sends the close back with the same code, and `वार्तासमापनसङ्केतः` holds the code the client sent (`1005` when its close had none). If the server failed the connection, it holds the code the server sent. If the connection ended with no close frame from the client, it holds `1006` (RFC 6455, 7.1.5). The connection then ends, and `प्रतीक्षा` reports it as any other (`०`, or `५` with notices on). Read `वार्तासमापनसङ्केतः` at `५`: with many connections it belongs to the connection that has just closed.

**What the framework does by itself.** It answers each ping with a pong, and checks each frame. A frame that breaks RFC 6455 closes the connection with code `1002`: a frame from the client that is not masked, a reserved bit set (RSV1 is allowed only on the first frame of a compressed message, and only when compression was agreed), an unknown opcode, a continuation with no message to continue, a new message before the last one ended, a control frame that is fragmented or longer than 125 octets, or a close with a bad code. Text that is not UTF-8 closes it with `1007`. A message longer than `देहसीमा` closes it with `1009`. `वार्तागणः` counts the messages handed over, and `वार्तासक्रिया` is `१` while the connection being served is an open WebSocket.

**Many connections.** Each connection keeps its own WebSocket state, so a WebSocket and ordinary requests can be served side by side. That state includes whether a message is being sent in fragments and whether compression was agreed. `वार्ताप्रेषणम्` answers on the connection whose message the application holds; the broadcasts above reach the others.

**Limits.** permessage-deflate is the only extension; any other is ignored, and none is named back. The server never takes over a compression context from one message to the next. A message is at most `देहसीमा` octets after it is inflated. Fragments and broadcasts are sent uncompressed.

The built-in server's `/api/ws` (`/सेवा/वार्ता`) is a complete example. It agrees to compression and names `pravaha.v1` or `chat` when the client offers them. It answers a JSON text `{"n":10}` with `{"n":10,"fib":55}` and closes on the text `bye`. It answers `stream` with `one two three` in three fragments. `all:T` sends `T` to every WebSocket. `join:D` puts the connection in room `D` (one digit), and `room:T` sends `T` to the others in that room. Anything else is sent back as it came.

## 10. Who is asking: tokens and Basic auth

**Bearer tokens.** A JSON Web Token signed with HMAC-SHA256 (HS256) is checked by `धारकपत्रम्`. Give the key once with `पत्रकुञ्जीस्थापनम्` key, length; it must be at least 32 octets. `धारकपत्रम्` returns `१` when `Authorization: Bearer` holds a good token. Then `पत्राङ्कः` name, default and `पत्रपाठः` name, buffer read its claims. Every other token is refused: one with another algorithm (`none` included), one with a `crit` member, a signature that does not match, and an expired one. `पत्रस्थितिः` is `०` when no token was sent and `२` when one was refused, and `प्रमाणपत्रम्ॱदोषः` says why.

The runtime gives a program no clock. A token with `exp` or `nbf` is therefore refused unless the program sets `प्रमाणपत्रम्ॱकालः` to the time in seconds since 1970, or sets `प्रमाणपत्रम्ॱकालहीनस्वीकृतिः` to `१` to accept such tokens without checking the time.

The built-in server checks a token once for its whole administrator group:

```
यदि प्रवाहसेवाॱसमूहान्तर्गतम् १ समम् १ आदि
    यदि प्रवाहसेवाॱधारकपत्रम् समम् ० आदि
        अ भवति प्रवाहसेवाॱप्रमाणप्रश्नः १ ।        ॰ 401 with WWW-Authenticate: Bearer
        मार्गः भवति ० ।
    इति
इति
```

**Issuing a token.** Call `पत्रलेखारम्भः` where a JSON value may be written, write the claims as an object with the JSON writers, and call `पत्रलेखान्तः`. The object is signed and the token takes its place, as a JSON string:

```
अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
अ भवति प्रवाहसेवाॱकुञ्जी उक्तम् चिह्नम् इति ।
अ भवति प्रवाहसेवाॱपत्रलेखारम्भः ।
अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
अ भवति प्रवाहसेवाॱपाठयुग्मम् आरभ्य उक्तम् विषयः इति ऽ उक्तम् प्रबन्धकः इति समाप्तम् ।
अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
अ भवति प्रवाहसेवाॱपत्रलेखान्तः ।                  ॰ {"token":"eyJ..."}
अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
```

The claims are written with Latin keys, whatever the script of the request, so that other programs can read them.

**Basic auth.** `मूलप्रमाणम्` returns `१` when `Authorization: Basic` is there and well formed. `मूलसमम्` user, password buffer, start, length then returns `१` when both match. It compares the password in a time that does not depend on where it differs. `प्रमाणप्रश्नः` `२` answers `401` with `WWW-Authenticate: Basic`. Basic auth sends the password in every request, and Pravaha has no TLS, so use it only on the loopback or behind a proxy that speaks TLS.

## 11. HTTP/2

There is nothing to call. On a socket, a connection that starts with the HTTP/2 preface, or that asks for `Upgrade: h2c`, speaks HTTP/2, and the same routes answer it:

```
$ curl --http2-prior-knowledge 'http://127.0.0.1:8080/api/fib?n=10'
{"n":10,"fib":55}
```

The module `द्वयम्` reads the frames and the compressed headers (HPACK), gives each request to the framework as HTTP/1.1 text, and turns the response back into frames. It serves one stream at a time and tells the client so. It keeps to flow control in both directions, answers PING, and resets a request that breaks the rules of RFC 9113 while the connection goes on. `द्वितीयविधा` is `१` while the connection speaks HTTP/2.

Pravaha has no TLS, so this is HTTP/2 in the clear (h2c). Browsers speak HTTP/2 only over TLS; they reach Pravaha over HTTP/1.1, or over HTTP/2 through a proxy that speaks TLS.

## 12. Behind a proxy

A public application runs behind a proxy that speaks TLS, such as Caddy ([Deploying](deploy.md)). Every request then comes from the proxy, and the proxy names the client in `X-Forwarded-For` and `X-Forwarded-Proto`. Tell the framework how many proxies stand in front, once, before the first request:

```
प्रवाहसेवाॱअग्रेषणविश्वासः भवति १ ।
```

For each request it then sets `ग्राहकपता`[0 .. `ग्राहकपतादै`) to the client's address and `सुरक्षितम्` to `१` when the client used `https`:

```
यदि मार्गः समम् ९ आदि
    अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
    यदि प्रवाहसेवाॱसुरक्षितम् समम् ० आदि
        ॰ only over https
        प्रवाहसेवाॱस्थितिः भवति ४०३ ।
        अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् दोषः इति ऽ ४०३ समाप्तम् ।
    इति अन्यथा आदि
        अ भवति प्रवाहसेवाॱकुञ्जी उक्तम् सङ्केतः इति ।
        अ भवति प्रवाहसेवाॱपाठखण्डमानम् आरभ्य प्रवाहसेवाॱग्राहकपता ऽ ० ऽ प्रवाहसेवाॱग्राहकपतादै समाप्तम् ।
    इति
    अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
इति
```

With *n* proxies, the address is the *n*th from the right of `X-Forwarded-For`, because each proxy adds the address it received the request from at the right end. `Forwarded` (RFC 7239) is read for what the `X-Forwarded-*` headers do not say. An address that holds anything but letters, digits, `.`, `:`, `_` and `-` is refused, and `ग्राहकपतादै` is then `०`. While `अग्रेषणविश्वासः` is `०`, the default, nothing is read: a client could otherwise name any address it likes.

The server listens on the loopback only, so any program on the same machine can reach it and send these headers. Do not base access control on the address on a machine you share.

## 13. What the framework does for you, and its limits

What the framework does for you: keep-alive and pipelined requests, `HEAD`, `Connection: close` and HTTP/1.0, `404` for an unknown path, `405` for a known path with another method (with an `Allow` header), `204` with `Allow` for `OPTIONS` on a known path and for `OPTIONS *` (every method some route has), `403` for a path with `..`, a backslash or control octets, `431` for a header block over 8,192 octets, `413` for a body over `देहसीमा` octets (65,536 unless changed; unless its route takes the body in pieces), `501` for a transfer coding other than chunked. A chunked request body is decoded as it arrives and read like any other body. `Expect: 100-continue` is answered. Each received octet is examined once.

Limits to know:

- A request body is at most `देहसीमा` octets (65,536 unless changed; the example allows 1 MiB), unless its route takes the body in pieces. The form and JSON readers read one piece, not the whole body, so a long multipart form is read with `रूपस्रुतघटना` instead.
- A response the application writes may be up to `उत्तरसीमा` octets (16 MiB unless changed; `500` beyond it): the buffer starts at 65,536 and grows as it is written, and keeps that size for later responses. A streamed response has no such limit.
- A file can be longer than 65,536 octets: the response buffer grows to fit it, up to `पत्रसीमा`. The runtime still reads a file whole, with no offset, so a file costs its length in memory; a `Range` is cut from the whole file.
- A form, JSON body or cookie is read in place from the request, so each lookup scans it again; that is cheap at these sizes.
- Sassembly has no fractions, so a number is read as a whole number or scaled by a power of ten that you choose.
- Status lines carry the standard phrase for 36 codes; any other code is sent as `OK` or `Error`.
- Validators are `ETag` only. There is no `Last-Modified` or `If-Modified-Since`, because the runtime gives a program neither a file's time nor a clock.
- With no clock, slow clients are limited by counting. `शीर्षखण्डसीमा` closes with `408` a connection whose headers are still not complete after that many reads; `सम्पर्कनिवेदनसीमा` ends a connection with `Connection: close` after that many requests. Both are off unless set; the built-in server sets 16 and 1,000.

The full text of these limits, with the gzip figures, is in the [full reference](reference.md#write-your-own-application).

---

[Guides](README.md) · [README](../README.md) · [Full reference](reference.md)
