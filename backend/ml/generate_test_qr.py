
import qrcode
from pathlib import Path

OUTPUT_DIR = Path("uploads")
OUTPUT_DIR.mkdir(exist_ok=True)

test_data = {
    "url": "http://secure-bank-verify.example.com/login",
    "upi": "upi://pay?pa=merchant@example&pn=TestMerchant&am=100&cu=INR",
    "text": "Welcome to FT-02 QR security testing"
}

for name, content in test_data.items():
    image = qrcode.make(content)
    output_path = OUTPUT_DIR / f"test_{name}.png"
    image.save(output_path)
    print(f"Created: {output_path}")
