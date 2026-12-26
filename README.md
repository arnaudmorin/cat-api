# cat-api

Provide some cat or dog, as a gif or as an ASCII drawing


# Usage

Eventually, build the app

```bash
sudo ./build.sh
```

Then, run the app

```bash
sudo ./run.sh
```

or use docker compose:

```bash
docker compose up -d
```

or, to build the image locally instead of pulling it:

```bash
docker compose up -d --build
```

# Enjoy
Enjoy by browsing:

- For cats: [http://127.0.0.1:8080/cat](http://127.0.0.1:8080/cat)
- For dogs: [http://127.0.0.1:8080/dog](http://127.0.0.1:8080/dog)

(with docker compose, the port is 8888)

or from a terminal:

```bash
curl http://127.0.0.1:8080/cat
curl 'http://127.0.0.1:8080/dog?format=text&color=1'
curl -o cat.gif 'http://127.0.0.1:8080/cat?format=gif'
```

# Parameters

Both `/cat` and `/dog` accept:

| Parameter | Answer |
|---|---|
| `format=text` | a random ASCII drawing (`text/plain`) |
| `format=gif` | a random gif (`image/gif`) |
| `color=1` | adds ANSI colours to the drawing (no effect on gifs) |

Any other `format` returns a 400 error.

Without `format`, the answer depends on the `User-Agent`: `curl`, `Wget` and
`HTTPie` get a drawing, everything else (browsers, `<img>` tags...) gets a gif.

# Add a drawing

Add a `.txt` file in `ascii/cat/` or `ascii/dog/`, then rebuild and restart the
app: the drawings are loaded at startup.

A drawing must have:

- at most 60 columns and 15 lines
- only ASCII characters (codes 32 to 126) and newlines, so no tab
- no trailing space, and exactly one newline at the end

# Tests

The tests also check the drawings:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest
```
