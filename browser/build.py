"""Assemble only public assets for GitHub Pages."""
import shutil
from pathlib import Path

target = Path('scratch/site')
target.mkdir(parents=True, exist_ok=True)
packages = Path('browser/node_modules')
for folder, names in [
    (Path('web'), ['index.html','ui.js','style.css','examples.json','results.json']),
    (Path('browser'), ['check.mjs','worker.mjs']),
    (packages/'@huggingface/tokenizers/dist', ['tokenizers.min.mjs']),
    (packages/'onnxruntime-web/dist', ['ort.wasm.min.mjs','ort-wasm-simd-threaded.mjs','ort-wasm-simd-threaded.wasm']),
]:
    for name in names:
        shutil.copyfile(folder/name, target/name)
shutil.copyfile('model/model_quint8_avx2.onnx',target/'model.onnx')
shutil.copyfile('model/tokenizer.json',target/'tokenizer.json')
shutil.copyfile(packages/'@huggingface/tokenizers/LICENSE',target/'Apache-2.0.txt')
page = target/'index.html'
html = page.read_text(encoding='utf8').replace('<body>', '<body data-browser>')
html = html.replace('<head>', '''<head><meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'">''')
html = html.replace('Local inference','Browser inference').replace('on your local server','inside your browser')
html = html.replace('First run on', 'Python benchmark on')
html = html.replace('<div class="actions">','''<p>First check downloads about 193 MB to run DeBERTa in your browser. Your text stays on this device.
Use sample data and review verdicts before relying on them.
<a href="https://github.com/Ranjan2113/groundcheck">Source &amp; licenses</a></p><div class="actions">''')
page.write_text(html,encoding='utf8')

