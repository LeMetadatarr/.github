# Client contract
<!-- agent-hint: the rules that every client package in this org follows; harvestkit.testkit checks part of them -->

A client package reads one service and returns typed records. These are the rules that each client must follow. Each rule has an ID, for tests and reviews to name.

## Results

- **R1** An empty result means that the service answered and has nothing. A failure never gives an empty result, `None` or a record with empty fields.
- **R2** `get_*` returns one record, or raises `NotFound`. `search_*` and `list_*` return an empty list when nothing matches. When the reply does not show whether it is a miss or a failure, the call raises `UnreadableReply`.
- **R3** A result that is cut short raises, except as E5 says. A call that stops at the number of items or pages that the caller set is complete. A time limit is a failure. An export marks the gap instead (X2).
- **R4** A value that the service does not give is `None`. It is never `0`, `False` or `""`. The docs name each field that the package derives.
- **R5** Public calls return typed objects, never raw dictionaries. The rows of an export are dictionaries. A media release has `to_release()`, which returns a `mediavocab` record.
- **R6** An `iter_*` call checks its arguments when it is called, not at the first item. It gives the items it has, then raises on a failure.

## Errors

Each package has one module `errors.py` with these classes. A package adds a subclass only when a caller must handle that case apart.

```python
class ExampleError(Exception):
    """Base class of every error that this package raises."""

class NotFound(ExampleError):
    """The service answered that the item does not exist."""

class Unavailable(ExampleError):
    """No usable answer: time limit, connection, 429, 5xx or a block page."""

class AccessDenied(ExampleError):
    """The key or login is missing or refused: 401 or 403 without a block page."""

class UnreadableReply(ExampleError):
    """The parser does not know the layout, or cannot tell a miss from a failure."""
```

- **E1** A failed request or reply raises one of these classes. An error of `requests`, of `unblock_requests` or of the parser is its `__cause__`. `unblock_requests` raises `RuntimeError` when a GET gets a challenge or block page, and when FlareSolverr reports a failure. An HTTP or connection error of the solver is an error of `requests`. The client turns each of them into `Unavailable`. In `flaresolverr` mode, and for a method other than GET, `unblock_requests` returns a block page as a normal response, so the client checks it with `is_challenge()` and `is_blocked()`. `harvestkit` does not wrap errors: the error that stops an export reaches the caller.
- **E2** A wrong argument raises `ValueError` or `TypeError` before any request.
- **E3** The message names the operation and the item. It holds no key, token, cookie or password.
- **E4** `Unavailable` has `status` (the HTTP status or `None`) and `retry_after` (seconds or `None`).
- **E5** A call that asks several sources returns a list with an attribute `failed`, which maps the name of each failed source to its error. When no source gives a hit and at least one failed, it raises `Unavailable` with all their names in the message.
- **E6** An error class also inherits every error that a caller caught before for that failure. So the `except` of the caller still works. `AccessDenied` can be a subclass of `Unavailable`.

## Requests

- **Q1** Every request has a time limit, and the client takes it as an argument. A client that has a default limit keeps it. A client with no limit uses 30 seconds. For a search that sends several requests, the caller can also set a limit for the whole call. A client adds none by itself. The time that a caller spends between two items does not count. A package whose default differs from 30 seconds documents it. `unblock_requests` does not apply the time limit of a request to a FlareSolverr solve, so the client also sets `flaresolverr_timeout_ms`.
- **Q2** The package keeps to one request rate for each host. When the caller set a limit for the whole call and `Retry-After` is longer than the time that is left, the call raises `Unavailable` at once. Without such a limit, a client waits after a 429 for a `Retry-After` of up to 60 seconds. For a longer one, it raises `Unavailable` at once.
- **Q3** The caller can pass a session. The package changes no setting of that session and no state outside the package, such as the root logger or the environment.
- **Q4** An import sends no request, writes no file and configures no logging.
- **Q5** A key goes in a header when the service permits it. It never reaches a log, a cache file or saved progress.
- **Q6** Calls block. The docs say whether one client object can serve several threads, and a test with two threads covers it.

## Exports

- **X1** An export runs on `harvestkit`. The package has no resume code of its own.
- **X2** An export that stops early is marked partial, and the next run continues it. A plain run of a harvest that reached its end collects nothing again, failed items included. A source calls `item_failed` for an item that it cannot get. It calls `cut_short` for a part that the site ends before all of it. The dataset is then partial, with the reason `failed items` or `cut`, and `--refresh` collects again.
- **X3** Each row has its source address and the licence of the data. `publish` also needs the licence. It pushes a partial dataset with a warning, and the card says why (`why_partial`). With `require_complete` it refuses the dataset.

## Changes

- **C1** A change that breaks a caller has `!` in its commit title and one line that names the replacement, or says that there is none. The package keeps no alias for the old name.
