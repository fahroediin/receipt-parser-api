# app.py
import os
from flask import Flask, request, jsonify
from werkzeug.utils import secure_filename
import uuid

import config
import db_manager
import receipt_processor
import sharing_calculator

app = Flask(__name__)

UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'webp'}

@app.route('/extract', methods=['POST'])
def extract_receipt_data():
    secret_key = request.headers.get('x-api-key')
    if not secret_key or secret_key != config.API_SECRET_KEY:
        return jsonify({"error": "Unauthorized. Invalid or missing API key."}), 401
    if 'receipt_image' not in request.files:
        return jsonify({"error": "No file part in the request. Use key 'receipt_image'."}), 400
    file = request.files['receipt_image']
    if file.filename == '' or not allowed_file(file.filename):
        return jsonify({"error": "Invalid or no file selected."}), 400
    filename = secure_filename(file.filename)
    unique_filename = f"{uuid.uuid4().hex}_{filename}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
    file.save(filepath)
    try:
        extracted_data = receipt_processor.process_receipt_image(filepath)
        if not extracted_data:
            return jsonify({"error": "Failed to extract data from the receipt."}), 500
        receipt_id = db_manager.insert_receipt(extracted_data)
        if receipt_id:
            extracted_data['database_id'] = receipt_id
        return jsonify({
            "message": "Receipt processed successfully. Use the 'database_id' for sharing.",
            "data": extracted_data
        }), 200
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An internal server error occurred."}), 500
    finally:
        if os.path.exists(filepath):
            os.remove(filepath)

@app.route('/share/<int:receipt_id>', methods=['POST'])
def share_receipt_costs(receipt_id):
    secret_key = request.headers.get('x-api-key')
    if not secret_key or secret_key != config.API_SECRET_KEY:
        return jsonify({"error": "Unauthorized. Invalid or missing API key."}), 401
    original_receipt_data = db_manager.get_receipt_by_id(receipt_id)
    if not original_receipt_data:
        return jsonify({"error": f"Receipt with ID {receipt_id} not found."}), 404
    request_data = request.get_json()
    if not request_data or 'assignments' not in request_data:
        return jsonify({"error": "Missing 'assignments' in JSON payload."}), 400
    assignments = request_data['assignments']
    if not isinstance(assignments, list):
        return jsonify({"error": "'assignments' must be a list."}), 400
    calculation_result = sharing_calculator.calculate_shared_costs(original_receipt_data, assignments)
    if "error" in calculation_result:
        return jsonify(calculation_result), 400
    return jsonify({
        "message": "Cost sharing calculated successfully.",
        "data": calculation_result
    }), 200

@app.route('/share/chat/<int:receipt_id>', methods=['POST'])
def share_receipt_costs_via_chat(receipt_id):
    secret_key = request.headers.get('x-api-key')
    if not secret_key or secret_key != config.API_SECRET_KEY:
        return jsonify({"error": "Unauthorized. Invalid or missing API key."}), 401

    original_receipt_data = db_manager.get_receipt_by_id(receipt_id)
    if not original_receipt_data:
        return jsonify({"error": f"Receipt with ID {receipt_id} not found."}), 404

    request_data = request.get_json()
    if not request_data or 'instruction' not in request_data:
        return jsonify({"error": "Missing 'instruction' in JSON payload."}), 400
    
    instruction = request_data['instruction']
    items = original_receipt_data.get('items', [])

    assignments = receipt_processor.generate_assignments_from_chat(items, instruction)
    if not assignments:
        # Pesan error ini yang Anda lihat sebelumnya
        return jsonify({"error": "Failed to interpret the instruction. Please try rephrasing."}), 500

    calculation_result = sharing_calculator.calculate_shared_costs(original_receipt_data, assignments)
    if "error" in calculation_result:
        return jsonify(calculation_result), 400

    return jsonify({
        "message": "Cost sharing calculated successfully from chat instruction.",
        "data": calculation_result,
        "interpreted_assignments": assignments
    }), 200

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "ok"}), 200

if __name__ == '__main__':
    print("Initializing application...")
    db_manager.create_table()
    db_manager.delete_old_receipts()
    
    print(f"Starting Flask server on http://0.0.0.0:5000")
    app.run(host='0.0.0.0', port=5000, debug=False)