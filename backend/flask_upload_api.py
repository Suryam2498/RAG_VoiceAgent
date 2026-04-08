
from flask import Flask, request, jsonify
from flask_cors import CORS
import os

app = Flask(__name__)
CORS(app)  # Enable CORS for all domains
UPLOAD_FOLDER = './uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'files' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    files = request.files.getlist('files')
    saved = []
    for file in files:
        if file.filename == '':
            continue
        path = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(path)
        saved.append(file.filename)
    return jsonify({'uploaded': saved})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)
