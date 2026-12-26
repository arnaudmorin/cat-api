import os
import random
from pathlib import Path
from flask import Flask, Response, request, send_from_directory

FORMATS = ('text', 'gif')
TERMINAL_AGENTS = ('curl/', 'wget/', 'httpie/')
COLORS = (31, 32, 33, 34, 35, 36)
ASCII_DIR = Path(__file__).resolve().parent / 'ascii'

def load_drawings(folder):
    drawings = [f.read_text(encoding='ascii') for f in sorted(folder.glob('*.txt'))]
    if not drawings:
        raise RuntimeError(f"No drawing (*.txt) found in {folder}")
    return drawings

# Loaded once at startup, so that text answers never read the disk
DRAWINGS = {animal: load_drawings(ASCII_DIR / animal) for animal in ('cat', 'dog')}

app = Flask(__name__)

@app.route('/cat')
def cat():
    return answer('cat', 'cats')

@app.route('/dog')
def dog():
    return answer('dog', 'dogs')

def answer(animal, gif_folder):
    wanted = request.args.get('format')
    if wanted is None:
        response = app.make_response(
            draw(animal) if is_terminal() else pick(gif_folder))
        response.vary.add('User-Agent')
        return response
    if wanted == 'text':
        return draw(animal)
    if wanted == 'gif':
        return pick(gif_folder)
    return text(f"Invalid format, valid values are: {', '.join(FORMATS)}\n", 400)

def is_terminal():
    agent = request.headers.get('User-Agent', '')
    return agent.lower().startswith(TERMINAL_AGENTS)

def draw(animal):
    drawing = random.choice(DRAWINGS[animal])
    if request.args.get('color') == '1':
        drawing = f"\033[{random.choice(COLORS)}m{drawing}\033[0m"
    response = text(drawing)
    response.cache_control.no_cache = True
    return response

def text(body, status=200):
    return Response(body, status=status, content_type='text/plain; charset=utf-8')

def pick(what):
    gifs = [f for f in os.listdir(what) if f.endswith('.gif')]
    if not gifs:
        return "Error", 404
    return send_from_directory(what, random.choice(gifs), mimetype='image/gif')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=False)
