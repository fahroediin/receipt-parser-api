# receipt_processor.py
import google.generativeai as genai
from PIL import Image
import json
import os
from config import GEMINI_API_KEY

genai.configure(api_key=GEMINI_API_KEY)

def load_image(image_path):
    if not os.path.exists(image_path):
        print(f"Error: File gambar tidak ditemukan di '{image_path}'")
        return None
    try:
        img = Image.open(image_path).convert("RGB")
        return img
    except Exception as e:
        print(f"Error saat memuat gambar: {e}")
        return None

def extract_data_with_gemini(image_data):
    if not image_data:
        return None
    model = genai.GenerativeModel('gemini-2.5-flash-preview-05-20')
    
    # PROMPT FINAL YANG MEMPRIORITASKAN TOTAL BELANJA
    prompt = """
    Analyze this receipt image. Extract the following information into a JSON object.

    **Aturan Paling Penting:**
    1.  Untuk setiap item, periksa baris 'VOUCHER' di bawahnya. Jika ada, kurangi nilai voucher dari harga item untuk mendapatkan `total_price` AKHIR.
    2.  `subtotal`: HARUS diambil dari nilai 'TOTAL BELANJA'. Ini adalah total harga bersih semua item.
    3.  `total_amount`: HARUS diambil dari nilai 'HARGA JUAL'. Ini adalah total akhir yang benar-benar dibayar.

    - `store_name`: (String) Nama toko.
    - `date`: (String) Tanggal transaksi.
    - `time`: (String) Waktu transaksi.
    - `items`: (Array of Objects) Daftar item yang dibeli.
        - `name`: (String) Deskripsi item.
        - `quantity`: (Number) Kuantitas item.
        - `total_price`: (Number) Harga AKHIR item setelah dikurangi VOUCHER/DISKON spesifiknya.
    - `subtotal`: (Number) Total dari semua `total_price` item. **Gunakan nilai dari 'TOTAL BELANJA'**.
    - `total_amount`: (Number) Total akhir yang dibayar. **Gunakan nilai dari 'HARGA JUAL'**.
    - `payment_method`: (String, opsional) Metode pembayaran.
    - `ppn_amount`: (Number, opsional) Jumlah PPN yang tertera. Ini hanya untuk informasi.

    Pastikan output HANYA berupa objek JSON yang valid tanpa teks tambahan.
    """
    try:
        print("Mengirim gambar ke Gemini API untuk ekstraksi...")
        response = model.generate_content([prompt, image_data])
        json_string = response.text.strip().replace("```json", "").replace("```", "").strip()
        extracted_data = json.loads(json_string)
        print("Ekstraksi data berhasil!")
        return extracted_data
    except Exception as e:
        print(f"Error saat berinteraksi dengan Gemini API: {e}")
        print(f"Respons mentah dari Gemini: {response.text if 'response' in locals() else 'No response'}")
        return None


def process_receipt_image(image_path):
    image = load_image(image_path)
    if image:
        return extract_data_with_gemini(image)
    return None

def generate_assignments_from_chat(items: list, instruction: str):
    model = genai.GenerativeModel('gemini-2.5-flash-preview-05-20')
    item_list_for_prompt = "\n".join([f"- index {i}: {item['name']}" for i, item in enumerate(items)])
    prompt = f"""
    Anda adalah asisten ahli yang mengubah instruksi pembagian tagihan menjadi format JSON yang presisi.

    **Konteks:**
    Berikut adalah daftar barang dari struk belanja, lengkap dengan indeksnya:
    ```
    {item_list_for_prompt}
    ```

    **Instruksi Pengguna:**
    "{instruction}"

    **Tugas Anda:**
    Analisis instruksi pengguna dan buat sebuah array JSON yang memetakan setiap barang ke pemiliknya.

    **Aturan Output (SANGAT PENTING):**
    1.  Output Anda HARUS HANYA berupa array JSON yang valid. JANGAN tambahkan teks pembuka, penutup, atau markdown seperti ```json.
    2.  Setiap objek dalam array harus memiliki dua kunci: `item_index` (angka) dan `owners` (array string).
    3.  Cocokkan nama barang dari instruksi (misal: "susu", "tolak angin") dengan nama barang di daftar.
    4.  Jika pengguna mengatakan "sisanya", "yang lain", atau sejenisnya, terapkan instruksi tersebut ke SEMUA barang yang belum disebutkan secara eksplisit.
    5.  Jika sebuah barang dibagi, masukkan semua nama ke dalam array `owners`.
    6.  Standarkan nama orang menjadi format Title Case (contoh: "budi" menjadi "Budi").
    7.  **Jika ada barang dari daftar yang TIDAK DISEBUTKAN sama sekali dalam instruksi, Anda WAJIB menetapkannya ke `owners: ["Unassigned"]`. Ini untuk memastikan tidak ada barang yang terlewat.**

    **Contoh Skenario:**
    - Daftar Barang:
      - index 0: INDOMILK
      - index 1: TOLAK ANGIN
      - index 2: HYDRO COCO
    - Instruksi: "Tolak Angin punya Budi, Indomilk punya saya, sisanya bagi dua antara saya dan Budi"
    - Output JSON yang Diharapkan:
      ```json
      [
        {{"item_index": 0, "owners": ["Saya"]}},
        {{"item_index": 1, "owners": ["Budi"]}},
        {{"item_index": 2, "owners": ["Saya", "Budi"]}}
      ]
      ```

    Sekarang, proses instruksi pengguna yang diberikan dan hasilkan HANYA array JSON.
    """
    try:
        print(f"Mengirim instruksi ke Gemini untuk diinterpretasikan: '{instruction}'")
        response = model.generate_content(prompt)
        json_string = response.text.strip().replace("```json", "").replace("```", "").strip()
        assignments = json.loads(json_string)
        print("Interpretasi instruksi berhasil!")
        return assignments
    except Exception as e:
        print(f"Error saat menginterpretasi instruksi chat: {e}")
        print(f"Respons mentah dari Gemini: {response.text if 'response' in locals() else 'No response'}")
        return None