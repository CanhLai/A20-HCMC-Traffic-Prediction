"""Chạy bằng python -m tv3_web.quickstart từ thư mục gốc."""
import json
from pathlib import Path
from shared.contract import predict
request=json.loads(Path("sample/request.json").read_text(encoding="utf8"))
if __name__=="__main__":
    print(json.dumps(predict(request),indent=2,ensure_ascii=False))
