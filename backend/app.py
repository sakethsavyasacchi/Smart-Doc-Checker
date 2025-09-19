import os
import re
from flask import Flask, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
from utils import extract_text_from_file, find_conflicts

UPLOAD_DIR = "uploads"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

app = Flask(__name__)

@app.route('/')
def index():
    return send_from_directory('../frontend', 'index.html')

# New route to serve static files (CSS, JS) from the frontend folder
@app.route('/<path:filename>')
def serve_static(filename):
    return send_from_directory('../frontend', filename)

@app.route('/analyze', methods=['POST'])
def analyze():
    fA = request.files.get('fileA')
    fB = request.files.get('fileB')
    if not fA or not fB:
        return jsonify({"error": "Please upload both fileA and fileB"}), 400

    nameA = secure_filename(fA.filename)
    nameB = secure_filename(fB.filename)
    pathA = os.path.join(UPLOAD_DIR, nameA)
    pathB = os.path.join(UPLOAD_DIR, nameB)
    fA.save(pathA)
    fB.save(pathB)

    textA = extract_text_from_file(pathA)
    textB = extract_text_from_file(pathB)

    conflicts = find_conflicts(textA, textB)
    return jsonify({"conflicts": conflicts})

@app.route('/analyze-demo', methods=['GET'])
def analyze_demo():
    demoA = os.path.join(os.path.dirname(__file__), '..', 'mock-data', 'doc1.txt')
    demoB = os.path.join(os.path.dirname(__file__), '..', 'mock-data', 'doc2.txt')
    textA = extract_text_from_file(demoA)
    textB = extract_text_from_file(demoB)
    conflicts = find_conflicts(textA, textB)
    return jsonify({"conflicts": conflicts})

if __name__ == '__main__':
    app.run(debug=True)